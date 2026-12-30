# Independent base R cross-check for the public case-study snapshot.
# Run from the repository root. No external packages are needed.
d <- read.csv("examples/research-penguins.csv", na.strings = c("", "NA"))
cols <- c("bill_length_mm", "bill_depth_mm", "flipper_length_mm", "body_mass_g")
d <- d[complete.cases(d[, cols]), ]
stopifnot(nrow(d) == 342L)
labels <- c("Adelie", "Chinstrap", "Gentoo")
g <- lapply(labels, function(label) d$body_mass_g[d$species == label])
stopifnot(identical(lengths(g), c(151L, 68L, 123L)))
names(g) <- labels
print(data.frame(n = lengths(g), mean = sapply(g, mean), sd = sapply(g, sd)))
# Brown-Forsythe is ordinary one-way ANOVA on median-centered absolute deviations.
dev <- unlist(lapply(g, function(a) abs(a - median(a))))
print(summary(aov(dev ~ factor(rep(labels, lengths(g))))))
print(oneway.test(body_mass_g ~ species, data = d, var.equal = FALSE))
pairs <- combn(labels, 2)
p <- apply(pairs, 2, function(pair) t.test(g[[pair[1]]], g[[pair[2]]])$p.value)
print(data.frame(first = pairs[1, ], second = pairs[2, ], p = p,
                 holm = p.adjust(p, method = "holm")))
a <- subset(d, species == "Adelie")
quartiles <- quantile(a$body_mass_g, probs = c(.25, .75), type = 7)
fences <- quartiles + c(-1, 1) * 1.5 * diff(quartiles)
print(fences)
print(which(a$body_mass_g < fences[1] | a$body_mass_g > fences[2]))
print(cor.test(a$flipper_length_mm, a$body_mass_g, method = "spearman", exact = FALSE))
fit <- lm(body_mass_g ~ bill_length_mm + bill_depth_mm + flipper_length_mm, data = a)
print(diag(solve(cor(a[, cols[1:3]]))))
# Explicit HC3 sandwich reference, independent of StatCore's QR implementation.
X <- model.matrix(fit)
bread <- solve(crossprod(X))
w <- (residuals(fit) / (1 - hatvalues(fit)))^2
hc3 <- bread %*% crossprod(X, X * w) %*% bread
print(data.frame(estimate = coef(fit), hc3_se = sqrt(diag(hc3))))
# Ordered numeric reference; corresponds to tests/fixtures/penguins-r-reference.json.
dput(c(summary(aov(dev ~ factor(rep(labels, lengths(g)))))[[1]][["F value"]][1],
       oneway.test(body_mass_g ~ species, data = d, var.equal = FALSE)$statistic,
       p, p.adjust(p, method = "holm"), fences,
       cor.test(a$flipper_length_mm, a$body_mass_g, method = "spearman", exact = FALSE)$estimate,
       cor.test(a$flipper_length_mm, a$body_mass_g, method = "spearman", exact = FALSE)$p.value,
       diag(solve(cor(a[, cols[1:3]]))), coef(fit), sqrt(diag(hc3))))
