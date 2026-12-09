# save_session.R -- record the R and package versions a script used.
#
# The README's "Environment" section is built from the files this writes, so
# nobody has to look up versions by hand at submission time.
#
# Use: at the top of a script (run from the repository root)
#     source("scripts/save_session.R")
# and as the LAST line of the script
#     save_session("fig3")
#
# This writes env/sessionInfo_fig3.txt. Commit that file with the script.
# Re-running the script overwrites it, so it always matches the latest run.

save_session <- function(name, dir = "env") {
  if (missing(name) || !nzchar(name)) stop("give save_session() a name, e.g. save_session(\"fig3\")")
  name <- gsub("[^A-Za-z0-9._-]", "_", name)
  dir.create(dir, showWarnings = FALSE, recursive = TRUE)
  path <- file.path(dir, paste0("sessionInfo_", name, ".txt"))
  writeLines(c(paste("# Written by save_session() on", format(Sys.time(), "%Y-%m-%d %H:%M")),
               utils::capture.output(utils::sessionInfo())), path)
  message("Saved package versions to ", path)
  invisible(path)
}
