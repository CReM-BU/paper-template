# figures/

One directory per manuscript figure. A reader who wants to know how Figure 3B
was made should be able to find it without reading any other file.

```
figures/
  figure1/
    figure1A_umap.R
    figure1B_dotplot.R
  figure2/
  figureS1/
```

Conventions:

- Name the script after the panel it produces: `figure3B_<what it shows>.R`.
- Each script should run standalone from the repository root, loading what it
  needs from `data/` and writing its output next to itself.
- Keep the supplementary figures in `figureS*/` so the numbering stays readable.

The figure-to-code table in the top-level `README.md` is built from this folder on
every push, so there is nothing to update by hand. Two things make the table useful:

- The panel label comes from the file name: `figure3B_dotplot.R` becomes "Fig 3B",
  `figure1A-C_umap.R` becomes "Fig 1A-C".
- The "Produces" column comes from a comment near the top of the script, for example
  `# Produces: UMAP of all cells colored by cluster`. Without it, the file name is used.
