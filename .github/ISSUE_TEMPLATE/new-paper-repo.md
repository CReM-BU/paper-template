---
name: New paper repository checklist
about: Open this in the new repo right after creating it from paper-template
title: "Set up <Author_Year_Topic> for publication"
labels: setup
---

New to this? Read `docs/GETTING_STARTED.md` first.

Work through this before the manuscript is submitted, not after acceptance.

Items marked **(auto)** are filled in by the build from `paper.yml` and the code.
Check the status line at the top of the README instead of ticking them by hand.

### Identity
- [ ] Repo named `Author_Year_Topic` (e.g. `Alysandratos_2021_iAEC2s`)
- [ ] Repo description filled in (one sentence, shows in search results)
- [ ] Topics added: `single-cell`, organ/tissue, disease, key method
- [ ] License file present
- [ ] Homepage field set to the paper DOI

### paper.yml (the only metadata typed by hand)
- [ ] CReM Project ID(s) and contacts (set by the Core when the repo is created)
- [ ] GEO/SRA/PRIDE accession added as soon as the data are deposited
- [ ] `doi` added when the preprint or paper has one
- [ ] `archive_doi` added after the Zenodo release

### README
- **(auto)** Paper title, authors, journal, DOI, PMID
- **(auto)** CReM Project ID(s) listed
- **(auto)** Accession listed, with its release status
- **(auto)** Figure-to-code table, from `# Panel:` lines in your scripts
- **(auto)** Environment section, from `save_session()` files (or `renv.lock` / `environment.yml`)
- [ ] Every computational panel has a `# Panel: 3B | ...` line in the script that makes it
- [ ] Every analysis script ends with `save_session("<name>")`, and the `env/` files are committed

### Hygiene
- [ ] No `.rds`, `.h5ad`, `.RData` or FASTQ committed (`git count-objects -vH` under ~50 MB)
- [ ] Large objects uploaded to Zenodo and linked from `data/README.md`
- [ ] Scripts run from a clean clone with only the documented downloads

### Publication
- [ ] `stage: submission` set in `paper.yml` (the checks then turn any remaining gaps into errors)
- **(auto)** `CITATION.cff` filled in and validating
- [ ] "Data and code availability" paragraph copied from README section 2 into the manuscript
- [ ] Zenodo integration enabled for this repo
- [ ] GitHub release cut at the accepted version → Zenodo DOI minted
- [ ] Repo added to the org profile index
