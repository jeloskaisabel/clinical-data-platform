"""Describe the shape of the raw CSV files without printing any patient value.

Usage: uv run python -m clinic.inspect_data --data path/to/folder [--drugs]
"""

import argparse
import csv
import hashlib
import re
from collections import Counter, defaultdict
from pathlib import Path

FILES = ("patients", "conditions", "medications", "observations")
DATE_COLUMNS = {"BIRTHDATE", "DEATHDATE", "START", "STOP", "DATE"}
HBA1C_CODE = "4548-4"


def shape(value: str) -> str:
    """Replace every digit with 9, so '2010-05-01' becomes '9999-99-99'."""
    return re.sub(r"\d", "9", value)


def inspect_file(path: Path) -> dict:
    """Read one CSV row by row and count what a cleaning rule would care about."""
    blanks: Counter = Counter()
    date_shapes: Counter = Counter()
    units: defaultdict[str, Counter] = defaultdict(Counter)  # lab code -> units
    names: dict[str, str] = {}  # code -> description
    drugs: Counter = Counter()
    seen: set[bytes] = set()
    rows = repeated = 0

    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        columns = list(reader.fieldnames or [])
        for row in reader:
            rows += 1
            # A short hash per row keeps memory low with 1.5M rows.
            values = "\x1f".join(row.get(column) or "" for column in columns)
            digest = hashlib.blake2b(values.encode(), digest_size=16).digest()
            if digest in seen:
                repeated += 1
            seen.add(digest)

            for column in columns:
                value = (row.get(column) or "").strip()
                if not value:
                    blanks[column] += 1
                elif column.upper() in DATE_COLUMNS:
                    date_shapes[(column, shape(value))] += 1
            code, name = row.get("CODE") or "", row.get("DESCRIPTION") or ""
            if "UNITS" in columns:
                units[code][(row.get("UNITS") or "").strip() or "(blank)"] += 1
                names.setdefault(code, name)
            if path.stem == "medications":
                drugs[name] += 1

    return {
        "columns": columns,
        "rows": rows,
        "repeated": repeated,
        "blanks": blanks,
        "date_shapes": date_shapes,
        "units": units,
        "names": names,
        "drugs": drugs,
    }


def print_report(name: str, report: dict) -> None:
    print(f"\n=== {name}.csv ===")
    print("columns:", ", ".join(report["columns"]))
    print(f"rows: {report['rows']:,}   exact repeats: {report['repeated']:,}")
    print("date shapes:")
    for (column, pattern), count in report["date_shapes"].most_common(12):
        print(f"  {column:<10} {pattern:<28} {count:,}")
    print("blank values:")
    for column, count in report["blanks"].most_common():
        print(f"  {column:<20} {count:,}")
    if report["units"]:
        print("HbA1c units:", dict(report["units"].get(HBA1C_CODE, {})))
        print("tests with more than one unit:")
        for code, counts in report["units"].items():
            if len(counts) > 1:
                print(f"  {code:<10} {report['names'][code]}: {dict(counts)}")
    if report["drugs"]:
        print(f"different drug names: {len(report['drugs'])} (use --drugs to list them)")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True, help="folder with the four CSVs")
    parser.add_argument("--drugs", action="store_true", help="also list every drug name")
    args = parser.parse_args()
    folder = args.data

    missing = [name for name in FILES if not (folder / f"{name}.csv").is_file()]
    if missing:
        raise SystemExit(f"Missing in {folder}: " + ", ".join(f"{m}.csv" for m in missing))
    for name in FILES:
        report = inspect_file(folder / f"{name}.csv")
        print_report(name, report)
        if args.drugs:
            for drug, count in report["drugs"].most_common():
                print(f"  {count:>7,}  {drug}")


if __name__ == "__main__":
    main()
