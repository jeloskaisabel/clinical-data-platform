"""The research question, checked on sample/, where the answer was counted by hand."""

import shutil
import sqlite3
from pathlib import Path

from clinic.pipeline import run

ROOT = Path(__file__).parent.parent


def answer_for(folder, db):
    run(folder, db)
    connection = sqlite3.connect(db)
    answer = connection.execute((ROOT / "clinic" / "question.sql").read_text()).fetchone()
    connection.close()
    return answer[0]


def test_answer_on_sample(tmp_path):
    assert answer_for(ROOT / "sample", tmp_path / "out.db") == 12


def test_metformin_combined_with_another_drug_counts(tmp_path):
    """patient-18 meets every other condition, so a combined tablet makes them number 13."""
    folder = Path(shutil.copytree(ROOT / "sample", tmp_path / "input"))
    with (folder / "medications.csv").open("a") as handle:
        handle.write("2010-03-10T10:00:00Z,,patient-18,payer-1,v,M-3,"
                     "metformin 500 MG / sitagliptin 50 MG Oral Tablet,1,1,1,1,,\n")
    assert answer_for(folder, tmp_path / "out.db") == 13
