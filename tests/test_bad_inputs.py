"""Four bad inputs of our own, and how the pipeline and the API respond to each."""

import shutil
import sqlite3
from pathlib import Path

import pytest

from clinic.api import REFUSED, answer
from clinic.pipeline import run

SAMPLE = Path(__file__).parent.parent / "sample"


@pytest.fixture
def load_with(tmp_path):
    """Return a function that adds one bad line to a copy of sample/ and loads it."""

    def load(name, line):
        folder = Path(shutil.copytree(SAMPLE, tmp_path / "input"))
        with (folder / f"{name}.csv").open("a") as handle:
            handle.write(line + "\n")
        run(folder, tmp_path / "out.db")
        connection = sqlite3.connect(tmp_path / "out.db")
        action, reason = connection.execute(
            "SELECT action, reason FROM rejects WHERE file = ? ORDER BY row_number DESC LIMIT 1",
            (name,),
        ).fetchone()
        connection.close()
        return action, reason

    return load


def test_hba1c_in_a_wrong_unit(load_with):
    """HbA1c in g/L: there is no formula for it, so 71 must not be read as 71%."""
    response = load_with(
        "observations", "2011-02-03T10:00:00Z,patient-01,v,4548-4,HbA1c,71,g/L,numeric"
    )
    assert response == ("rejected", "unexpected unit")


def test_impossible_date(load_with):
    """February 30 does not exist."""
    response = load_with("conditions", "2011-02-30,,patient-01,v,44054006,Diabetes")
    assert response == ("rejected", "invalid START")


def test_record_for_an_unknown_patient(load_with):
    """patient-77 is not in patients.csv."""
    response = load_with("conditions", "2011-02-03,,patient-77,v,44054006,Diabetes")
    assert response == ("rejected", "unknown patient")


def test_query_built_to_single_out_one_patient(tmp_path):
    """Only patient-06 has an HbA1c between 5.7 and 5.9."""
    run(SAMPLE, tmp_path / "out.db")
    response = answer(tmp_path / "out.db", "/count?lab=4548-4&above=5.7&below=5.9")
    assert response == (403, {"error": REFUSED})
