#!/usr/bin/env python3
"""Write the "Data and code availability" paragraph for the manuscript.

Reads paper.yml and the repository URL, prints text ready to paste.
Anything still unknown is printed in [SQUARE BRACKETS] so it cannot be missed.

Usage:
  python scripts/availability.py                 # plain paragraph
  python scripts/availability.py --style cell    # Cell Press three-bullet format
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

import yaml

PLACEHOLDER_RE = re.compile(r"#{3,}|^(tbd|todo|xxx+|n/?a|none)$", re.I)

REPOSITORIES = [
    (r"^GSE\d+$", "the Gene Expression Omnibus (GEO)"),
    (r"^(PRJ[NED][A-Z]\d+|SRP\d+)$", "the Sequence Read Archive (SRA)"),
    (r"^PXD\d+$", "the ProteomeXchange Consortium via PRIDE"),
    (r"^E-[A-Z]+-\d+$", "ArrayExpress"),
    (r"^phs\d+", "dbGaP"),
    (r"^EGA[SD]\d+$", "the European Genome-phenome Archive (EGA)"),
    (r"^syn\d+$", "Synapse"),
    (r"^10\.5281/zenodo\.\d+$", "Zenodo"),
]


def clean(value) -> str:
    if value is None:
        return ""
    text = str(value).strip()
    return "" if PLACEHOLDER_RE.search(text) else text


def normalize_accessions(value) -> list[tuple[str, str]]:
    """Accept 'GSE1', or {id: GSE1, description: bulk RNA-seq}. Returns (id, description)."""
    if value is None:
        return []
    if not isinstance(value, list):
        value = [value]
    out = []
    for item in value:
        if isinstance(item, dict):
            acc, desc = clean(item.get("id")), clean(item.get("description"))
        else:
            acc, desc = clean(item), ""
        if acc:
            out.append((acc, desc))
    return out


def repository_name(acc: str) -> str:
    for pattern, name in REPOSITORIES:
        if re.match(pattern, acc):
            return name
    return "[REPOSITORY]"


def repo_url(repo: Path) -> str:
    slug = os.environ.get("GITHUB_REPOSITORY")
    if slug:
        return f"{os.environ.get('GITHUB_SERVER_URL', 'https://github.com')}/{slug}"
    try:
        url = subprocess.run(["git", "-C", str(repo), "remote", "get-url", "origin"],
                             capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:
        url = ""
    url = re.sub(r"^git@([^:]+):", r"https://\1/", url)
    url = re.sub(r"\.git$", "", url)
    return url if url.startswith("http") else ""


def join_and(items: list[str]) -> str:
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def where(acc: str) -> str:
    if acc.startswith("10.5281/zenodo"):
        return f"Zenodo (https://doi.org/{acc})"
    return f"{repository_name(acc)} under accession number {acc}"


def data_sentence(accessions: list[tuple[str, str]]) -> str:
    if not accessions:
        return ("The data generated in this study have been deposited in [REPOSITORY] "
                "under accession number [ACCESSION PENDING].")
    if len(accessions) == 1:
        acc, desc = accessions[0]
        what = f"{desc} data" if desc else "data"
        return f"The {what} generated in this study have been deposited in {where(acc)}."
    parts = [f"{desc + ' data' if desc else 'data'} in {where(acc)}" for acc, desc in accessions]
    return "The data generated in this study have been deposited as follows: " + join_and(parts) + "."


def code_sentence(url: str, archive_doi: str) -> str:
    where = url or "[GITHUB URL]"
    text = f"All original code is available at {where}"
    if archive_doi:
        text += f" and is archived at https://doi.org/{archive_doi}"
    return text + "."


def render(meta: dict, url: str, style: str = "plain") -> str:
    accessions = normalize_accessions(meta.get("accessions"))
    archive = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:)", "", clean(meta.get("archive_doi")), flags=re.I)
    shiny = clean(meta.get("shiny_url"))
    data = data_sentence(accessions)
    code = code_sentence(url, archive)
    explore = f" Processed data can be explored interactively at {shiny}." if shiny else ""
    extra = ("Any additional information required to reanalyze the data reported in this paper "
             "is available from the lead contact upon request.")
    if style == "cell":
        return "\n".join([f"- {data}{explore}", f"- {code}", f"- {extra}"])
    return f"{data}{explore} {code} {extra}"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default=".", help="repository root")
    ap.add_argument("--style", choices=["plain", "cell"], default="plain")
    args = ap.parse_args()
    repo = Path(args.repo).resolve()
    path = repo / "paper.yml"
    if not path.exists():
        print("paper.yml not found", file=sys.stderr)
        return 2
    meta = yaml.safe_load(path.read_text()) or {}
    text = render(meta, repo_url(repo), args.style)
    print(text)
    if "[" in text:
        print("\nFill in the [BRACKETED] items in paper.yml and run again.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
