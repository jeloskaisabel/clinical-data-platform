-- How many patients aged 18 or over when they started metformin, with type 2 diabetes,
-- had at least one HbA1c above 5.7% after their first metformin date?
--
-- Tables and columns used:
--   medications   patient, start, generic_name
--   conditions    patient, code                       ('44054006' is type 2 diabetes)
--   patients      id, birthdate
--   observations  patient, date, code, value_number, units   ('4548-4' is HbA1c, in '%')

WITH
-- Part 1: first metformin date of each patient, counting any metformin row.
first_metformin AS (
    SELECT patient, MIN(start) AS first_date
    FROM medications
    WHERE generic_name LIKE '%metformin%'
    GROUP BY patient
)
-- Part 5: count patients, not rows. Parts 2 to 4 below decide who is counted.
SELECT COUNT(DISTINCT patient) AS patients
FROM first_metformin
JOIN patients ON patients.id = first_metformin.patient
-- Part 2: keep only patients with the type 2 diabetes diagnosis, from any date.
WHERE patient IN (
    SELECT patient
    FROM conditions
    WHERE code = '44054006'
)
-- Part 3: keep only patients who were already 18 on that first date.
  AND date(patients.birthdate, '+18 years') <= first_date
-- Part 4: keep only patients with an HbA1c above 5.7 on a later day.
  AND EXISTS (
      SELECT 1
      FROM observations
      WHERE observations.patient = first_metformin.patient
        AND observations.code = '4548-4'
        AND observations.units = '%'
        AND observations.value_number > 5.7
        AND observations.date > first_metformin.first_date
  );
