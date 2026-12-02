# Haematological adverse-event reporting in FDA FAERS

**Sejal Verma · Data analytics portfolio · 2026 Q3**  
Python · SQL (SQLite) · Interactive HTML dashboard

Try it here ->
https://sejal2verma4.github.io/-faers-haematology-analysis/

Across 421,330 eligible cases in the quarterly extract, 7,383 (1.75%) mentioned anaemia, neutropenia or thrombocytopenia. The analysis asks which frequently reported primary-suspect ingredients warrant a closer look for each reaction.

**[Open the dashboard file](index.html)** · **[Explore the results CSV](results/reporting_odds.csv)** · **[Learn the analysis](docs/walkthrough.md)**

Download the repository and open `index.html` in a browser to use the filters. GitHub's file viewer shows the HTML source. The dashboard works offline.

## Findings

| Exact reported term | Distinct eligible cases | Largest estimated ROR among the 20 selected ingredient labels | Co-reports | ROR (95% CI) |
|---|---:|---|---:|---:|
| Anaemia | 3,464 | Pembrolizumab | 51 | 2.36 (1.79–3.12) |
| Neutropenia | 3,036 | Lenalidomide | 173 | 4.31 (3.69–5.04) |
| Thrombocytopenia | 2,401 | Pembrolizumab | 43 | 2.88 (2.12–3.90) |

We counted three exact MedDRA Preferred Terms. Related terms such as febrile neutropenia were outside scope, and underlying disease or co-treatment may contribute to the observed reporting patterns.

A case can include several reactions. The three term counts therefore sum to more than 7,383. Six of 60 pairs met the exploratory review rule. Only 23 pairs had enough data for a displayed estimate. The CSV preserves all 60, including sparse pairs.

**Volume and disproportionality answer different questions.** Lenalidomide had more anaemia co-reports than pembrolizumab (75 vs 51), while pembrolizumab had the higher ROR (2.36 vs 1.55). The difference reflects how often anaemia appears relative to each ingredient's total case volume and its comparator.

## Reproduce the results

Use Python 3.9+ with SQLite window-function support (SQLite 3.25+). Python's standard library supplies every dependency. Download the original 2026 Q3 **ASCII ZIP** from the [FDA quarterly release index](https://fis.fda.gov/extensions/FPD-QDE-FAERS/FPD-QDE-FAERS.html). Run these commands from the unzipped project folder on macOS, with the original FDA archive in Downloads.

```bash
python3 analyze.py ~/Downloads/faers_ascii_2026q3.zip
open index.html
```

The script verifies the input field counts, reads the four required files from the ZIP and recreates the dashboard and results. The source archive fingerprint is in [cohort.json](results/cohort.json). Only aggregates are included in this repository.

## Cohort and methods

| Step | Retained |
|---|---:|
| DEMO report versions | 421,404 |
| Highest case version per case ID, breaking ties by highest primary ID | 421,403 |
| After removing case IDs on the quarter's deletion list | 421,401 |
| With a nonblank primary-suspect active-ingredient label and at least one nonblank reaction term | 421,330 |

1. [Cohort SQL](sql/01_cohort.sql) links drugs and reactions to the retained report version. It reduces each ingredient and each target term to distinct report IDs before counting pairs.
2. Select the 20 primary-suspect ingredient labels appearing in the most eligible cases, resolving ties alphabetically. Trim and uppercase the FDA active-ingredient field. Combination strings stay intact. Distinct spellings, salt forms and synonyms can remain separate.
3. [Reporting-odds SQL](sql/02_reporting_odds.sql) compares each selected label against **all other eligible cases**, including cases outside the top 20. A case may name multiple primary suspects. For each comparison, it contributes to exactly one cell.
4. Calculate crude RORs with log-Wald 95% intervals where all four cells are positive and at least five cases contain the pair. Flag pairs with at least ten co-reports and a lower bound above one. The review rule is descriptive and intervals are unadjusted for multiple comparisons.

[Receipt-month counts](results/receipt_month.csv) use the FDA receipt date. Seven eligible records have receipt dates preceding July and are retained because the source defines membership in the quarterly extract. [Reported sex](results/reported_sex.csv) includes a separate unknown category for 76,026 cases.

## Interpretation

FAERS captures suspected events reported to FDA. Underlying disease, co-medication, publicity and differential reporting can affect these comparisons. Primary-suspect status reflects the reporter's attribution. The database lacks a denominator of treated patients, so these results cannot quantify incidence, compare clinical safety or establish causality. Within-quarter deduplication cannot resolve distinct case IDs describing the same patient or later revisions. These findings can prioritise further review only. [FDA interpretation guidance](https://www.fda.gov/media/116522/download)

## Project files

| File | Purpose |
|---|---|
| `analyze.py` | Read the ZIP, run both SQL stages, check invariants and export results |
| `sql/` | Cohort definition and case-level reporting odds |
| `results/` | Aggregate outputs, quality counts and source fingerprint |
| `index.html` | Interactive offline dashboard |
| `dashboard.py`, `dashboard.template.html` | Rebuild the dashboard |
| `docs/walkthrough.md` | Guided exercises and a worked result |
