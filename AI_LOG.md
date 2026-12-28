# AI log

I used Claude (Claude Code) for planning, code, tests and review. I made the decisions and wrote the logic of the cleaning rules and the main query. I've reviewed the code Claude wrote.

## Who wrote what

| Part | Me | Claude |
|---|---|---|
| Cleaning rules, `clinic/clean.py` | Logic of every rule | Signatures, tests, hints, and a final polish of names and comments |
| Research question, `clinic/question.sql` | All five parts | Outline, review, and a second version in Python to check the answer |
| Loading, pseudonyms and API | Decisions on repeats, unknown patients, required fields and birth date | Code and tests |
| Unit rules and drug name table | Approved the globulin correction | Both tables |
| Bad input tests | Expected response of each case | The four cases and the test setup |
| `sample/` patients and documents | Asked for changes to the documents | Files and text |

## What AI got wrong

| Mistake | How it was found | What changed |
|---|---|---|
| Proposed rules for repeats and blanks without citing the brief | I asked what the brief said | Compared the brief and the data before deciding |
| Started writing tests and hints for drug names before the names had been studied | I stopped it | Went back and took the rules from the 164 real names |
| Stored each patient's expenses, which are close to unique | Privacy review | Those columns are no longer stored |
| Expected 16 patients in two API tests | The tests failed | Counted again by hand: 18. The test was wrong, not the code |
| Approved a query that only matched the exact name `metformin` | Second review against the brief, which says "any metformin row" | I changed it to match combined tablets, and a new test covers it |
| `.gitignore` blocked every CSV, including the invented `sample/` files | Review of the setup | Added an exception for `sample/` |

## What I changed or rejected

- **Rejected:** Claude suggested replacing the web API with a terminal command to save time. I kept the API.
- **Changed:** the plan was to convert globulin from g/L to g/dL. When Claude compared the ranges, the label turned out to be wrong, not the values. I approved changing only the label, which kept 12,773 values from being damaged.
- **Not accepted on trust:** the answer, 66, was checked with a second program that shares no code with the pipeline.
