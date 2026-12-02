"""Reproduce the 2026 Q3 portfolio outputs from the original ASCII ZIP."""
import argparse
import csv
import hashlib
import io
import json
import math
import sqlite3
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"


def records(archive, table, columns):
    with archive.open(f"ASCII/{table}26Q3.txt") as stream:
        lines = io.TextIOWrapper(stream, encoding="latin-1")
        header = next(lines).rstrip("\r\n").split("$")
        indices = [header.index(col) for col in columns]
        for number, line in enumerate(lines, 2):
            fields = line.rstrip("\r\n").split("$")
            if len(fields) != len(header):
                raise ValueError(f"{table} line {number}: unexpected field count")
            yield tuple(fields[i].strip() for i in indices)


def load(db, archive):
    db.executescript("""
        CREATE TABLE demo(pid INTEGER PRIMARY KEY, caseid INTEGER, version INTEGER, received TEXT, sex TEXT);
        CREATE TABLE deleted(caseid INTEGER PRIMARY KEY);
        CREATE TABLE drug(pid INTEGER, ingredient TEXT);
        CREATE TABLE reac(pid INTEGER, term TEXT);
    """)
    demographic = records(archive, "DEMO", ["primaryid","caseid","caseversion","fda_dt","sex"])
    db.executemany("INSERT INTO demo VALUES (?,?,?,?,?)",
                   ((int(pid), int(case), int(v), dt, sex) for pid,case,v,dt,sex in demographic))
    with archive.open("Deleted/DELETE26Q3.txt") as lines:
        db.executemany("INSERT OR IGNORE INTO deleted VALUES (?)", ((int(s),) for s in lines if s.strip()))
    drugs = records(archive, "DRUG", ["primaryid","role_cod","prod_ai"])
    db.executemany("INSERT INTO drug VALUES (?,?)",
                   ((int(pid), name.upper()) for pid, role, name in drugs if role == "PS" and name))
    reactions = records(archive, "REAC", ["primaryid","pt"])
    db.executemany("INSERT INTO reac VALUES (?,?)", ((int(pid), pt) for pid, pt in reactions if pt))
    db.executescript("CREATE INDEX drug_pid ON drug(pid); CREATE INDEX reac_pid ON reac(pid);")


def run(path):
    RESULTS.mkdir(exist_ok=True)
    db = sqlite3.connect("")  # Temporary on-disk database, removed on close.
    db.create_function("sqrt", 1, lambda x: math.sqrt(x) if x is not None else None)
    db.create_function("exp", 1, lambda x: math.exp(x) if x is not None else None)
    with ZipFile(path) as archive:
        load(db, archive)
    for script in sorted((ROOT / "sql").glob("*.sql")):
        db.executescript(script.read_text())
    queries = {
        "demo_rows": "SELECT COUNT(*) FROM demo",
        "distinct_cases": "SELECT COUNT(DISTINCT caseid) FROM demo",
        "after_deletions": "SELECT COUNT(*) FROM latest",
        "eligible_cases": "SELECT COUNT(*) FROM cohort",
        "target_cases": "SELECT COUNT(DISTINCT pid) FROM event"
    }
    audit = {k: db.execute(q).fetchone()[0] for k,q in queries.items()}
    audit["events"] = dict(db.execute("SELECT t.term, COUNT(e.pid) FROM terms t LEFT JOIN event e USING(term) GROUP BY t.term"))
    for name, grouping in [("receipt_month", "substr(received,1,6)"), ("reported_sex", "sex")]:
        summary = db.execute(f"""
            SELECT COALESCE(NULLIF({grouping},''),'Unknown') AS category, COUNT(*) AS eligible,
                   SUM(EXISTS(SELECT 1 FROM event e WHERE e.pid=c.pid)) AS any_target
            FROM cohort c JOIN demo USING(pid) GROUP BY category ORDER BY category
        """).fetchall()
        assert sum(r[1] for r in summary) == audit["eligible_cases"]
        assert sum(r[2] for r in summary) == audit["target_cases"]
        with (RESULTS / f"{name}.csv").open("w", newline="") as out:
            writer = csv.writer(out)
            writer.writerow([name, "eligible_cases", "target_cases"])
            writer.writerows(summary)
    with path.open("rb") as stream:
        audit["source_sha256"] = hashlib.sha256(stream.read()).hexdigest()
    rows = db.execute("SELECT * FROM signals ORDER BY term, a DESC, ingredient")
    fields = [c[0] for c in rows.description]
    signals = [dict(zip(fields, r)) for r in rows]
    assert len(signals) == 60 and len({(r["ingredient"],r["term"]) for r in signals}) == 60
    for r in signals:
        cells = [r[k] for k in "abcd"]
        assert min(cells) >= 0 and sum(cells) == audit["eligible_cases"]
        assert r["a"] + r["c"] == audit["events"][r["term"]]
        if r["ror"] is not None:
            assert 0 < r["lower95"] < r["ror"] < r["upper95"]
    with (RESULTS / "reporting_odds.csv").open("w", newline="") as out:
        writer = csv.DictWriter(out, fields)
        writer.writeheader()
        writer.writerows(signals)
    (RESULTS / "cohort.json").write_text(json.dumps(audit, indent=2) + "\n")
    from dashboard import render
    render(audit, signals)
    db.close()
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    run(parser.parse_args().archive)
