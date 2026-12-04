#!/usr/bin/env python3
"""Export the CReM Bioinformatics Core project index as a CSV for new_paper_repo.py.

The index lives in a Google Sheet (Form Responses), published to the web as CSV —
the same URL the Shiny app polls. This reads it and renames the columns to the
names new_paper_repo.py --from-csv expects.

The mapping lives here rather than in new_paper_repo.py on purpose: the sheet's
headers are edited by whoever edits the Google Form, and they have already drifted
twice (the GEO column was removed; "Analysis Visalization" was renamed). When that
happens it should break in this one small file, loudly, not somewhere downstream.

    python scripts/crem_index_export.py -o projects.csv
    python scripts/crem_index_export.py -o projects.csv --id 26_09_02_Joe
    python scripts/new_paper_repo.py --from-csv projects.csv --project-id 26_09_02_Joe

Accessions are scraped out of the free-text columns, because the sheet has had no
dedicated GEO column since late 2026. Always check what lands in paper.yml.
"""
from __future__ import annotations

import argparse
import csv
import io
import re
import sys
import urllib.request

SHEET_CSV_URL = (
    "https://docs.google.com/spreadsheets/d/e/2PACX-1vRo0O3s8WPT_i5WsGFDOPklj2rPq6"
    "RSK4pDYNDFphqSU9BcGyiKrHhyQPi41NlZVAWdsAICxRcaHtGL/pub"
    "?gid=591485553&single=true&output=csv"
)

# new_paper_repo.py column  <-  sheet header
COLUMN_MAP = {
    "project_id":     "CReM Project ID",
    "dataset":        "Dataset Name OR GEO ID",
    "analysis_name":  "Analyst(s)",
    "corresponding_name": "Contact Person",
}
ACCESSION_SOURCES = ["Dataset Name OR GEO ID", "Other comments", "Sample Names"]
ACCESSION_RE = re.compile(r"\b(GSE\d{3,}|PRJNA\d{4,}|SRP\d{4,}|PXD\d{4,}|E-\w+-\d+)\b", re.I)
OUT_COLUMNS = ["project_id", "short_name", "dataset", "analysis_name", "analysis_email",
               "corresponding_name", "corresponding_email", "accessions", "shiny_url"]


def fetch(url: str) -> list[dict]:
    with urllib.request.urlopen(url, timeout=60) as fh:
        text = fh.read().decode("utf-8")
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows:
        sys.exit("The published sheet returned no rows. Is 'Publish to web' still on?")
    return rows


def check_headers(rows: list[dict]) -> None:
    have = set(rows[0].keys())
    missing = [src for src in COLUMN_MAP.values() if src not in have]
    if missing:
        sys.exit("The sheet no longer has these columns, so the mapping in "
                 f"COLUMN_MAP is out of date: {', '.join(missing)}\n"
                 f"Headers now present:\n  " + "\n  ".join(sorted(have)))


def accessions(row: dict) -> str:
    found: list[str] = []
    for col in ACCESSION_SOURCES:
        for hit in ACCESSION_RE.findall(row.get(col) or ""):
            if hit.upper() not in found:
                found.append(hit.upper())
    return ";".join(found)


def short_name(project_id: str) -> str:
    """26_09_02_Joe -> Joe_2026_  (year filled, topic left for a person)."""
    m = re.match(r"^(\d{2})_\d{2}_\d{2}_(.+)$", project_id)
    if not m:
        return ""
    return f"{m.group(2).split('_')[0].capitalize()}_20{m.group(1)}_"


def convert(rows: list[dict]) -> list[dict]:
    out = []
    for r in rows:
        pid = (r.get(COLUMN_MAP["project_id"]) or "").strip()
        if not pid:
            continue                      # rows with no project ID cannot be keyed
        out.append({
            "project_id": pid,
            "short_name": short_name(pid),
            "dataset": (r.get(COLUMN_MAP["dataset"]) or "").strip(),
            "analysis_name": (r.get(COLUMN_MAP["analysis_name"]) or "").strip(),
            "analysis_email": "",
            "corresponding_name": (r.get(COLUMN_MAP["corresponding_name"]) or "").strip(),
            "corresponding_email": "",
            "accessions": accessions(r),
            "shiny_url": "",
        })
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-o", "--out", default="projects.csv", help="output CSV (default: projects.csv)")
    ap.add_argument("--id", action="append", default=[], help="only these project IDs")
    ap.add_argument("--url", default=SHEET_CSV_URL, help="override the published-sheet URL")
    args = ap.parse_args()

    rows = fetch(args.url)
    check_headers(rows)
    out = convert(rows)
    if args.id:
        wanted = set(args.id)
        out = [r for r in out if r["project_id"] in wanted]
        for missing in sorted(wanted - {r["project_id"] for r in out}):
            print(f"warning: no row for {missing}", file=sys.stderr)

    with open(args.out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=OUT_COLUMNS)
        w.writeheader()
        w.writerows(out)

    print(f"{len(out)} projects -> {args.out}")
    skipped = len(rows) - len(convert(rows))
    if skipped:
        print(f"{skipped} sheet rows have no CReM Project ID and were skipped.")
    print("The sheet holds no email addresses, so analysis_email and "
          "corresponding_email are always blank; fill them in paper.yml.")

    named = sum(1 for r in out if r["analysis_name"])
    if named == 0:
        print(f"\nNote: the sheet's '{COLUMN_MAP['analysis_name']}' column is present "
              "but empty on every row, so analysis_name could not be filled for any\n"
              "project. Either start recording the analyst on the intake form, or drop\n"
              "the column. corresponding_name comes from "
              f"'{COLUMN_MAP['corresponding_name']}' and is populated.")
    elif named < len(out):
        print(f"{len(out) - named} of {len(out)} projects have no analyst recorded.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
