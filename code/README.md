# code/

Upstream processing shared by every figure, in the order it runs.

```
code/
  00_preprocessing/   # CellRanger / alignment configuration, sample sheets
  01_qc/              # filtering, doublet removal, ambient RNA
  02_integration/     # normalization, integration, clustering, annotation
```

Number new stages so the execution order is obvious from the directory listing.
Anything that produces a specific manuscript panel belongs in `figures/`, not here.

If a script in `code/` also makes a manuscript panel, add a `# Panel: 3B | ...` line
above that plot (see `figures/README.md`) and it will appear in the figure table.
End each script with `save_session("<name>")` so its package versions are recorded.
