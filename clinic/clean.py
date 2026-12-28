"""Cleaning rules. Jeloska writes these; each rule is a small function we can test."""

import math
import re
from datetime import date

# The dose starts at a number followed by its unit: ' 500 mg', ' 4000 unt'.
DOSE = re.compile(r"\s[\d.]+ (?:mg|unt)")
# An optional product code, then an amount or duration: 'nda020503 200 actuat', '24 hr'.
PREFIX = re.compile(r"^(?:nda\d+\s+)?[\d.]+ (?:hr|ml|actuat)")


def parse_date(raw: str) -> str | None:
    """Return the calendar date of `raw` as 'YYYY-MM-DD', or None if it is not valid.

    Expected behaviour:
        '2010-05-01'            -> '2010-05-01'
        '2010-05-01T23:30:00Z'  -> '2010-05-01'   (the day as written in the file)
        ''                      -> None
        '2010-13-45'            -> None
    """
    if not raw:
        return None
    trimmed_value = raw.strip()
    date_portion = trimmed_value.split("T", 1)[0]

    try:
        calendar_date = date.fromisoformat(date_portion)
    except ValueError:
        return None

    return calendar_date.isoformat()


def generic_name(raw: str) -> str | None:
    """Return the generic drug name in lowercase, or None if `raw` is blank.

    Expected behaviour:
        'Simvastatin 15 MG Oral Tablet'               -> 'simvastatin'
        '24 HR Metformin hydrochloride 750 MG Tablet' -> 'metformin'
        'Vitamin B 12 3 MG/ML Injectable Solution'    -> 'vitamin b 12'
        '   '                                         -> None
    """
    if not raw or not raw.strip():
        return None
    text = raw.strip().lower()

    without_dose = DOSE.split(text)[0]
    without_prefix = PREFIX.sub("", without_dose)
    return without_prefix.removesuffix("hydrochloride").strip()


def parse_number(raw: str) -> float | None:
    """Return a lab value as a number, or None if it is not a usable number.

    Expected behaviour:
        '7.1'          -> 7.1
        ' 7.1 '        -> 7.1
        ''             -> None
        'Never smoker' -> None
        'nan', 'inf'   -> None   (float() accepts them, but they are not lab values)
    """
    if not raw:
        return None
    try:
        number = float(raw)
    except ValueError:
        return None

    return number if math.isfinite(number) else None
