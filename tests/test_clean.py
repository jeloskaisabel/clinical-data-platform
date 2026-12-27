import pytest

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
