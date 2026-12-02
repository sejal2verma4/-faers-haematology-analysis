-- Select by exposure volume before looking at the three reactions.
CREATE TABLE counts AS
WITH top_names AS (
  SELECT ingredient, COUNT(*) AS exposed
  FROM exposure GROUP BY ingredient
  ORDER BY exposed DESC, ingredient LIMIT 20
), totals AS (
  SELECT t.term, COUNT(e.pid) AS affected
  FROM terms t LEFT JOIN event e USING(term) GROUP BY t.term
), overlaps AS (
  SELECT x.ingredient, e.term, COUNT(*) AS a
  FROM top_names n JOIN exposure x USING(ingredient) JOIN event e USING(pid)
  GROUP BY x.ingredient, e.term
)
SELECT n.ingredient, t.term, COALESCE(o.a,0) AS a,
       n.exposed - COALESCE(o.a,0) AS b,
       t.affected - COALESCE(o.a,0) AS c,
       (SELECT COUNT(*) FROM cohort) - n.exposed - t.affected + COALESCE(o.a,0) AS d
FROM top_names n CROSS JOIN totals t LEFT JOIN overlaps o USING(ingredient,term);

CREATE TABLE signals AS
WITH estimates AS (
  SELECT *, CASE WHEN a >= 5 AND MIN(b,c,d) > 0 THEN (1.0*a*d)/(b*c) END AS ror,
    CASE WHEN a >= 5 AND MIN(b,c,d) > 0 THEN sqrt(1.0/a+1.0/b+1.0/c+1.0/d) END AS se
  FROM counts
)
SELECT ingredient, term, a,b,c,d, ror,
       ror * exp(-1.96*se) AS lower95, ror * exp(1.96*se) AS upper95,
       CASE WHEN a >= 10 AND ror * exp(-1.96*se) > 1 THEN 1 ELSE 0 END AS review_flag
FROM estimates;
