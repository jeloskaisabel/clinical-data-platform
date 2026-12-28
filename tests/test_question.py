"""The research question, checked on sample/, where the answer was counted by hand."""

import sqlite3
from pathlib import Path

from clinic.pipeline import run

ROOT = Path(__file__).parent.parent


def test_answer_on_sample(tmp_path):
    db = tmp_path / "out.db"
    run(ROOT / "sample", db)
    connection = sqlite3.connect(db)
    answer = connection.execute((ROOT / "clinic" / "question.sql").read_text()).fetchone()
    connection.close()
    assert answer == (12,)
