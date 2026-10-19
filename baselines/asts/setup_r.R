# Explicit dependency installation only; no model is fitted.
file_arg <- grep("^--file=", commandArgs(), value=TRUE)
root <- dirname(normalizePath(sub("^--file=", "", file_arg[[1]])))
local_library <- file.path(root, ".R", "library")
dir.create(local_library, recursive=TRUE, showWarnings=FALSE)
.libPaths(c(local_library, .libPaths()))
packages <- c("ggplot2","tidyr","dplyr","geosample","magrittr","purrr","GA","sf")
missing <- packages[!vapply(packages, requireNamespace, logical(1), quietly=TRUE)]
if (length(missing)) install.packages(missing, lib=local_library, repos="https://cloud.r-project.org")
if (!requireNamespace("INLA", quietly=TRUE)) {
    install.packages("INLA", lib=local_library,
        repos=c(CRAN="https://cloud.r-project.org", INLA="https://inla.r-inla-download.org/R/stable"),
        dependencies=TRUE)
}
