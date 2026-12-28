# Mini clinical data platform

Dumroo Hackathon 2026, problem 3. A pipeline that turns four raw CSV files of synthetic patient records into one clean, private dataset that researchers can query.

It answers this question:

> How many patients aged 18 or over when they started metformin, with type 2 diabetes, had at least one HbA1c above 5.7% after their first metformin date?

**Answer: 66 patients.** A second program that shares no code with the pipeline gives the same number ([docs/EVIDENCE.md](docs/EVIDENCE.md)).

**[Watch the demo](https://youtu.be/aJk7nKt7WPs)** (72 seconds)

![Terminal: the pipeline report, the answer, the reject log and two API replies](docs/images/demo.svg)

*Real output with the invented patients in `sample/`. The list of rules is left out to save space.*

## Review it in 2 minutes

You need [uv](https://docs.astral.sh/uv/) and the `sqlite3` command, which macOS already has. This uses the invented patients in `sample/`, so there is nothing to download.

| Step | Command | What you will see |
|---|---|---|
| 1. Run the pipeline | `uv run python -m clinic.pipeline --data sample --db sample.db` | Rows read, saved, rejected and removed, and the rows each rule affected |
| 2. Answer the question | `sqlite3 sample.db < clinic/question.sql` | 12, the number counted by hand |
| 3. See the reject log | `sqlite3 sample.db "SELECT * FROM rejects"` | File, row number and reason, with no patient data |
| 4. Try four bad inputs | `uv run pytest tests/test_bad_inputs.py -v` | A wrong unit, an impossible date, an unknown patient and a query for one person, all refused |
| 5. Run every test | `uv run pytest` | All pass |

## Where each judging criterion is answered

| Criterion | Where to look |
|---|---|
| Data correctness (25) | [question.sql](clinic/question.sql), the independent check in [check_answer.py](tests/check_answer.py), and [EVIDENCE.md](docs/EVIDENCE.md) |
| Privacy and safety (25) | [privacy.py](clinic/privacy.py), [api.py](clinic/api.py), the four bad inputs in [test_bad_inputs.py](tests/test_bad_inputs.py), [test_privacy.py](tests/test_privacy.py) and [test_api.py](tests/test_api.py) |
| Code quality (20) | One small function per rule in [clean.py](clinic/clean.py), with [its tests](tests/test_clean.py) |
| Original thinking (15) | [What is different here](#what-is-different-here) and [DESIGN.md](docs/DESIGN.md) |
| Demo and explanation (15) | [Demo video](https://youtu.be/aJk7nKt7WPs) and [AI_LOG.md](AI_LOG.md) |

## How it works

```mermaid
flowchart LR
    A[Four CSV files] --> B[Clean each row]
    B -->|valid| C[Replace IDs with pseudonyms]
    B -->|rejected or repeated| D[(Reject log)]
    C --> E[(Private SQLite database)]
    E --> F[Research question]
    E --> G[Count API, refuses under 10]
```

## What is different here

- **The units were checked against the values, not only the labels.** Globulin says g/L, but its values only make sense in g/dL. Converting it would have damaged 12,773 results, so only the label changes.
- **The answer is computed twice.** `tests/check_answer.py` reads the raw files with no SQL and no code from the pipeline.
- **Each patient in `sample/` is there for a reason.** One turns 18 on the day metformin starts, another a day later. One has an HbA1c of exactly 5.7, another only on the same day.
- **A refusal reveals nothing.** The API gives the same message for 9 patients, for 1 and for none.

## Run it on other data

Any folder with `patients.csv`, `conditions.csv`, `medications.csv` and `observations.csv` in the same layout:

    uv run python -m clinic.pipeline --data path/to/folder
    sqlite3 clinic.db < clinic/question.sql

**The API** only gives counts of 10 or more:

    uv run python -m clinic.api --db sample.db

Then, from another terminal:

    curl "http://127.0.0.1:8000/count?diagnosis=44054006"        # 18 patients
    curl "http://127.0.0.1:8000/count?lab=4548-4&above=5.7"      # 18 patients
    curl "http://127.0.0.1:8000/count?drug=simvastatin"          # refused: fewer than 10

**To describe raw files** without printing any patient value:

    uv run python -m clinic.inspect_data --data path/to/folder

## Documents

| File | What it answers |
|---|---|
| [docs/DESIGN.md](docs/DESIGN.md) | What I decided, why, and what I left out |
| [docs/EVIDENCE.md](docs/EVIDENCE.md) | Which command checks each published number |
| [AI_LOG.md](AI_LOG.md) | What AI was used for, what it got wrong, and what I changed or rejected |

## Data

[Coherent Data Set](https://registry.opendata.aws/synthea-coherent-data/), MITRE, CC BY 4.0. All patients are synthetic. The data is not included here.
