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
