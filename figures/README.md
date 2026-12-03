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

Update the figure-to-code table in the top-level `README.md` whenever you add one.
