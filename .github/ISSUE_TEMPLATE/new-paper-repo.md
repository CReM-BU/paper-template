---
name: New paper repository checklist
about: Open this in the new repo right after creating it from paper-template
title: "Set up <Author_Year_Topic> for publication"
labels: setup
---

Work through this before the manuscript is submitted, not after acceptance.

### Identity
- [ ] Repo named `Author_Year_Topic` (e.g. `Alysandratos_2021_iAEC2s`)
- [ ] Repo description filled in (one sentence, shows in search results)
- [ ] Topics added: `single-cell`, organ/tissue, disease, key method
- [ ] License file present
- [ ] Homepage field set to the paper DOI

### README
- [ ] Paper title, authors, journal, DOI, PMID
- [ ] CReM Project ID(s) listed
- [ ] GEO/SRA accession listed and the link resolves
- [ ] Figure-to-code table complete — every manuscript panel has a row
- [ ] Environment section names R/Python version and key package versions
- [ ] `renv.lock` (or `environment.yml`) committed

### Hygiene
- [ ] No `.rds`, `.h5ad`, `.RData` or FASTQ committed (`git count-objects -vH` under ~50 MB)
- [ ] Large objects uploaded to Zenodo and linked from `data/README.md`
- [ ] Scripts run from a clean clone with only the documented downloads

### Publication
- [ ] `CITATION.cff` filled in and validating
- [ ] Zenodo integration enabled for this repo
- [ ] GitHub release cut at the accepted version → Zenodo DOI minted
- [ ] Zenodo DOI added to the README and to the paper's data availability statement
- [ ] Repo added to the org profile index
