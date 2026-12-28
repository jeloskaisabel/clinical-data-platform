import pytest

from clinic import clean
from clinic.clean import parse_date


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("2010-05-01", "2010-05-01"),
        ("2010-05-01T23:30:00Z", "2010-05-01"),
        ("  2010-05-01 ", "2010-05-01"),
        ("", None),
        ("2010-13-45", None),
        ("not a date", None),
    ],
)
def test_parse_date(raw, expected):
    assert parse_date(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        pytest.param("Simvastatin 15 MG Oral Tablet", "simvastatin", id="dose-and-form"),
        pytest.param("amLODIPine 3 MG Oral Tablet", "amlodipine", id="mixed-case"),
        pytest.param("metformin hydrochloride 500 MG Oral Tablet", "metformin", id="salt"),
        pytest.param(
            "24 HR Metformin hydrochloride 750 MG Extended Release Oral Tablet",
            "metformin",
            id="hours-before-name",
        ),
        pytest.param(
            "0.5 ML Epoetin Alfa 3000 UNT/ML Injection [Epogen]",
            "epoetin alfa",
            id="volume-before-name",
        ),
        pytest.param(
            "NDA000001 100 ACTUAT Albuterol 0.05 MG/ACTUAT Metered Dose Inhaler",
            "albuterol",
            id="code-before-name",
        ),
        pytest.param(
            "Amoxicillin 300 MG / Clavulanate 100 MG Oral Tablet",
            "amoxicillin / clavulanate",
            id="two-drugs",
        ),
        pytest.param(
            "Acetaminophen 300 MG / oxyCODONE Hydrochloride 4 MG Oral Tablet",
            "acetaminophen / oxycodone",
            id="two-drugs-with-salt",
        ),
        pytest.param(
            "Sodium Chloride 5 MG/ML Injectable Solution",
            "sodium chloride",
            id="salt-word-is-the-drug",
        ),
        pytest.param("Vitamin B 12 3 MG/ML Injectable Solution", "vitamin b 12", id="number-in-name"),
        pytest.param("Carbamazepine[Tegretol]", "carbamazepine", id="brand-without-dose"),
        pytest.param("", None, id="empty"),
        pytest.param("   ", None, id="only-spaces"),
    ],
)
def test_generic_name(raw, expected):
    assert clean.generic_name(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("7.1", 7.1),
        (" 7.1 ", 7.1),
        ("120", 120.0),
        ("-1.5", -1.5),
        ("", None),
        ("   ", None),
        ("Never smoker", None),
        ("nan", None),
        ("inf", None),
        (None, None),
    ],
)
def test_parse_number(raw, expected):
    assert clean.parse_number(raw) == expected


def test_is_repeat():
    seen = set()
    answers = [clean.is_repeat(key, seen) for key in (b"a", b"b", b"a", b"a", b"c")]
    assert answers == [False, False, True, True, False]
    assert seen == {b"a", b"b", b"c"}


@pytest.mark.parametrize(
    ("code", "value", "unit", "expected_value", "expected_unit"),
    [
        pytest.param("4548-4", 53, "mmol/mol", 7.0, "%", id="hba1c-converted"),
        pytest.param("4548-4", 7.1, "%", 7.1, "%", id="already-standard"),
        pytest.param("1742-6", 30, "[iU]/L", 30, "U/L", id="same-unit-other-spelling"),
        pytest.param("10834-0", 2.7, "g/L", 2.7, "g/dL", id="wrong-label"),
        pytest.param("0000-0", 5, "mg", 5, "mg", id="test-without-rule"),
    ],
)
def test_to_standard_unit(code, value, unit, expected_value, expected_unit):
    new_value, new_unit = clean.to_standard_unit(code, value, unit)
    assert new_value == pytest.approx(expected_value, abs=0.01)
    assert new_unit == expected_unit


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        pytest.param("Yaz 28 Day Pack", "drospirenone / ethinyl estradiol", id="brand"),
        pytest.param("Warfarin Sodium 3 MG Oral Tablet", "warfarin", id="other-salt"),
        pytest.param("ferrous sulfate 300 MG Oral Tablet", "ferrous sulfate", id="salt-is-the-drug"),
        pytest.param("Unknownbrand 28 Day Pack", "unknownbrand 28 day pack", id="not-in-table"),
    ],
)
def test_generic_name_from_the_table(raw, expected):
    assert clean.generic_name(raw) == expected
