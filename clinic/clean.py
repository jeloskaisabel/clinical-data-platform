"""Cleaning rules. Jeloska writes these; each rule is a small function we can test."""


def parse_date(raw: str) -> str | None:
    """Return the calendar date of `raw` as 'YYYY-MM-DD', or None if it is not valid.

    Expected behaviour:
        '2010-05-01'            -> '2010-05-01'
        '2010-05-01T23:30:00Z'  -> '2010-05-01'   (the day as written in the file)
        ''                      -> None
        '2010-13-45'            -> None
    """
    raise NotImplementedError("Tu turno: escribe esta regla")
