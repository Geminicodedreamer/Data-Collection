# Execute the complete native ASTS experiment without top-level ordering bugs.
args <- commandArgs(trailingOnly=TRUE)
file_arg <- grep("^--file=", commandArgs(), value=TRUE)
root <- dirname(dirname(normalizePath(sub("^--file=", "", file_arg[[1]]))))
for (package in c("ggplot2", "tidyr", "dplyr", "INLA", "geosample", "magrittr", "purrr", "GA", "sf")) {
    if (!requireNamespace(package, quietly=TRUE)) stop(paste("Install R package", package))
    suppressPackageStartupMessages(library(package, character.only=TRUE))
}
# Import function definitions only; the original invokes asts_start before it exists.
expressions <- parse(file.path(root, "upstream", "asts.R"))
for (expr in expressions) {
    if (is.call(expr) && identical(expr[[1]], as.name("<-")) &&
        is.call(expr[[3]]) && identical(expr[[3]][[1]], as.name("function"))) eval(expr)
}
text <- paste(deparse(asts_function), collapse="\n")
text <- sub("I <- I + 1", "I <- I + 1; iteration <- iteration + 1", text, fixed=TRUE)
text <- sub("# Working with estimation and validation sets", "", text, fixed=TRUE)
text <- sub("est_station <- filter", "val_ID <- setdiff(data.stationID, est_ID); est_station <- filter", text, fixed=TRUE)
asts_function <- eval(parse(text=text))
load(file.path(root, "upstream", "origin.data.Rdata"))
data.pm <- data.pm.all[,c("Station_ID","Lon","Lat","UTM_X","UTM_Y","month","PM2017")]
names(data.pm)[names(data.pm) == "PM2017"] <- "PM"
n_stations <- nrow(data.coordinates.utm)
n_time <- length(unique(data.pm$month))
n_data <- nrow(data.pm)
data.stationID <- data.coordinates.utm$Station_ID
target_samplesize <- if (length(args)>=1L) as.integer(args[[1]]) else 10L
restarts <- if (length(args)>=2L) as.integer(args[[2]]) else 5L
if (target_samplesize < 5L || target_samplesize >= n_stations) stop("Target must be >=5 and less than the number of stations")
ini_sample_num <- 5L
outpath <- file.path(root, "outputs", "native_asts")
dir.create(outpath, recursive=TRUE, showWarnings=FALSE)
set.seed(0)
I <- 1L
parameters <- expand.grid(alpha=c(1,1.5,2), prior_range=c(20,25,30),
                          sample_distance=seq(10,20,by=2), boundary_distance=seq(10,15,by=1))
for (row in seq_len(nrow(parameters))) {
    p <- parameters[row,]
    sampleDis_value <- p$sample_distance
    for (restart in seq_len(restarts)) {
        initial <- analyze_inhibit_sample(ini_sample_num, p$sample_distance, p$boundary_distance)
        if (!is.null(initial)) {
            filename <- paste0("sample",target_samplesize,"_",row,".",restart,".txt")
            asts_function(filename, p$alpha, p$prior_range, initial)
        }
    }
}
extract_result(outpath)
