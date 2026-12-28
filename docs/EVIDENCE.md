# Evidence

Every number in the README, the proposal or the video has a row here, with the command that checks it.
A claim without a row is not published. Never paste patient rows here.

| Id | Claim | How to check it | Result (La Paz time) |
|---|---|---|---|
| E1 | The four files have the row counts given in the brief | `uv run python -m clinic.inspect_data --data <folder>` | patients 3,539; conditions 35,874; medications 371,210; observations 1,480,409 (Dec 27, 16:56) |
| E2 | Only `observations.csv` has exact repeated rows | `uv run python -m clinic.inspect_data --data <folder>` | 1,249 in observations, 0 in the other three (Dec 27, 16:56) |
| E3 | HbA1c has a single unit, and five other tests have two | `uv run python -m clinic.inspect_data --data <folder>` | HbA1c: 31,234 rows, all in %. Two units: 33914-3, 10834-0, 6768-6, 1742-6, 1920-8 (Dec 27, 16:56) |
| E4 | 66 patients answer the research question | `uv run python -m clinic.pipeline --data <folder>`, then `sqlite3 clinic.db < clinic/question.sql` | 66, before and after repeats, units and pseudonyms (Dec 27, 21:08 and 22:39) |
| E5 | A second version in plain Python, with no SQL and no shared code, gives the same answer | `uv run python tests/check_answer.py --data <folder>` | 66 (Dec 27, 23:24) |
| E6 | The answer on the invented `sample/` patients matches the hand count | `uv run pytest tests/test_question.py` | 12 (Dec 27, 21:08) |
| E7 | 1,249 repeated rows are removed and logged, and no row is lost | `uv run python -m clinic.pipeline --data <folder>` | observations: 1,480,409 read = 1,479,160 saved + 1,249 removed (Dec 27, 22:39) |
| E8 | Rows affected by each rule, as listed in `docs/DESIGN.md` | Same command, second part of the report | Same numbers (Dec 27, 22:39) |
| E9 | No original identifier reaches the database or the report | `uv run pytest tests/test_privacy.py` | Passes on `sample/`. A one-time search of the real data also found 0 (Dec 27, 22:39) |
| E10 | The API refuses counts under 10 with one message, including 0 | `uv run pytest tests/test_api.py` | Passes on `sample/` (Dec 27, 23:15) |
| E11 | Four bad inputs are refused, each with its reason | `uv run pytest tests/test_bad_inputs.py` | 4 pass (Dec 28, 08:23) |
| E12 | A tablet that combines metformin with another drug is counted | `uv run pytest tests/test_question.py` | Passes, and the real answer stays at 66 (Dec 28, 08:23) |
