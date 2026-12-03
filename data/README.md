# data/

This directory is intentionally empty in version control.

Analysis objects are too large for git and are archived where they belong:

| File expected here | Source | Accession |
|---|---|---|
| `<seurat_integrated.rds>` | <GEO / Zenodo> | `<GSE###### / 10.5281/zenodo.######>` |

## Download

```bash
# example — replace with the real accession
mkdir -p data
# GEO supplementary files:
#   https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE######
# Zenodo:
#   wget -P data/ https://zenodo.org/records/######/files/<file>
```

Scripts in `code/` and `figures/` assume paths relative to the repository root,
e.g. `readRDS("data/seurat_integrated.rds")`.
