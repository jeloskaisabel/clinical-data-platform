"""Load the four CSV files into one SQLite database and log every row left out.

Usage: uv run python -m clinic.pipeline --data path/to/folder [--db clinic.db]
"""

import argparse
import csv
import hashlib
import sqlite3
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from clinic.clean import (
    UNIT_RULES,
    generic_name,
    is_repeat,
    parse_date,
    parse_number,
    to_standard_unit,
)

from clinic.privacy import load_key, pseudonym


@dataclass(frozen=True)
class Table:
    """What we keep from one CSV file. Identifiers are handled apart, in PSEUDONYMS."""

    columns: tuple[str, ...]
    required: tuple[str, ...]  # a row without one of these is rejected
    dates: tuple[str, ...]


TABLES = {
    "patients": Table(
        columns=("Id", "BIRTHDATE", "DEATHDATE", "MARITAL", "RACE", "ETHNICITY", "GENDER"),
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

# Columns stored only as made-up IDs: file -> {stored column: (kind, original columns)}.
RECORD_IDS = {"PATIENT": ("patient", ("PATIENT",)), "ENCOUNTER": ("encounter", ("ENCOUNTER",))}
PSEUDONYMS = {
    "patients": {
        "Id": ("patient", ("Id",)),
        "NAME": ("name", ("FIRST", "LAST", "MAIDEN")),
        "ADDRESS": ("address", ("ADDRESS", "CITY", "STATE", "COUNTY", "ZIP", "LAT", "LON")),
        "BIRTHPLACE": ("birthplace", ("BIRTHPLACE",)),
        "SSN": ("ssn", ("SSN",)),
        "DRIVERS": ("license", ("DRIVERS",)),
        "PASSPORT": ("passport", ("PASSPORT",)),
    },
    "conditions": RECORD_IDS,
    "medications": {**RECORD_IDS, "PAYER": ("payer", ("PAYER",))},
    "observations": RECORD_IDS,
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


def key_of(raw: dict) -> bytes:
    """Return a short code of the whole row, to keep memory low with 1.5M rows."""
    return hashlib.blake2b("\x1f".join(raw.values()).encode(), digest_size=16).digest()


def standardize_unit(row: dict, standards: dict[str, str]) -> tuple[str | None, str | None]:
    """Convert a numeric lab result in place. Return the correction made and the reject reason.

    `standards` holds the one unit accepted for each test. A test without a rule in
    UNIT_RULES gets the first unit found in the file.
    """
    written = row["UNITS"]
    row["value_number"], row["UNITS"] = to_standard_unit(row["CODE"], row["value_number"], written)
    if standards.setdefault(row["CODE"], row["UNITS"]) != row["UNITS"]:
        return None, "unexpected unit"
    if row["UNITS"] != written:
        return f"corrected: {row['CODE']} from {written} to {row['UNITS']}", None
    return None, None


def load_file(
    connection: sqlite3.Connection, folder: Path, name: str, known: set[str], key: bytes
) -> dict:
    """Load one CSV file and return how many rows each rule affected.

    `known` holds the ids of the saved patients. Loading patients.csv fills it.
    """
    table = TABLES[name]
    counts = {"read": 0, "saved": 0, "rejected": 0, "removed": 0}
    rules: Counter = Counter()
    seen: set[bytes] = set()
    standards = {code: unit for (code, _), (unit, _, _) in UNIT_RULES.items()}
    added, source, rule = ADDED.get(name, (None, None, None))
    private = PSEUDONYMS[name]
    stored = list(dict.fromkeys((*table.columns, *([added] if added else []), *private)))
    originals = [column for _, columns in private.values() for column in columns]
    needed = dict.fromkeys((*table.columns, *originals))
    connection.execute(f"CREATE TABLE {name} ({', '.join(stored)})")
    insert = f"INSERT INTO {name} VALUES ({', '.join('?' * len(stored))})"

    with (folder / f"{name}.csv").open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        missing = [column for column in needed if column not in (reader.fieldnames or [])]
        if missing:
            raise SystemExit(f"{name}.csv: missing columns: {', '.join(missing)}")
        # Row 1 is the first row after the header.
        for number, raw in enumerate(reader, start=1):
            counts["read"] += 1
            row, corrections, reason = clean_row(raw, table)
            if not reason and name != "patients" and row["PATIENT"] not in known:
                reason = "unknown patient"
            if added and not reason:
                row[added] = rule(row[source])
                if row[added] is not None:
                    corrections.append(f"added: {added} from {source}")
            if not reason and row.get("value_number") is not None:
                correction, reason = standardize_unit(row, standards)
                corrections += [correction] if correction else []
            action = "rejected"
            if not reason and is_repeat(key_of(raw), seen):
                action, reason = "removed", "repeated row"
            if reason:
                counts[action] += 1
                rules[f"{action}: {reason}"] += 1
                connection.execute(
                    "INSERT INTO rejects VALUES (?, ?, ?, ?)", (name, number, action, reason)
                )
                continue
            if name == "patients":
                known.add(row["Id"])
            for column, (kind, columns) in private.items():
                row[column] = pseudonym(key, kind, *(raw[original] for original in columns))
            connection.execute(insert, [row[column] for column in stored])
            counts["saved"] += 1
            rules.update(corrections)
    return {**counts, "rules": rules}


def run(folder: Path, db: Path) -> dict[str, dict]:
    """Build the database from scratch and return the report of every file."""
    missing = [f"{name}.csv" for name in TABLES if not (folder / f"{name}.csv").is_file()]
    if missing:
        raise SystemExit(f"Missing files: {', '.join(missing)}")

    key = load_key(db.parent / ".secret_key")
    # Work on a temporary file, so a failed run never damages the last good database.
    temporary = db.with_suffix(".tmp.db")
    temporary.unlink(missing_ok=True)
    connection = sqlite3.connect(temporary)
    temporary.chmod(0o600)  # it holds birth dates, so only its owner can read it
    try:
        connection.execute("CREATE TABLE rejects (file, row_number, action, reason)")
        known: set[str] = set()
        # TABLES starts with patients, so every other file is checked against them.
        report = {name: load_file(connection, folder, name, known, key) for name in TABLES}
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
