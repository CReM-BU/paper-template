#!/usr/bin/env python3
"""Create a new CReM paper repository with paper.yml already filled in.

Run by the Bioinformatics Core when a project starts, so students never type
the metadata. Needs the GitHub CLI (`gh`), logged in with rights on the org.

Two ways to give the details:

  1) On the command line
     python new_paper_repo.py --short-name Doe_2026_Pericyte \\
         --project-id 26_01_15_pericyte \\
         --analysis "Jane Doe <jdoe@bu.edu>" \\
         --corresponding "Darrell Kotton <dkotton@bu.edu>"

  2) From a CSV export of the project index (one row per project)
     python new_paper_repo.py --from-csv projects.csv --project-id 26_01_15_pericyte
     Expected columns (extra columns are ignored, names are case-insensitive):
       project_id, short_name, dataset, analysis_name, analysis_email,
       corresponding_name, corresponding_email, accessions, shiny_url
     Several project IDs or accessions in one cell: separate with ';'.

Add --dry-run to write paper.yml into ./<short-name>/ without touching GitHub.
New repositories are private by default; make them public at publication.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ORG = "CReM-BU"
TEMPLATE = "CReM-BU/paper-template"
PROJECT_RE = re.compile(r"^\d{2}_\d{2}_\d{2}_\S+$")
NAME_RE = re.compile(r"^[A-Za-z0-9._-]+$")


def q(text: str) -> str:
    """YAML-safe scalar ('' stays empty so the field reads as missing)."""
    return json.dumps(text, ensure_ascii=False) if text else ""


def yaml_list(items: list[str]) -> str:
    return "\n".join(f"  - {q(i)}" for i in items) if items else "  -"


def render_paper_yml(d: dict) -> str:
    text = f"""# paper.yml
# Filled in by the Bioinformatics Core at project start.
# Everything else in the README is generated from this file and from the code.
# Leave a field empty if you do not have it yet. The README will say what is missing.

# draft:      work in progress. Gaps in the README are shown as reminders, not errors.
# submission: switch to this when the paper is submitted. The checks then fail
#             until every required field and figure script is in place.
stage: draft

# Short name for the repo heading: FirstAuthor_Year_CellType
short_name: {q(d['short_name'])}

# Paper DOI, once it exists (preprint DOI is fine until the paper is out).
# Authors, journal, pages, year and PMID are fetched from this.
doi:

# CReM Bioinformatics Core project key(s), format YY_MM_DD_name.
# Either a bare key, or with the details shown in README section 1:
#   - id: 26_01_15_name
#     dataset: scRNA-seq of iPSC-derived pericytes
#     contact: who submitted it        (defaults to the analysis contact)
crem_project_ids:
{project_list(d['project_ids'], d.get('dataset', ''))}

# Data accessions (GEO GSE, SRA PRJNA, ProteomeXchange PXD, ...).
# Zenodo records go here too, as their DOI (10.5281/zenodo.1234567).
# Either a bare accession, or with a description used in the table and the availability statement:
#   - id: GSE123456
#     description: bulk RNA-seq
accessions:
{yaml_list(d['accessions'])}

# Who to ask.
contacts:
  analysis:
    name: {q(d['analysis_name'])}
    email: {q(d['analysis_email'])}
  corresponding:
    name: {q(d['corresponding_name'])}
    email: {q(d['corresponding_email'])}

# Optional
shiny_url: {q(d['shiny_url'])}
archive_doi:             # Zenodo DOI of the archived code release
keywords: []             # for CITATION.cff; empty = single-cell, RNA-seq, reproducible-research
expected_runtime:        # e.g. "about 2 h on 16 cores, 64 GB RAM"
key_packages: []         # packages to highlight in the README; empty = sensible defaults
"""
    return "\n".join(line.rstrip() for line in text.splitlines()) + "\n"


def project_list(ids: list[str], dataset: str) -> str:
    if not ids:
        return "  -"
    if not dataset:
        return yaml_list(ids)
    return "\n".join(f"  - id: {q(i)}\n    dataset: {q(dataset)}" for i in ids)


def parse_person(text: str) -> tuple[str, str]:
    """'Jane Doe <jdoe@bu.edu>' -> ('Jane Doe', 'jdoe@bu.edu')."""
    text = (text or "").strip()
    m = re.match(r"^(.*?)\s*<([^>]+)>\s*$", text)
    return (m.group(1).strip(), m.group(2).strip()) if m else (text, "")


def split_cell(text: str) -> list[str]:
    return [t.strip() for t in re.split(r"[;,]", text or "") if t.strip()]


def from_csv(path: Path, project_id: str) -> dict:
    with path.open(newline="", encoding="utf-8-sig") as fh:
        rows = [{(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
                for row in csv.DictReader(fh)]
    hits = [r for r in rows if project_id in split_cell(r.get("project_id", ""))]
    if len(hits) != 1:
        sys.exit(f"Expected exactly one row with project_id {project_id}, found {len(hits)}.")
    r = hits[0]
    return {
        "short_name": r.get("short_name", ""),
        "project_ids": split_cell(r.get("project_id", "")),
        "accessions": split_cell(r.get("accessions", "")),
        "analysis_name": r.get("analysis_name", ""), "analysis_email": r.get("analysis_email", ""),
        "corresponding_name": r.get("corresponding_name", ""),
        "corresponding_email": r.get("corresponding_email", ""),
        "shiny_url": r.get("shiny_url", ""), "dataset": r.get("dataset", ""),
    }


def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    print("  $ " + " ".join(cmd))
    return subprocess.run(cmd, check=True, text=True, **kw)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project-id", action="append", default=[], help="CReM project key (repeatable)")
    ap.add_argument("--short-name", help="FirstAuthor_Year_CellType; also the repository name")
    ap.add_argument("--analysis", help='"Name <email>"')
    ap.add_argument("--corresponding", help='"Name <email>"')
    ap.add_argument("--accession", action="append", default=[], help="repeatable")
    ap.add_argument("--shiny-url", default="")
    ap.add_argument("--dataset", default="", help='what the data are, e.g. "scRNA-seq of iPSC-derived AT2 cells"')
    ap.add_argument("--from-csv", type=Path, help="project index export")
    ap.add_argument("--public", action="store_true", help="create a public repo (default: private)")
    ap.add_argument("--dry-run", action="store_true", help="write paper.yml locally, do not touch GitHub")
    args = ap.parse_args()

    if args.from_csv:
        if len(args.project_id) != 1:
            sys.exit("--from-csv needs exactly one --project-id to pick the row.")
        d = from_csv(args.from_csv, args.project_id[0])
        if args.short_name:
            d["short_name"] = args.short_name
        if args.dataset:
            d["dataset"] = args.dataset
        d["accessions"] += args.accession
    else:
        an, ae = parse_person(args.analysis)
        cn, ce = parse_person(args.corresponding)
        d = {"short_name": args.short_name or "", "project_ids": args.project_id,
             "accessions": args.accession, "analysis_name": an, "analysis_email": ae,
             "corresponding_name": cn, "corresponding_email": ce, "shiny_url": args.shiny_url,
             "dataset": args.dataset}

    problems = []
    if not d["short_name"] or not NAME_RE.match(d["short_name"]):
        problems.append("short name is required: letters, digits, '.', '_' or '-' only")
    if not d["project_ids"]:
        problems.append("at least one project ID is required")
    problems += [f"project ID not in YY_MM_DD_name format: {p}"
                 for p in d["project_ids"] if not PROJECT_RE.match(p)]
    if problems:
        sys.exit("Cannot continue:\n- " + "\n- ".join(problems))

    content = render_paper_yml(d)
    name = d["short_name"]

    if args.dry_run:
        out = Path(name)
        out.mkdir(exist_ok=True)
        (out / "paper.yml").write_text(content)
        print(f"Dry run. Wrote {out / 'paper.yml'}. Nothing was created on GitHub.")
        return 0

    full = f"{ORG}/{name}"
    print(f"Creating {full} from {TEMPLATE}")
    run(["gh", "repo", "create", full, "--template", TEMPLATE,
         "--public" if args.public else "--private",
         "--description", f"Analysis code for {name} (CReM project {', '.join(d['project_ids'])})"])

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / name
        for attempt in range(10):          # template files can take a few seconds to appear
            if work.exists():
                subprocess.run(["rm", "-rf", str(work)], check=True)
            run(["gh", "repo", "clone", full, str(work)], capture_output=True)
            if (work / "README.md").exists():
                break
            time.sleep(3)
        else:
            sys.exit("Repository was created but the template files did not appear. "
                     "Add paper.yml by hand or rerun later.")
        (work / "paper.yml").write_text(content)
        # Build the README once now, so the very first commit has no template placeholders.
        builder = work / "scripts" / "build_readme.py"
        if builder.exists():
            built = subprocess.run([sys.executable, str(builder), "--repo", str(work), "--offline"],
                                   capture_output=True, text=True)
            if built.returncode != 0:
                print("  note: could not pre-build the README here (is pyyaml installed?). "
                      "The GitHub Action will build it on the first push.")
        run(["git", "-C", str(work), "add", "paper.yml", "README.md", "CITATION.cff"])
        run(["git", "-C", str(work), "commit", "-m", "Add project metadata (paper.yml)"])
        run(["git", "-C", str(work), "push"])

    print(f"\nDone: https://github.com/{full}")
    print("The README rebuilds itself on every push.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
