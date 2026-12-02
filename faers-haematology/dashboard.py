"""Build the offline dashboard from the same aggregates as the CSV."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def render(audit, signals):
    data = json.dumps({"audit": audit, "signals": signals}).replace("<", "\\u003c")
    html = (ROOT / "dashboard.template.html").read_text()
    (ROOT / "index.html").write_text(html.replace("__DATA__", data))
