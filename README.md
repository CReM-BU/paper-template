<!--
  CReM-BU paper repository. Most of this README is generated.
  Edit paper.yml, not the text between AUTO markers: that text is rewritten on every push.
  Text outside the markers is yours to edit.
  Keep the eight section headings as they are: the org index is built from them.
  New to this template? Read docs/GETTING_STARTED.md.
-->

<!-- AUTO:title:START -->
# <Paper short name, e.g. FirstAuthor_Year_CellType>
<!-- AUTO:title:END -->

<!-- AUTO:status:START -->
<!-- AUTO:status:END -->

Analysis code for:

<!-- AUTO:citation:START -->
> **<Full paper title>**
> <First Author LastName FM>, <...>, <Senior Author LastName FM>
> *<Journal>* <Year>;<Volume>(<Issue>):<Article/pages>
> DOI: [<10.xxxx/xxxxx>](https://doi.org/<10.xxxx/xxxxx>) · PMID: [<########>](https://pubmed.ncbi.nlm.nih.gov/<########>/)
<!-- AUTO:citation:END -->

---

## 1. CReM Project ID(s)

<!-- AUTO:projects:START -->
| CReM Project ID | Dataset | Contact |
|---|---|---|
| `<YY_MM_DD_name>` | <what it is> | <who submitted it> |
<!-- AUTO:projects:END -->

These are the keys used in the CReM Bioinformatics Core project index, so anyone
starting from the internal tracker can find this code and vice versa.

## 2. Data availability

<!-- AUTO:data:START -->
| Data | Repository | Accession |
|---|---|---|
| Raw + processed scRNA-seq | NCBI GEO | [<GSE######>](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=<GSE######>) |
| <Proteomics> | <PRIDE> | <PXD######> |
| <Large processed objects> | <Zenodo> | <DOI> |
<!-- AUTO:data:END -->

**No data files are stored in this repository.** Scripts expect the processed
objects to be downloaded from the accessions above into `data/` — see
[`data/README.md`](data/README.md).

**Statement for the manuscript** (copy into "Data and code availability"):

<!-- AUTO:availability:START -->
<!-- AUTO:availability:END -->

## 3. Interactive exploration

<!-- AUTO:shiny:START -->
- <App name>: <https://...shinyapps.io/...>
<!-- AUTO:shiny:END -->

## 4. Figure-to-code map

The table below is the fastest way into this repository: find the figure, get the script.

<!-- AUTO:figures:START -->
| Figure | Script | Produces |
|---|---|---|
| Fig 1A–C | `figures/figure1/figure1A-C_umap.R` | <description> |
| Fig 2A | `figures/figure2/figure2A_dotplot.R` | <description> |
| Fig S1 | `figures/figureS1/figureS1_qc.R` | <description> |
<!-- AUTO:figures:END -->

Upstream processing that feeds every figure lives in `code/`:

<!-- AUTO:pipeline:START -->
| Step | Script | Purpose |
|---|---|---|
| 00 | `code/00_preprocessing/` | CellRanger / alignment configuration |
| 01 | `code/01_qc/` | Filtering, doublet removal |
| 02 | `code/02_integration/` | Normalization, integration, clustering |
<!-- AUTO:pipeline:END -->

## 5. Environment

<!-- AUTO:environment:START -->
- R `<4.x.x>` / Python `<3.x.x>`
- Key packages: Seurat `<v>`, <...>
- Full environment: [`renv.lock`](renv.lock)
<!-- AUTO:environment:END -->

```r
# restore the exact package versions used for the paper
install.packages("renv")
renv::restore()
```

## 6. How to reproduce

<!-- AUTO:reproduce:START -->
```bash
git clone https://github.com/CReM-BU/<repo>.git
cd <repo>
# 1. download processed objects from the accessions in section 2 into data/
# 2. restore the environment (section 5)
# 3. run scripts in code/ in numeric order, then any figure script
```

Expected runtime: `<e.g. ~2 h on 16 cores, 128 GB RAM>`.
<!-- AUTO:reproduce:END -->

## 7. Contact

<!-- AUTO:contact:START -->
- Analysis: <analyst name> (<email>)
- Corresponding author: <PI name> (<email>)
<!-- AUTO:contact:END -->
- Bioinformatics Core: https://crem-bu.shinyapps.io/CReM-BioinformaticsCore/

## 8. How to cite

If you use this code, please cite the paper above. To cite the code itself, use
the `Cite this repository` button in the sidebar (generated from
[`CITATION.cff`](CITATION.cff)), or the archived release DOI:

<!-- AUTO:archive:START -->
> <Zenodo DOI once the release is archived>
<!-- AUTO:archive:END -->

---

Produced by the [CReM Bioinformatics Core](https://crem.bu.edu/), Center for
Regenerative Medicine, Boston University.
