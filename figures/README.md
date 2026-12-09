# figures/

Scripts that make the manuscript panels.

## Tag each panel (the only rule)

Put one line in the script that makes a panel, saying which panel it is and what
it shows:

```r
# Panel: 3B | Marker dot plot
```

The figure-to-code table in the top-level `README.md` is built from these lines on
every push, so there is nothing else to update by hand.

- One script can make many panels: add one `# Panel:` line per panel, or list
  several on one line: `# Panel: 3G, 3H | scTOP alignment scores`.
- Ranges and supplementary panels work too: `# Panel: 1A-C`, `# Panel: S4E`.
- The tag can be anywhere in the script, in any folder (`figures/`, `code/`, a
  notebook cell). Put it just above the code that draws the panel.
- The same comment works in R, Python, shell and R Markdown (`#`), and in a
  Jupyter notebook code cell.

## Suggested layout (optional)

You do not have to restructure your code. If you are starting fresh, this layout
keeps things easy to find:

```
figures/
  fig3.R        # one script per figure, with a # Panel: line per panel
  figS3.R
  _template.R   # copy this to start a new figure script
```

The older one-script-per-panel layout still works without tags:
`figures/figure3/figure3B_dotplot.R` becomes "Fig 3B", with the description taken
from a `# Produces: ...` comment near the top.

## Record software versions

End each script with `save_session("fig3")` (R, from `scripts/save_session.R`) or
`save_session("fig3")` (Python, from `scripts/save_session.py`). It writes
`env/sessionInfo_fig3.txt`, and the README's Environment section is built from those
files. Commit them with the script.
