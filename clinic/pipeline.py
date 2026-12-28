"""Load the four CSV files into one SQLite database and log every row left out.

Usage: uv run python -m clinic.pipeline --data path/to/folder [--db clinic.db]
"""

import argparse
import csv
import sqlite3
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from clinic.clean import generic_name, parse_date, parse_number


@dataclass(frozen=True)
class Table:
    """What we keep from one CSV file. Columns not listed here are never stored."""

    columns: tuple[str, ...]
    required: tuple[str, ...]  # a row without one of these is rejected
    dates: tuple[str, ...]


# Names, addresses, coordinates and ID numbers such as SSN are left out on purpose.
TABLES = {
    "patients": Table(
        columns=("Id", "BIRTHDATE", "DEATHDATE", "MARITAL", "RACE", "ETHNICITY", "GENDER",
                 "HEALTHCARE_EXPENSES", "HEALTHCARE_COVERAGE"),
        required=("Id", "BIRTHDATE"),
        dates=("BIRTHDATE", "DEATHDATE"),
    ),
    "conditions": Table(
        columns=("START", "STOP", "PATIENT", "ENCOUNTER", "CODE", "DESCRIPTION"),
        required=("START", "PATIENT", "CODE"),
        dates=("START", "STOP"),
    ),
    "medications": Table(
        columns=("START", "STOP", "PATIENT", "PAYER", "ENCOUNTER", "CODE", "DESCRIPTION",
                 "BASE_COST", "PAYER_COVERAGE", "DISPENSES", "TOTALCOST", "REASONCODE",
                 "REASONDESCRIPTION"),
        required=("START", "PATIENT", "DESCRIPTION"),
        dates=("START", "STOP"),
    ),
    "observations": Table(
        columns=("DATE", "PATIENT", "ENCOUNTER", "CODE", "DESCRIPTION", "VALUE", "UNITS", "TYPE"),
        required=("DATE", "PATIENT", "CODE", "VALUE"),
        dates=("DATE",),
    ),
}

# Columns we add: file -> (new column, column it comes from, cleaning rule).
ADDED = {
    "medications": ("generic_name", "DESCRIPTION", generic_name),
    "observations": ("value_number", "VALUE", parse_number),
}


def clean_row(raw: dict, table: Table) -> tuple[dict, list[str], str | None]:
    """Return the clean row, the corrections made, and the reason to reject it (or None)."""
    # DictReader stores extra values under the key None and fills missing ones with None.
    if None in raw or None in raw.values():
        return {}, [], "wrong number of columns"

    row = {column: raw[column].strip() or None for column in table.columns}
    for column in table.required:
        if row[column] is None:
            return row, [], f"blank {column}"

    corrections = []
    for column in table.dates:
        written = row[column]
        if written is None:
            continue
        row[column] = parse_date(written)
        if row[column] is None and column in table.required:
            return row, [], f"invalid {column}"
        if row[column] is None:
            corrections.append(f"corrected: invalid {column} left blank")
        elif row[column] != written:
            corrections.append(f"corrected: {column} reduced to the calendar day")
    return row, corrections, None


def load_file(connection: sqlite3.Connection, folder: Path, name: str) -> dict:
    """Load one CSV file and return how many rows each rule affected."""
    table = TABLES[name]
    counts = {"read": 0, "saved": 0, "rejected": 0, "removed": 0}
    rules: Counter = Counter()
    added, source, rule = ADDED.get(name, (None, None, None))
    stored = table.columns + ((added,) if added else ())
    connection.execute(f"CREATE TABLE {name} ({', '.join(stored)})")
    insert = f"INSERT INTO {name} VALUES ({', '.join('?' * len(stored))})"

    with (folder / f"{name}.csv").open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        missing = [column for column in table.columns if column not in (reader.fieldnames or [])]
        if missing:
            raise SystemExit(f"{name}.csv: missing columns: {', '.join(missing)}")
        # Row 1 is the first row after the header.
        for number, raw in enumerate(reader, start=1):
            counts["read"] += 1
            row, corrections, reason = clean_row(raw, table)
            if reason:
                counts["rejected"] += 1
                rules[f"rejected: {reason}"] += 1
                connection.execute(
                    "INSERT INTO rejects VALUES (?, ?, 'rejected', ?)", (name, number, reason)
                )
                continue
            if added:
                row[added] = rule(row[source])
                if row[added] is not None:
                    corrections.append(f"added: {added} from {source}")
            connection.execute(insert, tuple(row.values()))
            counts["saved"] += 1
            rules.update(corrections)
    return {**counts, "rules": rules}


def run(folder: Path, db: Path) -> dict[str, dict]:
    """Build the database from scratch and return the report of every file."""
    missing = [f"{name}.csv" for name in TABLES if not (folder / f"{name}.csv").is_file()]
    if missing:
        raise SystemExit(f"Missing files: {', '.join(missing)}")

    # Work on a temporary file, so a failed run never damages the last good database.
    temporary = db.with_suffix(".tmp.db")
    temporary.unlink(missing_ok=True)
    connection = sqlite3.connect(temporary)
    try:
        connection.execute("CREATE TABLE rejects (file, row_number, action, reason)")
        report = {name: load_file(connection, folder, name) for name in TABLES}
        connection.commit()
    except BaseException:
        connection.close()
        temporary.unlink()
        raise
    connection.close()
    temporary.replace(db)
    return report


def print_report(report: dict[str, dict]) -> None:
    print(f"{'file':<14}{'read':>12}{'saved':>12}{'rejected':>12}{'removed':>12}")
    for name, counts in report.items():
        numbers = (counts[key] for key in ("read", "saved", "rejected", "removed"))
        print(f"{name:<14}" + "".join(f"{number:>12,}" for number in numbers))
    print("\nRows affected by each rule:")
    for name, counts in report.items():
        for rule, count in counts["rules"].most_common():
            print(f"  {name:<14}{count:>12,}  {rule}")


def main(arguments: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True, help="folder with the four CSVs")
    parser.add_argument("--db", type=Path, default=Path("clinic.db"), help="database to create")
    args = parser.parse_args(arguments)
    if args.db.suffix != ".db":
        parser.error("--db must end in .db")
    print_report(run(args.data, args.db))


if __name__ == "__main__":
    main()
