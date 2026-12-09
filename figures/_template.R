# =============================================================================
# figures/<figN>.R -- Figure N: <one-line description>
#
# Copy this file to start a new figure script. Run from the repository root:
#   Rscript figures/<figN>.R
#
# Input : data/<object>.rds   (see data/README.md for where to download it)
# Output: figures/output/<figN>*.pdf
# =============================================================================

source("scripts/save_session.R")
library(ggplot2)
# library(Seurat)

out_dir <- "figures/output"
dir.create(out_dir, showWarnings = FALSE, recursive = TRUE)

# obj <- readRDS("data/<object>.rds")


# Panel: NA | <what this panel shows>
# pdf(file.path(out_dir, "figNA_<name>.pdf"), width = 6, height = 5)
# print( <plot> )
# dev.off()


# Panel: NB | <what this panel shows>
# ...


save_session("<figN>")   # writes env/sessionInfo_<figN>.txt -- keep as the last line
