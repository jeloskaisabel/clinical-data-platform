"""Count patients by diagnosis, drug or lab value. It never returns a patient record.

Usage: uv run python -m clinic.api [--db clinic.db] [--port 8000]

    /count?diagnosis=44054006
    /count?drug=metformin
    /count?lab=4548-4&above=5.7        (above, below, or both)
"""

import argparse
import json
import sqlite3
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from clinic.clean import parse_number

MINIMUM = 10
# The same words for 9 patients, 1 or none, so the refusal itself reveals nothing.
REFUSED = f"Refused: fewer than {MINIMUM} patients match."
HELP = "Use one of: diagnosis=CODE, drug=NAME, or lab=CODE with above=NUMBER, below=NUMBER or both."

DIAGNOSIS = "SELECT count(DISTINCT patient) FROM conditions WHERE code = ?"
# The separators let 'oxycodone' match 'acetaminophen / oxycodone' but not part of a word.
DRUG = """SELECT count(DISTINCT patient) FROM medications
          WHERE instr(' / ' || generic_name || ' / ', ' / ' || ? || ' / ') > 0"""
LAB = """SELECT count(DISTINCT patient) FROM observations
         WHERE code = ? AND value_number > ? AND value_number < ?"""


def build_query(text: str) -> tuple[str, tuple] | None:
    """Turn 'drug=metformin' into SQL and its values, or None if we do not support it."""
    parsed = parse_qs(text)
    if any(len(values) > 1 for values in parsed.values()):
        return None
    filters = {name: values[0].strip() for name, values in parsed.items()}

    if set(filters) == {"diagnosis"}:
        return DIAGNOSIS, (filters["diagnosis"],)
    if set(filters) == {"drug"}:
        return DRUG, (filters["drug"].lower(),)
    if set(filters) in ({"lab", "above"}, {"lab", "below"}, {"lab", "above", "below"}):
        above = parse_number(filters.get("above", "-1e300"))
        below = parse_number(filters.get("below", "1e300"))
        if above is not None and below is not None:
            return LAB, (filters["lab"], above, below)
    return None


def answer(db: Path, url: str) -> tuple[int, dict]:
    """Return the HTTP status and the body for one request."""
    parts = urlsplit(url)
    if parts.path != "/count":
        return 404, {"error": "The only route is /count."}
    query = build_query(parts.query)
    if query is None:
        return 400, {"error": HELP}

    # Read only: no request can change the database.
    with closing(sqlite3.connect(f"{db.resolve().as_uri()}?mode=ro", uri=True)) as connection:
        patients = connection.execute(*query).fetchone()[0]
    if patients < MINIMUM:
        return 403, {"error": REFUSED}
    return 200, {"patients": patients}


def make_server(db: Path, port: int) -> ThreadingHTTPServer:
    if not db.is_file():
        raise SystemExit(f"{db.name} not found. Run clinic.pipeline first.")

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            status, body = answer(db, self.path)
            content = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        def log_message(self, *arguments) -> None:
            """Keep no log: someone could type a name or an ID in the address."""

    # 127.0.0.1: only this computer can reach the server.
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--db", type=Path, default=Path("clinic.db"), help="database to read")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    server = make_server(args.db, args.port)
    print(f"Counting patients at http://127.0.0.1:{server.server_port}/count (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
