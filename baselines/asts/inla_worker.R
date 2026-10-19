# ASTS benchmark latent-field backend. This script never installs packages.
# Input contains observed readings only; unobserved responses are NA.
args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 10L) stop("Expected input, output, range, variance, resolution, threads, alpha, range probability, sigma prior, sigma probability")
if (!requireNamespace("INLA", quietly = TRUE)) stop("Install R-INLA before running ASTS")
suppressPackageStartupMessages(library(INLA))
input <- read.csv(args[[1L]], na.strings = c("nan", "NaN", "NA"))
output_path <- args[[2L]]
prior_range <- as.numeric(args[[3L]])
prior_variance <- as.numeric(args[[4L]])
resolution <- max(4L, as.integer(args[[5L]]))
threads <- max(1L, as.integer(args[[6L]]))
coords <- as.matrix(input[, c("x", "y"), drop = FALSE])
active_axes <- which(apply(coords, 2L, function(x) diff(range(x))) > 1e-9)
if (length(active_axes) == 0L) stop("SPDE requires a nonconstant index coordinate")
loc <- coords[, active_axes, drop = FALSE]
if (ncol(loc) == 1L) {
    mesh <- inla.mesh.1d(loc = seq(min(loc), max(loc), length.out = resolution),
                         degree = 2L, boundary = "free")
} else {
    mesh <- inla.mesh.2d(loc = unique(loc), max.edge = c(2 / resolution, 6 / resolution),
                         offset = c(1 / resolution, 3 / resolution), cutoff = 0.001)
}
spde <- inla.spde2.pcmatern(mesh = mesh, alpha = as.numeric(args[[7L]]),
                           prior.range = c(prior_range, as.numeric(args[[8L]])),
                           prior.sigma = c(as.numeric(args[[9L]]), as.numeric(args[[10L]])))
period <- if ("period" %in% names(input)) as.integer(factor(input$period)) else rep(1L, nrow(input))
n_periods <- max(period)
indices <- inla.spde.make.index("field", n.spde = spde$n.spde, n.group = n_periods)
A <- inla.spde.make.A(mesh, loc = loc, group = period, n.group = n_periods)
value_columns <- grep("^v[0-9]+$", names(input), value = TRUE)
result <- data.frame(row_id = seq_len(nrow(input)))
for (feature in seq_along(value_columns)) {
    response <- input[[value_columns[[feature]]]]
    if (all(is.na(response))) {
        result[[paste0("mean_", feature - 1L)]] <- 0
        result[[paste0("var_", feature - 1L)]] <- prior_variance
        next
    }
    covariates <- data.frame(Intercept = rep(1, nrow(input)))
    for (axis in active_axes) {
        covariates[[paste0("coord", axis)]] <- as.numeric(scale(coords[, axis]))
    }
    stack <- inla.stack(data = list(response = response), A = list(A, 1),
                         effects = list(indices, covariates),
                         tag = "prediction")
    prediction_index <- inla.stack.index(stack, "prediction")$data
    if (n_periods > 1L) {
        formula <- response ~ -1 + Intercept + f(field, model = spde, group = field.group,
                                                 control.group = list(model = "ar1", hyper = list(theta = list(prior = "pccor1", param = c(0, 0.9)))))
    } else {
        formula <- response ~ -1 + Intercept + f(field, model = spde)
    }
    for (axis in active_axes) {
        formula <- update.formula(formula, paste(". ~ . +", paste0("coord", axis)))
    }
    fit <- inla(formula, data = inla.stack.data(stack), family = "gaussian",
                 control.predictor = list(A = inla.stack.A(stack), compute = TRUE),
                 control.compute = list(dic = FALSE, cpo = FALSE),
                 control.inla = list(strategy = "laplace"),
                 num.threads = as.character(threads), verbose = FALSE)
    result[[paste0("mean_", feature - 1L)]] <- fit$summary.linear.predictor[prediction_index, "mean"]
    result[[paste0("var_", feature - 1L)]] <- fit$summary.linear.predictor[prediction_index, "sd"] ^ 2
}
write.csv(result, output_path, row.names = FALSE, na = "NA")
