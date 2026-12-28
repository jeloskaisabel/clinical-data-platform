"""No original identifier may leave the pipeline. Every patient here is invented."""

import csv
import shutil
import sqlite3
from pathlib import Path

import pytest

from clinic.pipeline import main, run
from clinic.privacy import load_key, pseudonym

SAMPLE = Path(__file__).parent.parent / "sample"
ORIGINALS = ("Id", "SSN", "DRIVERS", "PASSPORT", "FIRST", "LAST", "ADDRESS", "CITY", "BIRTHPLACE")


def original_values() -> set[str]:
    """Every identifier written in the sample files."""
    values = {"payer-1"}
    with (SAMPLE / "patients.csv").open(newline="") as handle:
        for row in csv.DictReader(handle):
            values.update(row[column] for column in ORIGINALS if row[column])
    with (SAMPLE / "observations.csv").open(newline="") as handle:
        values.update(row["ENCOUNTER"] for row in csv.DictReader(handle))
    return values


def patients(db):
    connection = sqlite3.connect(db)
    rows = connection.execute("SELECT * FROM patients ORDER BY id").fetchall()
    connection.close()
    return rows


def test_originals_are_not_in_the_database_or_the_output(tmp_path, capsys):
    db = tmp_path / "out.db"
    main(["--data", str(SAMPLE), "--db", str(db)])
    stored = db.read_bytes() + capsys.readouterr().out.encode()
    leaked = [value for value in original_values() if value.encode() in stored]
    assert leaked == []


def test_two_runs_give_the_same_pseudonyms(tmp_path):
    run(SAMPLE, tmp_path / "one.db")
    run(SAMPLE, tmp_path / "two.db")
    assert patients(tmp_path / "one.db") == patients(tmp_path / "two.db")


def test_another_key_gives_other_pseudonyms(tmp_path):
    for name in ("a", "b"):
        (tmp_path / name).mkdir()
        run(SAMPLE, tmp_path / name / "out.db")
    first, second = (patients(tmp_path / name / "out.db") for name in ("a", "b"))
    assert not {row[0] for row in first} & {row[0] for row in second}


def test_pseudonym_depends_on_the_kind_and_keeps_blanks():
    key = b"k" * 32
    assert pseudonym(key, "patient", "1") == pseudonym(key, "patient", "1")
    assert pseudonym(key, "patient", "1").startswith("patient_")
    assert pseudonym(key, "patient", "1")[-16:] != pseudonym(key, "ssn", "1")[-16:]
    assert pseudonym(key, "name", "ab", "c") != pseudonym(key, "name", "a", "bc")
    assert pseudonym(key, "ssn", " ") is None


def test_key_is_created_once_and_only_the_owner_can_read_it(tmp_path):
    path = tmp_path / ".secret_key"
    key = load_key(path)
    assert load_key(path) == key
    assert path.stat().st_mode & 0o777 == 0o600


def test_empty_key_is_refused(tmp_path):
    (tmp_path / ".secret_key").write_text("")
    with pytest.raises(SystemExit, match="secret key"):
        load_key(tmp_path / ".secret_key")


def test_missing_identifier_column_stops_the_run(tmp_path):
    folder = Path(shutil.copytree(SAMPLE, tmp_path / "input"))
    path = folder / "patients.csv"
    path.write_text(path.read_text().replace("PASSPORT", "OTHER", 1))
    with pytest.raises(SystemExit, match="patients.csv: missing columns: PASSPORT"):
        run(folder, tmp_path / "out.db")
