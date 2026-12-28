# Design

Decisions are added here when they are made, with the reason.

## Path of the data

CSV files → cleaning → pseudonyms → SQLite → query and API that only return counts.

## Decisions

| Topic | Decision | Why |
|---|---|---|
| Database | SQLite | It comes with Python, it is a single file, and it allows SQL with nothing to install |
| Dates | Keep the calendar day as written in the file, with no time zone conversion | The brief asks for calendar dates as written |
| Lab values | Keep the original text and add a numeric column | In SQLite any text is greater than any number, so comparing the text with 5.7 would count wrong patients |
| Drug names | Text rules remove dose, form, brand in brackets and hydrochloride. A short table written by hand covers brands and other salts | `Metformin hydrochloride 500 MG` and `metformin` are the same drug. The text `Yaz 28 Day Pack` does not hold the generic name, so no rule could find it |
| Metformin rows | Any drug name that contains metformin, also combined with another drug | The brief says "any metformin row". This data has no combinations, but another folder could |
| Lab units | One accepted unit per test. Convert when I know the formula, reject the row when I do not | Two units in one test make a comparison such as `> 5.7` meaningless |
| Globulin unit | Change the label from g/L to g/dL and keep the value | 12,773 values marked g/L average 2.75, and the 10 marked g/dL average 3.23. Real g/L values would be ten times larger, so the label is wrong, not the number |
| Pseudonyms | HMAC-SHA256 with a secret key, for patient, encounter and payer IDs, name, address, birthplace, SSN, license and passport | The same original always gets the same made-up ID. A plain hash could be reversed by trying every SSN; without the key, HMAC cannot |
| Secret key | Created on the first run next to the database, readable only by its owner, never uploaded | Whoever has it could link made-up IDs to people |
| Birth date | Full date kept only in the private database, never in an output | The age on the first metformin day must be exact. With only the year, a 17 year old could count as 18 |
| Repeated rows | Rows equal in every column: keep the first, log the others as removed. Same patient, time and test with different values: keep both | I cannot know which value is right, and dropping one would be a guess |
| Unknown patients | Reject any record whose patient is not in the saved patients | Without a patient there is no age or diagnosis to study |
| Required fields | patients: `Id`, `BIRTHDATE`. conditions: `START`, `PATIENT`, `CODE`. medications: `START`, `PATIENT`, `DESCRIPTION`. observations: `DATE`, `PATIENT`, `CODE`, `VALUE` | Without one of these the row cannot be used. Other blanks are normal: an open treatment has no `STOP`, and quality of life scores have no `ENCOUNTER` |
| Query API | One filter per query: diagnosis, drug or lab value. Python's own web server, reachable only from the same computer | Combining filters makes it easier to single someone out. No library to install |
| Small counts | Under 10 is refused with the same message, also when nobody matches | A different message for 0 would reveal that nobody has that diagnosis |
| API logs | None | Someone could type a name or an ID in the address |
| Data folder | Always passed as an option | The pipeline must also run on other patients with the same layout |
| `sample/` folder | Invented rows inside the repository | Reviewers can try everything in minutes without the 340 MB download |

## Rows affected by each rule

On the real data. No row was rejected, so rejections are shown with `sample/` and the tests.

| File | Rule | Rows |
|---|---|---|
| medications | `START` reduced to the calendar day | 371,210 |
| medications | `STOP` reduced to the calendar day | 359,391 |
| medications | Generic drug name added | 371,210 |
| observations | `DATE` reduced to the calendar day | 1,479,160 |
| observations | Numeric value added | 1,370,852 |
| observations | Repeated row removed | 1,249 |
| observations | eGFR label completed, mL/min to mL/min/{1.73_m2} | 14,640 |
| observations | Globulin label corrected, g/L to g/dL | 12,773 |
| observations | Liver enzymes, [iU]/L to U/L | 30 |

## Several queries that together reveal one person

Refusing counts under 10 is not enough. If 50 patients have a lab value above 5.7 and 49 have it above 5.8, both answers are allowed, but the subtraction isolates one person. This is not coded. I would add, in this order:

1. **Fixed cut points.** Only accept lab thresholds from a short list for each test, so two queries cannot differ by a hair.
2. **Rounded answers.** Return counts rounded to the nearest 10, so a difference of one person is usually invisible.
3. **A check against earlier answers.** Keep the set of patients behind each answer, privately, and refuse a new query when it differs from an earlier one by fewer than 10 people. The check must cover all users together, because two people can share their answers.
4. **Random noise with a budget.** For public use, add a little noise to each count and limit the total number of answers (differential privacy). It gives the strongest protection, but the counts are no longer exact.

## Left out

| What | Why |
|---|---|
| Live hosted project | It is optional, and the time goes to correct data and privacy |

## Limits

- The API has no user accounts, so it must not be exposed to a network as it is.
- A brand that is not in `clinic/drug_names.py` keeps its brand name. The table was written by hand and not checked against RxNorm.
- The globulin rule assumes the wrong label seen in this data set. True g/L values would be mislabeled.
- A test with no rule in `UNIT_RULES` uses the first unit found in the file, and rows in other units are rejected.
- The private database still holds birth dates and clinical dates, so it must not be shared.
