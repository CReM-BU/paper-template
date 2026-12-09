#!/usr/bin/env python3
"""Build the generated parts of a CReM paper README, and CITATION.cff.

The README keeps its eight section headings. Only the text between
<!-- AUTO:name:START --> and <!-- AUTO:name:END --> markers is rewritten.

Read from the repository:
  paper.yml          the few fields a person (normally the Core) types
  "# Panel:" tags    in any script, e.g.  # Panel: 3B | Marker dot plot
                     (one script can make many panels; see figures/README.md)
  figures/<name>/    one folder per figure, one script per panel (optional layout)
  code/NN_<stage>/   upstream pipeline stages
  renv.lock, environment.yml, requirements.txt, .python-version
  sessionInfo*.txt   written by scripts/save_session.R or save_session.py

Fetched from public services:
  Crossref   title, authors, journal, year, pages from the DOI
  PubMed     PMID from the DOI
  GEO        sample count and release status from a GSE accession
  PRIDE      release status from a PXD accession

If a lookup fails, the matching section is left as it was, so a network
problem never erases good content.

Usage:
  python scripts/build_readme.py              build README.md and CITATION.cff
  python scripts/build_readme.py --offline    build without any network call
  python scripts/build_readme.py --check      write nothing; exit 1 if required metadata is missing
                                              (only when paper.yml has stage: submission;
                                              in stage: draft, gaps are warnings)
  add --require-doi to treat a missing DOI as an error (default: warning)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import availability  # noqa: E402  (scripts/availability.py)

USER_AGENT = "CReM-paper-template/1.0 (https://github.com/CReM-BU/paper-template)"
DEFAULT_KEY_PACKAGES = [
    "Seurat", "SeuratObject", "Signac", "DESeq2", "edgeR", "limma", "harmony",
    "monocle3", "clusterProfiler", "ComplexHeatmap", "scanpy", "anndata", "scvi-tools",
    "ArchR", "MAST", "fgsea", "msigdbr", "ShinyCell", "scenicplus", "pycisTopic", "scTOP",
]
SKIP_DIRS = {".git", "data", "scripts", "env", "renv", ".github", "node_modules", "__pycache__"}
STAGES = ("draft", "submission")
DEFAULT_KEYWORDS = ["single-cell", "RNA-seq", "reproducible-research"]
DEFAULT_PURPOSE = {
    "preprocessing": "CellRanger / alignment configuration",
    "qc": "Filtering, doublet removal",
    "integration": "Normalization, integration, clustering",
}
SCRIPT_EXT = {".R", ".r", ".Rmd", ".qmd", ".py", ".ipynb", ".sh"}

DOI_RE = re.compile(r"^10\.\d{4,9}/\S+$")
PROJECT_RE = re.compile(r"^\d{2}_\d{2}_\d{2}_\S+$")
ACCESSION_RE = re.compile(
    r"^(GSE\d+|PRJ[NED][A-Z]\d+|SRP\d+|PXD\d+|E-[A-Z]+-\d+|phs\d+(\.v\d+\.p\d+)?"
    r"|EGA[SD]\d+|syn\d+|10\.5281/zenodo\.\d+)$"
)
# Same pattern validate.yml uses to detect unfilled template text.
TEMPLATE_PLACEHOLDER_RE = re.compile(r"<[A-Z][A-Za-z ./#-]+>")

clean = availability.clean


# ---------------------------------------------------------------- helpers

def get_json(url: str, timeout: int = 20):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.load(resp)


def cell(text) -> str:
    """Make text safe for a markdown table cell (and for the placeholder check)."""
    return str(text).replace("|", "\\|").replace("\n", " ").replace("<", "").replace(">", "").strip()


def table(header: list[str], rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(row) + " |" for row in rows]
    return "\n".join(lines)


def natural_key(name: str):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", name)]


def strip_doi(text: str) -> str:
    return re.sub(r"^(https?://(dx\.)?doi\.org/|doi:)", "", clean(text), flags=re.I)


def get_block(readme: str, key: str):
    m = re.search(rf"<!-- AUTO:{re.escape(key)}:START -->(.*?)<!-- AUTO:{re.escape(key)}:END -->", readme, re.S)
    return m.group(1) if m else None


def set_block(readme: str, key: str, content: str) -> str:
    pattern = re.compile(
        rf"(<!-- AUTO:{re.escape(key)}:START -->)(.*?)(<!-- AUTO:{re.escape(key)}:END -->)", re.S)
    return pattern.sub(lambda m: f"{m.group(1)}\n{content.strip()}\n{m.group(3)}", readme, count=1)


def normalize_projects(value) -> list[dict]:
    """Accept '26_01_15_name' or {id:, dataset:, contact:}."""
    if value is None:
        return []
    if not isinstance(value, list):
        value = [value]
    out = []
    for item in value:
        if isinstance(item, dict):
            p = {"id": clean(item.get("id")), "dataset": clean(item.get("dataset")),
                 "contact": clean(item.get("contact"))}
        else:
            p = {"id": clean(item), "dataset": "", "contact": ""}
        if p["id"]:
            out.append(p)
    return out


# ---------------------------------------------------------------- fetchers

def parse_crossref(msg: dict) -> dict:
    authors = []
    for a in msg.get("author", []):
        if a.get("family"):
            person = {"given": a.get("given", ""), "family": a["family"]}
            orcid = re.search(r"\d{4}-\d{4}-\d{4}-\d{3}[\dX]", a.get("ORCID", "") or "")
            if orcid:
                person["orcid"] = "https://orcid.org/" + orcid.group(0)
            authors.append(person)
        elif a.get("name"):
            authors.append({"name": a["name"]})
    date = msg.get("published") or msg.get("issued") or {}
    parts = (date.get("date-parts") or [[None]])[0]
    return {
        "title": " ".join(re.sub(r"<[^>]+>", "", (msg.get("title") or [""])[0]).split()),
        "authors": authors,
        "journal": (msg.get("container-title") or [""])[0]
        or (msg.get("institution") or [{}])[0].get("name", ""),
        "volume": str(msg.get("volume", "") or ""),
        "issue": str(msg.get("issue", "") or ""),
        "pages": str(msg.get("page", "") or msg.get("article-number", "") or ""),
        "year": parts[0] if parts else None,
        "doi": msg.get("DOI", ""),
        "preprint": msg.get("type", "") == "posted-content",
        "pmid": "",
    }


def fetch_citation(doi: str) -> dict:
    msg = get_json("https://api.crossref.org/works/" + urllib.parse.quote(doi))["message"]
    cite = parse_crossref(msg)
    try:
        q = urllib.parse.quote(f"{doi}[doi]")
        ids = get_json("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
                       f"?db=pubmed&retmode=json&term={q}")["esearchresult"]["idlist"]
        cite["pmid"] = ids[0] if len(ids) == 1 else ""
    except Exception:
        pass
    return cite


def accession_static(acc: str) -> dict:
    """Repository name and link, known without any network call."""
    table_ = [
        (r"^GSE", "NCBI GEO", "https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc={}"),
        (r"^(PRJ|SRP)", "NCBI SRA", "https://www.ncbi.nlm.nih.gov/bioproject/?term={}"),
        (r"^PXD", "PRIDE", "https://www.ebi.ac.uk/pride/archive/projects/{}"),
        (r"^E-", "ArrayExpress", "https://www.ebi.ac.uk/biostudies/arrayexpress/studies/{}"),
        (r"^phs", "dbGaP", "https://www.ncbi.nlm.nih.gov/projects/gap/cgi-bin/study.cgi?study_id={}"),
        (r"^EGA", "EGA", "https://ega-archive.org/studies/{}"),
        (r"^syn", "Synapse", "https://www.synapse.org/#!Synapse:{}"),
        (r"^10\.5281/zenodo", "Zenodo", "https://doi.org/{}"),
    ]
    for pattern, name, url in table_:
        if re.match(pattern, acc):
            return {"repository": name, "url": url.format(acc)}
    return {"repository": "", "url": ""}


def fetch_accession(acc: str) -> dict:
    """Title, sample count, status. Raises on network failure."""
    info = {"title": "", "samples": "", "status": ""}
    try:
        if acc.startswith("GSE"):
            q = urllib.parse.quote(f"{acc}[ACCN] AND gse[ETYP]")
            ids = get_json("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
                           f"?db=gds&retmode=json&term={q}")["esearchresult"]["idlist"]
            if not ids:
                info["status"] = "not public yet"
                return info
            doc = get_json("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
                           f"?db=gds&retmode=json&id={ids[0]}")["result"][ids[0]]
            info.update(title=doc.get("title", ""), samples=str(doc.get("n_samples", "")),
                        status="public since " + doc.get("pdat", ""))
        elif acc.startswith("PXD"):
            doc = get_json(f"https://www.ebi.ac.uk/pride/ws/archive/v2/projects/{acc}")
            info.update(title=doc.get("title", ""), status="public")
    except urllib.error.HTTPError as err:
        if err.code != 404:
            raise
        info["status"] = "not public yet"
    return info


# ---------------------------------------------------------------- read from the code

def script_purpose(path: Path) -> str:
    """Look for a 'Produces:' / 'Purpose:' / 'Description:' comment near the top of a script."""
    try:
        head = path.read_text(errors="ignore").splitlines()[:25]
    except Exception:
        return ""
    for line in head:
        m = re.match(r"^\s*(?:#'?|//|--|%|\"|')?\s*(?:Produces|Purpose|Description)\s*:\s*(.+?)\s*\"?$",
                     line, re.I)
        if m:
            return m.group(1)
    return ""


PANEL_TAG_RE = re.compile(
    r"""^\s*"?\s*(?:#'?|//|--|%)\s*Panels?\s*:\s*(.+?)\s*(?:\\n)?"?,?\s*$""", re.I)
PANEL_ID_RE = re.compile(r"(?i)^(?:fig(?:ure)?\.?\s*)?(S?\d+)([A-Za-z]{0,2}(?:\s*-\s*[A-Za-z]{1,2})?)?$")


def panel_sort_key(label: str):
    """'Fig 3B' < 'Fig 3J' < 'Fig 10A' < 'Fig S1A'."""
    m = re.match(r"Fig (S?)(\d+)(.*)$", label)
    if not m:
        return (2, 0, label)
    return (1 if m.group(1) else 0, int(m.group(2)), m.group(3))


def iter_scripts(repo: Path):
    for f in sorted(repo.rglob("*")):
        rel = f.relative_to(repo).parts
        if (f.is_file() and f.suffix in SCRIPT_EXT and not (set(rel[:-1]) & SKIP_DIRS)
                and not f.name.startswith("_template")):
            yield f


def read_panel_tags(repo: Path):
    """Rows from '# Panel: 3B, 3C | what it shows' comments anywhere in a script.
    Returns (rows, tagged_files, bad_tags)."""
    rows, tagged, bad = [], set(), []
    for f in iter_scripts(repo):
        try:
            lines = f.read_text(errors="ignore").splitlines()
        except Exception:
            continue
        rel = f.relative_to(repo).as_posix()
        for n, line in enumerate(lines, 1):
            m = PANEL_TAG_RE.match(line)
            if not m:
                continue
            spec, _, desc = m.group(1).partition("|")
            labels = []
            for part in re.split(r"[,;]", spec):
                part = part.strip()
                if not part:
                    continue
                pm = PANEL_ID_RE.match(part)
                if pm:
                    letters = re.sub(r"\s+", "", (pm.group(2) or "")).upper()
                    labels.append(f"Fig {pm.group(1).upper()}{letters}")
                else:
                    bad.append(f"`{rel}` line {n}: `{part}`")
            for label in labels:
                rows.append([label, f"`{rel}`", cell(desc.strip())])
            if labels:
                tagged.add(f)
    return rows, tagged, bad


def read_figures(repo: Path):
    """Figure-to-code rows from '# Panel:' tags in any script, plus one row per script
    under figures/figureN/ that has no tag. Returns (markdown, n_rows, empty_dirs, bad_tags)."""
    tag_rows, tagged, bad = read_panel_tags(repo)
    file_rows, empty = read_figure_files(repo, tagged)
    rows = sorted(tag_rows + file_rows, key=lambda r: (panel_sort_key(r[0]), r[1]))
    n = sum(r[1] != "*no script yet*" for r in rows)
    return (table(["Figure", "Script", "Produces"], rows) if rows else ""), n, empty, bad


def read_figure_files(repo: Path, skip: set):
    """One row per script, following figures/figureN/figureNA_what.R. Returns (rows, empty_dirs)."""
    root = repo / "figures"
    if not root.is_dir():
        return [], []
    dirs = [d for d in root.iterdir() if d.is_dir() and not d.name.startswith(".")]
    dirs.sort(key=lambda d: (bool(re.match(r"(?i)fig(ure)?_?s", d.name)), natural_key(d.name)))
    rows, empty = [], []
    for d in dirs:
        dir_label = re.sub(r"(?i)^fig(ure)?_?", "Fig ", d.name)
        all_scripts = [f for f in d.rglob("*") if f.is_file() and f.suffix in SCRIPT_EXT]
        scripts = sorted((f for f in all_scripts if f not in skip), key=lambda f: natural_key(f.name))
        if not all_scripts:
            empty.append(d.name)
            rows.append([dir_label, "*no script yet*", ""])
            continue
        for f in scripts:
            m = re.match(r"(?i)^fig(?:ure)?_?(S?\d+)([A-Za-z](?:-[A-Za-z])?)?(?:[_.-]+(.*))?$", f.stem)
            if m:
                label = f"Fig {m.group(1).upper()}{(m.group(2) or '').upper()}"
                fallback = (m.group(3) or "").replace("_", " ")
            else:
                label, fallback = dir_label, f.stem.replace("_", " ")
            rows.append([label, f"`{f.relative_to(repo).as_posix()}`", cell(script_purpose(f) or fallback)])
    return rows, empty


def read_pipeline(repo: Path) -> str:
    root = repo / "code"
    if not root.is_dir():
        return ""
    rows = []
    for d in sorted((d for d in root.iterdir() if d.is_dir() and not d.name.startswith(".")),
                    key=lambda d: natural_key(d.name)):
        m = re.match(r"^(\d+)_(.*)$", d.name)
        step, stage = (m.group(1), m.group(2)) if m else ("", d.name)
        purpose = ""
        note = d / "README.md"
        if note.exists():
            for line in note.read_text(errors="ignore").splitlines():
                if line.strip() and not line.lstrip().startswith("#"):
                    purpose = line.strip()
                    break
        purpose = purpose or DEFAULT_PURPOSE.get(stage.lower(), stage.replace("_", " "))
        rows.append([step, f"`code/{d.name}/`", cell(purpose)])
    return table(["Step", "Script", "Purpose"], rows) if rows else ""


def read_environment(repo: Path, key_packages: list[str]):
    """Returns (markdown, found_any)."""
    wanted = {p.lower() for p in (key_packages or DEFAULT_KEY_PACKAGES)}
    r_version, py_version, key, files = "", "", [], []
    lock = repo / "renv.lock"
    if lock.exists():
        files.append("renv.lock")
        try:
            data = json.loads(lock.read_text())
            r_version = data.get("R", {}).get("Version", "")
            key += sorted((n, p.get("Version", "")) for n, p in data.get("Packages", {}).items()
                          if n.lower() in wanted)
        except Exception:
            pass
    pin = re.compile(r"^\s*-?\s*([A-Za-z0-9_.\-]+)\s*={1,2}\s*([0-9][^\s;#=]*)")
    for name in ("environment.yml", "environment.yaml", "requirements.txt"):
        f = repo / name
        if f.exists():
            files.append(name)
            for raw in f.read_text(errors="ignore").splitlines():
                m = pin.match(raw)
                if not m:
                    continue
                if m.group(1).lower() == "python":
                    py_version = py_version or m.group(2)
                elif m.group(1).lower() in wanted:
                    key.append((m.group(1), m.group(2)))
    pyv = repo / ".python-version"
    if pyv.exists() and not py_version:
        py_version = pyv.read_text().strip()
    # sessionInfo files written by scripts/save_session.R / save_session.py (or pasted by hand)
    r_versions, py_versions, seen = set(), set(), {n.lower() for n, _ in key}
    for f in sorted(repo.rglob("sessionInfo*.txt")):
        if set(f.relative_to(repo).parts[:-1]) & {".git", "data"}:
            continue
        files.append(f.relative_to(repo).as_posix())
        rv, pv, pkgs = parse_session_file(f)
        if rv:
            r_versions.add(rv)
        if pv:
            py_versions.add(pv)
        for n, v in pkgs:
            if n.lower() in wanted and n.lower() not in seen:
                key.append((n, v))
                seen.add(n.lower())
    if r_versions and not r_version:
        r_version = ", ".join(sorted(r_versions))
    if py_versions and not py_version:
        py_version = ", ".join(sorted(py_versions))
    if not files:
        return ("*No environment recorded yet.* Add `save_session(\"<script name>\")` at the end of each "
                "analysis script (see `scripts/save_session.R`), or commit `renv.lock` / `environment.yml`."), False
    key.sort(key=lambda kv: kv[0].lower())
    langs = [f"R `{r_version}`" if r_version else "", f"Python `{py_version}`" if py_version else ""]
    lines = []
    if any(langs):
        lines.append("- " + " / ".join(x for x in langs if x))
    if key:
        lines.append("- Key packages: " + ", ".join(f"{n} `{v}`" for n, v in key))
    lines.append("- Recorded environment: " + ", ".join(f"[`{f}`]({f})" for f in files))
    return "\n".join(lines), True


def parse_session_file(path: Path):
    """R sessionInfo() output or save_session.py output -> (R version, Python version, [(pkg, version)])."""
    text = path.read_text(errors="ignore")
    m = re.search(r"R version (\d+\.\d+\.\d+)", text)
    r_version = m.group(1) if m else ""
    m = re.search(r"^Python (\d+\.\d+\.\d+)", text, re.M)
    py_version = m.group(1) if m else ""
    pkgs = re.findall(r"(?<![\w.])([A-Za-z][A-Za-z0-9.]*)_(\d+(?:[.-]\d+)+)", text)       # R: Seurat_5.5.1
    pkgs += re.findall(r"^([A-Za-z0-9][A-Za-z0-9._-]*)==(\S+)", text, re.M)                # Python: scanpy==1.10.1
    return r_version, py_version, pkgs


# ---------------------------------------------------------------- renderers

def short_author(a: dict) -> str:
    if "name" in a:
        return a["name"]
    initials = "".join(w[0] for w in re.split(r"[\s.\-]+", a["given"]) if w)
    return f"{a['family']} {initials}".strip()


def render_citation(c: dict) -> str:
    names = [short_author(a) for a in c["authors"]]
    if len(names) > 12:
        names = names[:10] + ["...", names[-1]]
    ref = f"*{c['journal']}*" if c["journal"] else ""
    if c["year"]:
        ref += f" {c['year']}"
    if c["volume"]:
        ref += f";{c['volume']}"
        if c["issue"]:
            ref += f"({c['issue']})"
    if c["pages"]:
        ref += f":{c['pages']}"
    last = f"> DOI: [{c['doi']}](https://doi.org/{c['doi']})"
    if c["pmid"]:
        last += f" · PMID: [{c['pmid']}](https://pubmed.ncbi.nlm.nih.gov/{c['pmid']}/)"
    lines = [f"> **{cell(c['title'])}**", "> " + cell(", ".join(names)), "> " + ref.strip(), last]
    if c["preprint"]:
        lines += [">", "> This is a preprint. Update `doi` in `paper.yml` when the paper is published."]
    return "\n".join(lines)


def split_name(full: str) -> dict:
    parts = full.split()
    if len(parts) < 2:
        return {"name": full}
    return {"given": " ".join(parts[:-1]), "family": parts[-1]}


def render_cff(meta: dict, cite, repo_url: str, short_name: str, mit: bool) -> str:
    """Same field names as the template CITATION.cff, which the org index reads."""
    def q(s):
        return json.dumps(str(s), ensure_ascii=False)

    def people(authors, indent, affiliation=False):
        out = []
        for a in authors:
            if "name" in a:
                out.append(f"{indent}- name: {q(a['name'])}")
                continue
            out.append(f"{indent}- family-names: {q(a['family'])}")
            if a.get("given"):
                out.append(f"{indent}  given-names: {q(a['given'])}")
            if a.get("orcid"):
                out.append(f"{indent}  orcid: {q(a['orcid'])}")
            if affiliation:
                out.append(f"{indent}  affiliation: \"Center for Regenerative Medicine, Boston University\"")
        return out

    if cite:
        title = f"Analysis code for: {cite['title']}"
        abstract = f"Analysis code accompanying {cite['title']}"
        message = "If you use this code, please cite the paper in preferred-citation."
        authors = people(cite["authors"], "  ")
    else:
        title = f"Analysis code for {short_name}"
        abstract = f"Analysis code for the CReM project {short_name}. Manuscript in preparation."
        message = "If you use this code, please cite this repository. The paper will be added on publication."
        contacts = meta.get("contacts") or {}
        names = [clean((contacts.get(r) or {}).get("name")) for r in ("analysis", "corresponding")]
        names = list(dict.fromkeys(n for n in names if n))
        authors = (people([split_name(n) for n in names], "  ", affiliation=True) if names
                   else ["  - name: \"CReM Bioinformatics Core, Boston University\""])
    keywords = availability_list(meta.get("keywords")) or DEFAULT_KEYWORDS
    lines = [
        "# Generated by scripts/build_readme.py from paper.yml. Do not edit by hand.",
        "# GitHub renders this as the \"Cite this repository\" button; the org index reads it too.",
        "cff-version: 1.2.0",
        f"message: {q(message)}",
        f"title: {q(title)}",
        f"abstract: {q(abstract)}",
        "type: software",
    ]
    if mit:
        lines.append("license: MIT")
    if repo_url:
        lines.append(f"repository-code: {q(repo_url)}")
    lines += ['url: "https://crem.bu.edu/"', "keywords:", *[f"  - {q(k)}" for k in keywords],
              "authors:", *authors]
    if cite:
        lines += ["", "preferred-citation:",
                  f"  type: {'article' if cite['journal'] and not cite['preprint'] else 'unpublished'}",
                  f"  title: {q(cite['title'])}"]
        if cite["journal"] and not cite["preprint"]:
            lines.append(f"  journal: {q(cite['journal'])}")
        if cite["year"]:
            lines.append(f"  year: {int(cite['year'])}")
        if cite["volume"]:
            lines.append(f"  volume: {q(cite['volume'])}")
        if cite["issue"]:
            lines.append(f"  issue: {q(cite['issue'])}")
        if cite["pages"]:
            first, _, last = cite["pages"].partition("-")
            lines.append(f"  start: {q(first.strip())}")
            if last.strip():
                lines.append(f"  end: {q(last.strip())}")
        lines += [f"  doi: {q(cite['doi'])}", "  authors:", *people(cite["authors"], "    ")]
    return "\n".join(lines) + "\n"


def availability_list(value) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list):
        value = [value]
    return [c for c in (clean(v) for v in value) if c]


# ---------------------------------------------------------------- main

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default=".", help="repository root")
    ap.add_argument("--offline", action="store_true", help="no network calls")
    ap.add_argument("--check", action="store_true", help="write nothing; exit 1 if required metadata is missing")
    ap.add_argument("--require-doi", action="store_true", help="treat a missing DOI as an error")
    args = ap.parse_args()
    repo = Path(args.repo).resolve()
    offline = args.offline or args.check

    meta_path = repo / "paper.yml"
    if not meta_path.exists():
        print("::error::paper.yml not found" if args.check else "paper.yml not found", file=sys.stderr)
        return 1 if args.check else 2
    meta = yaml.safe_load(meta_path.read_text()) or {}
    readme_path = repo / "README.md"
    readme = readme_path.read_text() if readme_path.exists() else ""
    url = availability.repo_url(repo)
    repo_name = url.rstrip("/").split("/")[-1] if url else repo.name
    short_name = clean(meta.get("short_name")) or repo_name

    stage = (clean(meta.get("stage")) or "draft").lower()
    if stage not in STAGES:
        print(f"::warning::paper.yml stage `{stage}` not recognized; using `draft` (use draft or submission)")
        stage = "draft"
    missing: list[str] = []     # a person needs to act; fails --check at stage: submission
    warnings: list[str] = []    # shown, does not fail
    sections: dict[str, str] = {}

    def keep_or(key: str, fallback: str):
        """After a failed lookup: keep the current block unless it is still template text."""
        current = get_block(readme, key)
        if current is None or TEMPLATE_PLACEHOLDER_RE.search(current) or not current.strip():
            sections[key] = fallback

    sections["title"] = f"# {short_name}"

    # ---- 0. citation
    cite = None
    doi = strip_doi(meta.get("doi"))
    in_prep = ("> Status: manuscript in preparation. The citation appears here "
               "once `doi` is set in `paper.yml`.")
    if not doi:
        (missing if args.require_doi else warnings).append(
            "`doi`: add it to `paper.yml` once the preprint or paper has one")
        sections["citation"] = in_prep
    elif not DOI_RE.match(doi):
        missing.append(f"`doi` does not look like a DOI: `{doi}`")
        sections["citation"] = in_prep
    elif offline:
        keep_or("citation", f"> DOI: [{doi}](https://doi.org/{doi})")
    else:
        try:
            cite = fetch_citation(doi)
            sections["citation"] = render_citation(cite)
            if cite["preprint"]:
                warnings.append("`doi` is a preprint; update it when the paper is published")
        except urllib.error.HTTPError as err:
            if err.code == 404:
                missing.append(f"`doi` `{doi}` was not found in Crossref")
            else:
                warnings.append("Crossref lookup failed; citation left unchanged")
            keep_or("citation", f"> DOI: [{doi}](https://doi.org/{doi})")
        except Exception:
            warnings.append("Crossref lookup failed; citation left unchanged")
            keep_or("citation", f"> DOI: [{doi}](https://doi.org/{doi})")

    # ---- 1. CReM project IDs
    contacts = meta.get("contacts") or {}
    analysis = contacts.get("analysis") or {}
    corresponding = contacts.get("corresponding") or {}
    projects = normalize_projects(meta.get("crem_project_ids"))
    if not projects:
        missing.append("`crem_project_ids`")
        sections["projects"] = "*No CReM project ID recorded yet.*"
    else:
        bad = [p["id"] for p in projects if not PROJECT_RE.match(p["id"])]
        if bad:
            missing.append("`crem_project_ids` not in `YY_MM_DD_name` format: " + ", ".join(bad))
        sections["projects"] = table(
            ["CReM Project ID", "Dataset", "Contact"],
            [[f"`{cell(p['id'])}`", cell(p["dataset"]), cell(p["contact"] or clean(analysis.get("name")))]
             for p in projects])

    # ---- 2. data availability
    acc_items = availability.normalize_accessions(meta.get("accessions"))
    if not acc_items:
        missing.append("`accessions` (GEO, SRA, PRIDE, Zenodo, ...)")
        sections["data"] = "*No accession recorded yet.*"
    else:
        bad = [a for a, _ in acc_items if not ACCESSION_RE.match(a)]
        if bad:
            missing.append("`accessions` not recognized: " + ", ".join(bad))
        rows, failed, live = [], False, False
        for acc, desc in acc_items:
            static = accession_static(acc)
            info = {"title": "", "samples": "", "status": ""}
            if not offline and acc not in bad:
                try:
                    info = fetch_accession(acc)
                    live = live or bool(info["status"])
                    if info["status"] == "not public yet":
                        warnings.append(f"{acc} is not public yet")
                except Exception:
                    failed = True
            link = f"[{acc}]({static['url']})" if static["url"] else cell(acc)
            rows.append([cell(desc or info["title"]), static["repository"], link,
                         info["samples"], info["status"]])
        if live and not failed:
            sections["data"] = table(["Data", "Repository", "Accession", "Samples", "Status"], rows)
        else:
            if failed:
                warnings.append("an accession lookup failed; data table left unchanged")
            keep_or("data", table(["Data", "Repository", "Accession"], [r[:3] for r in rows]))

    sections["availability"] = "> " + availability.render(meta, url)

    # ---- 3. interactive exploration
    shiny = clean(meta.get("shiny_url"))
    sections["shiny"] = f"- {shiny}" if shiny else "*No interactive app for this paper.*"

    # ---- 4. figure-to-code map (read from the folders)
    figs, n_scripts, empty_dirs, bad_tags = read_figures(repo)
    if bad_tags:
        warnings.append("`# Panel:` tags not understood (use e.g. `# Panel: 3B` or `# Panel: S4E`): "
                        + "; ".join(bad_tags))
    if n_scripts:
        sections["figures"] = figs
        if empty_dirs:
            warnings.append("figure folders with no script: " + ", ".join(empty_dirs))
    else:
        missing.append("no figure scripts found: add a `# Panel: 3B | what it shows` line to the script "
                       "that makes each panel")
        sections["figures"] = ("*No figure scripts yet.* Add a line like `# Panel: 3B | Marker dot plot` "
                               "to the script that makes each panel, and this table fills itself in.")
    pipeline = read_pipeline(repo)
    if pipeline:
        sections["pipeline"] = pipeline

    # ---- 5. environment (read from lock files)
    env, has_env = read_environment(repo, availability_list(meta.get("key_packages")))
    sections["environment"] = env
    if not has_env:
        missing.append("no software versions recorded (`save_session()` output, `renv.lock` or `environment.yml`)")

    # ---- 6. how to reproduce
    runtime = clean(meta.get("expected_runtime"))
    clone = url or "https://github.com/CReM-BU/" + repo_name
    sections["reproduce"] = "\n".join([
        "```bash", f"git clone {clone}.git", f"cd {repo_name}",
        "# 1. download processed objects from the accessions in section 2 into data/",
        "# 2. restore the environment (section 5)",
        "# 3. run scripts in code/ in numeric order, then any figure script", "```", "",
        f"Expected runtime: `{runtime}`." if runtime else "Expected runtime: not recorded yet.",
    ])

    # ---- 7. contact
    lines = []
    for person, label, key in ((analysis, "Analysis", "analysis"),
                               (corresponding, "Corresponding author", "corresponding")):
        name, email = clean(person.get("name")), clean(person.get("email"))
        if not name:
            missing.append(f"`contacts.{key}.name`")
            continue
        lines.append(f"- {label}: {name}" + (f" ({email})" if email else ""))
    sections["contact"] = "\n".join(lines) if lines else "*No contact recorded yet.*"

    # ---- 8. how to cite
    archive = strip_doi(meta.get("archive_doi"))
    sections["archive"] = (f"> [{archive}](https://doi.org/{archive})" if archive else
                           "> *No archived release yet. Cut a GitHub release at acceptance (Zenodo mints "
                           "the DOI), then add it as `archive_doi` in `paper.yml`.*")

    # ---- status line
    if missing and stage == "draft":
        sections["status"] = ("> **Draft.** To add before submission: " + "; ".join(missing) + ".")
    elif missing:
        sections["status"] = "> **Metadata incomplete.** Still needed: " + "; ".join(missing) + "."
    elif warnings:
        sections["status"] = "> **Metadata complete so far.** Pending: " + "; ".join(warnings) + "."
    else:
        sections["status"] = "> **Metadata complete.**"

    # ---- report
    report = ["## Paper metadata", "", f"Stage: **{stage}**", ""]
    report += (["Missing:"] + [f"- {m}" for m in missing]) if missing else ["All required metadata present."]
    if warnings:
        report += ["", "Pending:"] + [f"- {w}" for w in warnings]

    if args.check:
        level = "error" if stage == "submission" else "warning"
        for m in missing:
            print(f"::{level}::paper metadata missing: {m}")
        for w in warnings:
            print(f"::warning::paper metadata pending: {w}")
        if missing and stage == "draft":
            report += ["", "Stage is `draft`, so these do not fail the check. "
                       "Set `stage: submission` in paper.yml when the paper is submitted."]
        print("\n".join(report))
        return 1 if (missing and stage == "submission") else 0

    # ---- write
    no_marker = []
    for key, content in sections.items():
        if get_block(readme, key) is None:
            no_marker.append(key)
        else:
            readme = set_block(readme, key, content)
    if readme_path.exists():
        readme_path.write_text(readme)
    # Write CITATION.cff when we have citation data, or when there is no DOI to
    # look up. A DOI whose lookup failed normally leaves the file alone, so a
    # Crossref outage cannot erase a good citation -- but on a repo that has
    # never built successfully the file is still template text, and leaving it
    # there fails the cffconvert step. In that one case write the citation-free
    # version, matching keep_or() for the README blocks.
    cff_path = repo / "CITATION.cff"
    existing_cff = cff_path.read_text() if cff_path.exists() else ""
    cff_is_template = (not existing_cff.strip()) or TEMPLATE_PLACEHOLDER_RE.search(existing_cff)
    if cite or not doi or cff_is_template:
        license_file = repo / "LICENSE"
        mit = license_file.exists() and "MIT License" in license_file.read_text(errors="ignore")[:200]
        cff_path.write_text(render_cff(meta, cite, url, short_name, mit))
    if no_marker:
        report += ["", "README has no AUTO markers for: " + ", ".join(no_marker)]
    text = "\n".join(report)
    print(text)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a") as fh:
            fh.write(text + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
