# Learn the project by reproducing one result

## 1. Read the output first

Open `index.html`, choose Neutropenia and sort by case count. Find lenalidomide. The row shows 173 co-reports and an ROR of 4.31. Write down what you think each number counts. Compare your answer with the calculation below.

## 2. Follow a case across the source tables

Open `analyze.py` and find `load`. DEMO tells you which version of a case to use. DRUG can list multiple drugs and their roles. REAC can list several reported reactions. The deletion list uses case IDs. The join to the drug and reaction records uses the retained primary ID, which identifies a report version.

Imagine a report with two identical drug entries and three reaction entries. Joining the raw rows would produce six rows. Look for the two SELECT DISTINCT statements in the first SQL file. They ensure each distinct ingredient and each exact reaction occurs once per eligible case before pairing.

Run the command in the README and check that your eligible case count is 421,330. If it differs, compare your source checksum to the published one before interpreting the output.

## 3. Rebuild the four cells

Filter the results CSV to LENALIDOMIDE and Neutropenia.

| In eligible cases | Neutropenia present | Neutropenia absent |
|---|---:|---:|
| Lenalidomide listed as primary suspect | a = 173 | b = 5,783 |
| Lenalidomide absent from primary-suspect labels | c = 2,863 | d = 412,511 |

Check the margins yourself. The four cells sum to 421,330. The first column sums to 3,036 neutropenia cases. The first row sums to 5,956 lenalidomide cases. Reports where lenalidomide appears solely under another role can contribute to the second row.

In the Python terminal, reproduce the estimate and interval.

```python
from math import exp, sqrt
a, b, c, d = 173, 5783, 2863, 412511
ror = (a / b) / (c / d)
se = sqrt(1/a + 1/b + 1/c + 1/d)
print([round(x, 2) for x in (ror, ror * exp(-1.96 * se), ror * exp(1.96 * se))])
```

Expected output is `[4.31, 3.69, 5.04]`. Among eligible reports, the odds of mentioning neutropenia were 4.31 times as high in those naming lenalidomide as a primary suspect as in the comparator reports. Translating this into a patient's chance of developing neutropenia would require treatment exposure and outcome data that FAERS does not provide.

## 4. Read the SQL in execution order

In `01_cohort.sql`, explain why ROW_NUMBER partitions by case ID and orders by version. Then find the two EXISTS conditions. Which cases drop out at each stage? Check the README cohort table.

In `02_reporting_odds.sql`, trace one pair through top_names, totals and overlaps. The cross join generates 20 × 3 candidate pairs even when no co-report exists. The left join preserves zero-count pairs. In the last query, identify the separate thresholds for displaying an estimate and flagging it for review.

## 5. Change one decision and predict the result

In a spare copy of the project, change the review cutoff from ten co-reports to twenty. Predict which rows will lose a flag, rerun and compare both CSVs. The RORs and cohort size should stay identical. Explain why changing the lower-bound rule would affect flagging without changing the counts.

## 6. Recreate a view in Tableau

Connect to `results/reporting_odds.csv` as a text file. Drag ingredient to Rows and a to Columns. Filter term to exactly one reaction. Sort by descending a and show mark labels. Put ror, lower95 and upper95 on Tooltip as attributes. Compare the first two bars with the browser dashboard. Keep each estimate at the ingredient–term level when changing the view. Summing ratios across reactions has no statistical interpretation.

## Interview practice

- Why choose the 20 labels by overall volume? It fixes the shortlist independently of the three target outcomes, while leaving rare ingredients outside scope.
- What is the denominator? For each label, all eligible cases split into those naming it as a primary suspect and those without it as a primary suspect.
- What would you investigate next? For the lenalidomide example, explore confounding by indication and co-treatment. Repeat across quarters using cross-quarter case-version handling before interpreting persistence.
