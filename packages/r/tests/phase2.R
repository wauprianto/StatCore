library(statcorelabs)
near <- function(x,y,tol=1e-9) stopifnot(isTRUE(all.equal(x,y,tolerance=tol,check.attributes=FALSE)))
ok <- function(method,...) {
    z <- statcore_analyze(method,...)
    stopifnot(identical(z$status,"ok"),identical(z$provenance$sdk,"0.2.0"))
    z
}
invalid <- function(method,code,...) {
    z <- statcore_analyze(method,...)
    stopifnot(identical(z$status,"invalid"),identical(z$error$code,code))
}
groups <- list(c(1,2,4,7,8),c(2,2,5,9,11,15),c(1,6,12,14))
y <- unlist(groups,use.names=FALSE); group <- factor(rep(1:3,lengths(groups)))
for (method in c("anova.oneway","anova.welch")) {
    z <- ok(method,groups=groups)
    ref <- stats::oneway.test(y~group,var.equal=method=="anova.oneway")
    near(z$statistic,ref$statistic); near(z$pValue,ref$p.value); near(z$df,ref$parameter[2])
}
z <- ok("anova.posthoc_welch",groups=groups)
p <- numeric()
for (i in seq_along(z$details$pairwise)) {
    pair <- z$details$pairwise[[i]]; a <- as.integer(sub("G","",pair$group1)); b <- as.integer(sub("G","",pair$group2))
    ref <- stats::t.test(groups[[a]],groups[[b]])
    near(pair$t,ref$statistic);near(pair$df,ref$parameter);near(pair$pValue,ref$p.value)
    p <- c(p,ref$p.value)
}
near(vapply(z$details$pairwise,function(p)p$adjustedPValue,numeric(1)),stats::p.adjust(p,"holm"))
z <- ok("rank.kruskal",groups=groups);ref <- stats::kruskal.test(groups)
near(z$statistic,ref$statistic);near(z$pValue,ref$p.value)
a <- c(1,1,3,6,8); b <- c(2,3,3,4,5)
for(alt in c("two-sided","less","greater")) {
    ralt <- if(alt=="two-sided") "two.sided" else alt
    for(method in c("rank.mannwhitney","rank.wilcoxon")) {
        paired <- method=="rank.wilcoxon"
        z <- ok(method,group_a=a,group_b=b,alternative=alt)
        # R >= 4.7 uses Pratt zero handling by default for asymptotic signed ranks.
        # StatCore explicitly uses Wilcox zero omission. Fix the reference sample,
        # not the contract, and continue comparing the original paired request.
        if (paired) {
            d <- a-b
            stopifnot(z$details$zerosOmitted==sum(d==0),
                      z$sampleSizes$A$included==sum(d!=0))
            ref <- stats::wilcox.test(d[d!=0],alternative=ralt,exact=FALSE,correct=FALSE)
        } else {
            ref <- stats::wilcox.test(a,b,alternative=ralt,exact=FALSE,correct=FALSE)
        }
        near(z$statistic,ref$statistic);near(z$pValue,ref$p.value)
    }
    # Independent exact enumeration (small tied data): combinations and signs.
    r <- rank(c(a,b)); obs <- sum(r[seq_along(a)]); all <- combn(r,length(a),sum)
    tail <- function(x,obs) if(alt=="less")mean(x<=obs) else if(alt=="greater")mean(x>=obs) else min(1,2*min(mean(x<=obs),mean(x>=obs)))
    z <- ok("rank.mannwhitney_exact",group_a=a,group_b=b,alternative=alt)
    near(z$pValue,tail(all,obs)); stopifnot(z$details$permutations=="252")
    d <- a-b; d <- d[d!=0]; r <- rank(abs(d));obs <- sum(r[d>0])
    subsets <- expand.grid(rep(list(c(0,1)),length(d)))
    all <- as.matrix(subsets)%*%r
    z <- ok("rank.wilcoxon_exact",group_a=a,group_b=b,alternative=alt)
    near(z$pValue,tail(all,obs));stopifnot(z$details$permutations==as.character(2^length(d)))
}
z <- ok("rank.mannwhitney_exact",group_a=1:32,group_b=33:64)
stopifnot(z$details$permutations=="1832624140942590534")
near(z$pValue,2/choose(64,32))
z <- ok("rank.wilcoxon_exact",group_a=1:64,group_b=rep(0,64))
stopifnot(z$details$permutations=="18446744073709551616")
near(z$pValue,2/2^64)
z <- ok("diagnostics.levene",groups=groups)
deviations <- unlist(lapply(groups,function(a)abs(a-stats::median(a))))
ref <- stats::oneway.test(deviations~group,var.equal=TRUE)
near(z$statistic,ref$statistic);near(z$pValue,ref$p.value)
z <- ok("diagnostics.normality",values=1:40)
near(z$details$skewZ,0);near(z$pValue,stats::pchisq(z$statistic,2,lower.tail=FALSE))
z <- ok("diagnostics.outliers",values=c(0,1,1,2,3,100))
stopifnot(z$details$count==1,z$details$outliers[[1]]$index==5)
ref <- stats::quantile(c(0,1,1,2,3,100),c(.25,.75),type=7)
near(z$details$q1,ref[1]);near(z$details$q3,ref[2])
x <- cbind(1:20,(1:20)^2,rep(c(-1,1),10))
z <- ok("diagnostics.vif",x=x)
for(i in 1:3) {
    ref <- summary(stats::lm(x[,i]~x[,-i]))$r.squared
    near(z$details$predictors[[i]]$vif,1/(1-ref))
}
z <- ok("effect.hedges_g",group_a=a,group_b=b)
df <- length(a)+length(b)-2; s <- sqrt(((length(a)-1)*stats::var(a)+(length(b)-1)*stats::var(b))/df)
near(z$estimate$value,(1-3/(4*df-1))*(mean(a)-mean(b))/s)
z <- ok("ztest.one",k=32,n=50,p0=.5)
near(z$statistic,(32/50-.5)/sqrt(.25/50));near(z$pValue,2*stats::pnorm(abs(z$statistic),lower.tail=FALSE))
z <- ok("ztest.one",k=5,n=15,p0=1/3)
stopifnot("SMALL_EXPECTED_COUNT" %in% unlist(z$warnings))
z <- ok("ztest.two",k_a=32,n_a=50,k_b=12,n_b=25)
ref <- stats::prop.test(c(32,12),c(50,25),correct=FALSE)
near(z$pValue,ref$p.value);near(z$statistic^2,ref$statistic)
for(q in c(.01,.5,.99)) {
    near(ok("distribution",family="normal",operation="ppf",x=q)$estimate$value,stats::qnorm(q))
    near(ok("distribution",family="t",operation="ppf",x=q,df=6)$estimate$value,stats::qt(q,6))
    near(ok("distribution",family="chi2",operation="ppf",x=q,df=6)$estimate$value,stats::qchisq(q,6))
    near(ok("distribution",family="binomial",operation="ppf",x=q,n=20,p=.4)$estimate$value,stats::qbinom(q,20,.4))
}
invalid("anova.oneway","DEGENERATE_VARIANCE",groups=list(c(1,1),c(2,2)))
invalid("rank.mannwhitney_exact","RESOURCE_LIMIT",group_a=1:33,group_b=1:33)
invalid("rank.wilcoxon_exact","INSUFFICIENT_SAMPLE",group_a=1:3,group_b=1:3)
invalid("diagnostics.normality","INSUFFICIENT_SAMPLE",values=1:19)
invalid("diagnostics.vif","DEGENERATE_VARIANCE",x=cbind(1:10,2*(1:10)))
invalid("distribution","INVALID_PROBABILITY",family="normal",operation="ppf",x=0)
invalid("ztest.two","DEGENERATE_VARIANCE",k_a=0,n_a=10,k_b=0,n_b=20)
stopifnot(length(statcore_methods())==29L)
cat("Native R SDK phase 2: 16 additional methods; independent reference, exact-enumeration and edge tests passed.\n")
