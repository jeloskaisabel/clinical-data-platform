"""Loading and the reject log. Every row here is invented."""

import shutil
import sqlite3
from pathlib import Path

import pytest

from clinic.pipeline import main, run

SAMPLE = Path(__file__).parent.parent / "sample"


@pytest.fixture
def folder(tmp_path):
    """A private copy of sample/ that a test can break."""
    return Path(shutil.copytree(SAMPLE, tmp_path / "input"))


def add_line(folder, name, line):
    with (folder / f"{name}.csv").open("a") as handle:
        handle.write(line + "\n")


def query(db, sql):
    connection = sqlite3.connect(db)
    try:
        return connection.execute(sql).fetchall()
    finally:
        connection.close()


def test_every_row_is_accounted_for(folder, tmp_path):
    db = tmp_path / "out.db"
    report = run(folder, db)
    assert set(report) == {"patients", "conditions", "medications", "observations"}
    for name, counts in report.items():
        lines = len((folder / f"{name}.csv").read_text().splitlines()) - 1
        logged = query(db, f"SELECT count(*) FROM rejects WHERE file = '{name}'")[0][0]
        assert counts["read"] == lines
        assert counts["read"] == counts["saved"] + counts["rejected"] + counts["removed"]
        assert query(db, f"SELECT count(*) FROM {name}")[0][0] == counts["saved"]
        assert logged == counts["rejected"] + counts["removed"]


def test_dates_lose_the_time_and_blank_stop_is_kept(folder, tmp_path):
    run(folder, tmp_path / "out.db")
    rows = query(tmp_path / "out.db", "SELECT start, stop FROM medications WHERE patient = 'patient-10'")
    assert rows == [("2010-03-10", None)]


def test_medications_get_a_generic_name(folder, tmp_path):
    report = run(folder, tmp_path / "out.db")
    names = query(tmp_path / "out.db", "SELECT DISTINCT generic_name FROM medications ORDER BY 1")
    assert names == [("metformin",), ("simvastatin",)]
    assert report["medications"]["rules"]["added: generic_name from DESCRIPTION"] == 23


def test_lab_values_are_stored_as_numbers(folder, tmp_path):
    add_line(folder, "observations", "2011-02-03,patient-01,v,1,Invented,Never smoker,,text")
    run(folder, tmp_path / "out.db")
    db = tmp_path / "out.db"
    assert query(db, "SELECT value, value_number FROM observations WHERE code = '1'") == [
        ("Never smoker", None)
    ]
    assert query(db, "SELECT DISTINCT typeof(value_number) FROM observations WHERE type = 'numeric'") == [
        ("real",)
    ]


@pytest.mark.parametrize(
    ("line", "reason"),
    [
        ("2011-02-30,,patient-01,v,1,Invented", "invalid START"),
        (",,patient-01,v,1,Invented", "blank START"),
        ("2011-02-03,,  ,v,1,Invented", "blank PATIENT"),
        ("2011-02-03,,patient-01", "wrong number of columns"),
        ("2011-02-03,,patient-01,v,1,Invented,extra", "wrong number of columns"),
    ],
)
def test_bad_row_is_logged_with_its_reason(folder, tmp_path, line, reason):
    add_line(folder, "conditions", line)
    report = run(folder, tmp_path / "out.db")
    logged = query(
        tmp_path / "out.db",
        "SELECT row_number, action, reason FROM rejects WHERE file = 'conditions'",
    )
    assert logged == [(report["conditions"]["read"], "rejected", reason)]


def test_invalid_optional_date_is_blanked_and_counted(folder, tmp_path):
    add_line(folder, "conditions", "2011-02-03,2011-02-30,patient-01,v,1,Invented")
    report = run(folder, tmp_path / "out.db")
    assert report["conditions"]["rejected"] == 0
    assert report["conditions"]["rules"]["corrected: invalid STOP left blank"] == 1
    assert query(tmp_path / "out.db", "SELECT stop FROM conditions WHERE code = '1'") == [(None,)]


def test_terminal_output_and_reject_log_hold_no_identifiers(folder, tmp_path, capsys):
    db = tmp_path / "out.db"
    main(["--data", str(folder), "--db", str(db)])
    text = capsys.readouterr().out + str(query(db, "SELECT * FROM rejects"))
    for private in ("patient-", "First", "Last", "Example Street", "999-00"):
        assert private not in text


def test_names_and_addresses_never_reach_the_database(folder, tmp_path):
    run(folder, tmp_path / "out.db")
    stored = (tmp_path / "out.db").read_bytes()
    for private in (b"First01", b"Last01", b"Example Street", b"999-00-0001"):
        assert private not in stored


def test_missing_file_or_column_stops_and_keeps_the_old_database(folder, tmp_path):
    db = tmp_path / "out.db"
    run(folder, db)
    before = db.read_bytes()
    observations = folder / "observations.csv"
    observations.write_text(observations.read_text().replace("VALUE", "OTHER", 1))
    with pytest.raises(SystemExit, match="observations.csv: missing columns: VALUE"):
        run(folder, db)
    observations.unlink()
    with pytest.raises(SystemExit, match="Missing files: observations.csv"):
        run(folder, db)
    assert db.read_bytes() == before
