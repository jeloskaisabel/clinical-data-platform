"""The API only gives counts of 10 or more. It runs here on the invented sample/ patients."""

import json
import threading
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

import pytest

from clinic.api import REFUSED, make_server
from clinic.pipeline import run

SAMPLE = Path(__file__).parent.parent / "sample"


@pytest.fixture(scope="module")
def ask(tmp_path_factory):
    """Start the real server on a free port and return a function that sends queries to it."""
    db = tmp_path_factory.mktemp("api") / "out.db"
    run(SAMPLE, db)
    server = make_server(db, port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def send(path):
        try:
            with urlopen(f"http://127.0.0.1:{server.server_port}{path}") as response:
                return response.status, json.load(response)
        except HTTPError as error:
            return error.code, json.load(error)

    yield send
    server.shutdown()
    server.server_close()


@pytest.mark.parametrize(
    ("path", "patients"),
    [
        ("/count?diagnosis=44054006", 18),
        ("/count?drug=metformin", 19),
        ("/count?drug=Metformin", 19),
        # Everyone saved except patient-16 (exactly 5.7) and patient-19 (5.2).
        ("/count?lab=4548-4&above=5.7", 18),
        ("/count?lab=4548-4&above=5.7&below=7.2", 18),
    ],
)
def test_counts_of_ten_or_more(ask, path, patients):
    assert ask(path) == (200, {"patients": patients})


@pytest.mark.parametrize(
    "path",
    [
        pytest.param("/count?diagnosis=15777000", id="one-patient"),
        pytest.param("/count?diagnosis=0", id="nobody"),
        pytest.param("/count?drug=simvastatin", id="one-patient-by-drug"),
        pytest.param("/count?lab=4548-4&above=8.5", id="one-patient-by-lab"),
        pytest.param("/count?lab=4548-4&above=5.7&below=5.9", id="narrow-range"),
        pytest.param("/count?drug=x'%20OR%20'1'='1", id="sql-injection"),
    ],
)
def test_small_counts_get_the_same_refusal(ask, path):
    assert ask(path) == (403, {"error": REFUSED})


@pytest.mark.parametrize(
    "path",
    [
        "/count",
        "/count?patient=patient-01",
        "/count?diagnosis=44054006&drug=metformin",
        "/count?diagnosis=44054006&diagnosis=1",
        "/count?lab=4548-4",
        "/count?lab=4548-4&above=high",
        "/count?drug=metformin&above=5",
    ],
)
def test_queries_we_do_not_support(ask, path):
    status, body = ask(path)
    assert status == 400
    assert list(body) == ["error"]
    assert "patient-01" not in body["error"]


def test_no_other_route_exists(ask):
    assert ask("/patients")[0] == 404


def test_missing_database_is_explained(tmp_path):
    with pytest.raises(SystemExit, match="Run clinic.pipeline first"):
        make_server(tmp_path / "none.db", port=0)
