"""Cleaning rules. Jeloska writes these; each rule is a small function we can test."""

import math
import re
from datetime import date

from clinic.drug_names import GENERIC_NAMES

# The dose starts at a number followed by its unit: ' 500 mg', ' 4000 unt'.
DOSE = re.compile(r"\s[\d.]+ (?:mg|unt)")
# An optional product code, then an amount or duration: 'nda020503 200 actuat', '24 hr'.
PREFIX = re.compile(r"^(?:nda\d+\s+)?[\d.]+ (?:hr|ml|actuat)")

# (test code, unit in the file) -> (standard unit, factor, offset).
UNIT_RULES = {
    # HbA1c: the published formula between the IFCC and NGSP scales.
    ("4548-4", "mmol/mol"): ("%", 0.09148, 2.152),
    # Liver enzymes: U and [iU] are two spellings of the same unit.
    ("1742-6", "[iU]/L"): ("U/L", 1, 0),
    ("1920-8", "[iU]/L"): ("U/L", 1, 0),
    ("6768-6", "[iU]/L"): ("U/L", 1, 0),
    # eGFR: this code is always per 1.73 m2, so only the label is incomplete.
    ("33914-3", "mL/min"): ("mL/min/{1.73_m2}", 1, 0),
    # Globulin: the values marked g/L are really g/dL, so only the label changes.
    ("10834-0", "g/L"): ("g/dL", 1, 0),
}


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


def clean_one_drug(text: str) -> str:
    """Return the generic name of a single drug: 'warfarin sodium 5 mg tablet' -> 'warfarin'."""
    without_brand = re.sub(r"\[.*?\]", "", text)
    without_dose = DOSE.split(without_brand)[0]
    without_prefix = PREFIX.sub("", without_dose)
    name = without_prefix.removesuffix("hydrochloride").strip()
    return GENERIC_NAMES.get(name, name)


def generic_name(raw: str) -> str | None:
    """Return the generic drug name in lowercase, or None if `raw` is blank.

    Expected behaviour:
        'Simvastatin 15 MG Oral Tablet'               -> 'simvastatin'
        '24 HR Metformin hydrochloride 750 MG Tablet' -> 'metformin'
        'Vitamin B 12 3 MG/ML Injectable Solution'    -> 'vitamin b 12'
        'Amoxicillin 300 MG / Clavulanate 100 MG'     -> 'amoxicillin / clavulanate'
        '   '                                         -> None
    """
    if not raw or not raw.strip():
        return None
    text = raw.strip().lower()

    # The spaces matter: ' / ' joins two drugs, but 'mg/ml' is one unit.
    return " / ".join(clean_one_drug(drug) for drug in text.split(" / "))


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


def is_repeat(row_key: bytes, seen: set[bytes]) -> bool:
    """Tell whether this row was already seen, and remember it for the next rows.

    `row_key` is a short code of the whole row: equal rows have equal codes.

    Expected behaviour, starting with an empty `seen`:
        first 'a'  -> False   (and 'a' is now in `seen`)
        first 'b'  -> False
        second 'a' -> True
    """
    if row_key in seen:
        return True
    seen.add(row_key)
    return False


def to_standard_unit(code: str, value: float, unit: str) -> tuple[float, str]:
    """Return the value and unit of a lab result in the standard unit of that test.

    UNIT_RULES says how to convert each (code, unit) pair:
        new value = value * factor + offset
    A pair without a rule is returned unchanged.

    Expected behaviour:
        ('4548-4', 53, 'mmol/mol') -> (about 7.0, '%')
        ('4548-4', 7.1, '%')       -> (7.1, '%')
        ('1742-6', 30, '[iU]/L')   -> (30, 'U/L')
    """
    rule = UNIT_RULES.get((code, unit))
    if rule is None:
        return value, unit

    standard_unit, factor, offset = rule
    return value * factor + offset, standard_unit

