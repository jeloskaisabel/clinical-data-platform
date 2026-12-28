"""Answer the research question again from the raw CSV files, without SQL or the pipeline.

It shares no code with clinic/, so the same number from both is real evidence.

Usage: uv run python tests/check_answer.py --data path/to/folder
"""

import argparse
import csv
from datetime import date
from pathlib import Path


def rows(folder: Path, name: str):
    with (folder / f"{name}.csv").open(newline="", encoding="utf-8-sig") as handle:
        yield from csv.DictReader(handle)


def day(text: str) -> date | None:
    try:
        return date.fromisoformat(text.strip()[:10])
    except ValueError:
        return None


def is_adult(birth: date, on: date) -> bool:
    had_birthday = (on.month, on.day) >= (birth.month, birth.day)
    return on.year - birth.year - (0 if had_birthday else 1) >= 18


def answer(folder: Path) -> int:
    births = {row["Id"]: day(row["BIRTHDATE"]) for row in rows(folder, "patients")}
    diabetic = {row["PATIENT"] for row in rows(folder, "conditions") if row["CODE"] == "44054006"}

    first: dict[str, date] = {}
    for row in rows(folder, "medications"):
        start = day(row["START"])
        if start and "metformin" in row["DESCRIPTION"].lower():
            first[row["PATIENT"]] = min(start, first.get(row["PATIENT"], start))

    eligible = {
        patient
        for patient, start in first.items()
        if patient in diabetic and births.get(patient) and is_adult(births[patient], start)
    }
    counted = set()
    for row in rows(folder, "observations"):
        if row["CODE"] != "4548-4" or row["UNITS"] != "%" or row["PATIENT"] not in eligible:
            continue
        taken = day(row["DATE"])
        if row["VALUE"] and float(row["VALUE"]) > 5.7 and taken and taken > first[row["PATIENT"]]:
            counted.add(row["PATIENT"])
    return len(counted)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True, help="folder with the four CSVs")
    print(answer(parser.parse_args().data))
