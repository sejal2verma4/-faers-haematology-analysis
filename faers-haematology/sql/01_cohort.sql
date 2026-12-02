-- Keep one version per case within the quarter and apply its deletion list.
CREATE TABLE latest AS
WITH ranked AS (
  SELECT *, ROW_NUMBER() OVER (
    PARTITION BY caseid ORDER BY version DESC, pid DESC
  ) AS position
  FROM demo
)
SELECT pid, caseid FROM ranked
WHERE position = 1 AND caseid NOT IN (SELECT caseid FROM deleted);
CREATE UNIQUE INDEX latest_pid ON latest(pid);

-- The denominator requires both a named primary suspect and a coded reaction.
CREATE TABLE cohort AS
SELECT l.pid FROM latest l
WHERE EXISTS (SELECT 1 FROM drug d WHERE d.pid = l.pid)
  AND EXISTS (SELECT 1 FROM reac r WHERE r.pid = l.pid);
CREATE UNIQUE INDEX cohort_pid ON cohort(pid);

CREATE TABLE exposure AS
SELECT DISTINCT d.pid, d.ingredient FROM drug d JOIN cohort USING(pid);
CREATE INDEX exposure_name ON exposure(ingredient,pid);
CREATE TABLE terms(term TEXT PRIMARY KEY);
INSERT INTO terms VALUES ('Anaemia'), ('Neutropenia'), ('Thrombocytopenia');
CREATE TABLE event AS
SELECT DISTINCT r.pid, t.term
FROM reac r JOIN cohort USING(pid) JOIN terms t ON r.term = t.term COLLATE NOCASE;
CREATE UNIQUE INDEX event_pid ON event(pid,term);
