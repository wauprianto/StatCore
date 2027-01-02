# Diagnostics are descriptive or assumption checks, not proofs of validity.
.sc_diag_center <- function(a) {
    c <- .sc_center(a); scale <- max(abs(c$dev))
    if(scale==0 || scale<=1e-13*abs(.sc_mean(c))) .sc_invalid("DEGENERATE_VARIANCE")
    c$dev/scale
}
.sc_normality <- function(values,alpha=.05) {
    a <- .sc_array2(values,20L,magnitude=1e100); x <- .sc_diag_center(a); n <- as.double(length(x))
    m2 <- mean(x^2); skew <- mean(x^3)/m2^1.5; kurt <- mean(x^4)/m2^2
    y <- skew*sqrt((n+1)*(n+3)/(6*(n-2)))
    b2 <- 3*(n*n+27*n-70)*(n+1)*(n+3)/((n-2)*(n+5)*(n+7)*(n+9))
    w2 <- -1+sqrt(2*(b2-1)); sz <- asinh(y/sqrt(2/(w2-1)))/sqrt(.5*log(w2))
    expected <- 3*(n-1)/(n+1); v <- 24*n*(n-2)*(n-3)/((n+1)^2*(n+3)*(n+5))
    xx <- (kurt-expected)/sqrt(v)
    beta <- 6*(n*n-5*n+2)/((n+7)*(n+9))*sqrt(6*(n+3)*(n+5)/(n*(n-2)*(n-3)))
    at <- 6+8/beta*(2/beta+sqrt(1+4/beta^2))
    den <- 1+xx*sqrt(2/(at-4))
    if(den==0) .sc_invalid("INVALID_INPUT_OR_RANGE")
    kz <- (1-2/(9*at)-sign(den)*((1-2/at)/abs(den))^(1/3))/sqrt(2/(9*at))
    k2 <- sz^2+kz^2
    list(hypothesis=list(H0="population is normally distributed",H1="population is not normally distributed",alternative="greater"),
        statistic=k2,df=2,pValue=exp(-k2/2),alpha=alpha,sampleSizes=list(A=.sc_sizes(n)),
        assumptions=.sc_assumptions("independentUnits"),warnings=list("NONREJECTION_DOES_NOT_PROVE_NORMALITY"),
        options=list(method="D'Agostino-Pearson K2"),details=list(skewZ=sz,kurtosisZ=kz))
}
.sc_levene <- function(groups,alpha=.05) {
    a <- .sc_groups2(groups,3L,1e100); ns <- lengths(a); n <- sum(ns); k <- length(a)
    raw <- lapply(a,function(g) {shift <- g-.sc_near_origin(g); abs(shift-stats::median(shift))})
    scale <- max(unlist(raw,use.names=FALSE)); if(scale==0) .sc_invalid("DEGENERATE_VARIANCE")
    dev <- lapply(raw,function(g)g/scale); means <- vapply(dev,mean,numeric(1))
    grand <- sum(ns*means)/n; between <- sum(ns*(means-grand)^2)
    within <- sum(vapply(seq_along(dev),function(i)sum((dev[[i]]-means[i])^2),numeric(1)))
    if(within<=0) .sc_invalid("DEGENERATE_VARIANCE")
    d1 <- k-1; d2 <- n-k; f <- (between/d1)/(within/d2)
    list(hypothesis=list(H0="all group variances equal",H1="at least one group variance differs",alternative="greater"),
        statistic=f,df=d2,pValue=stats::pf(f,d1,d2,lower.tail=FALSE),alpha=alpha,sampleSizes=.sc_group_sizes(a),
        assumptions=.sc_assumptions("independentUnits"),warnings=list("NONREJECTION_DOES_NOT_PROVE_EQUAL_VARIANCE"),
        options=list(center="median"),details=list(dfBetween=d1,dfWithin=d2,center="median"))
}
.sc_outliers <- function(values) {
    a <- .sc_array2(values,4L,magnitude=1e100); origin <- .sc_near_origin(a); shifted <- a-origin
    q <- as.numeric(stats::quantile(shifted,c(.25,.75),type=7,names=FALSE)); iqr <- q[2]-q[1]
    low <- q[1]-1.5*iqr; high <- q[2]+1.5*iqr; flags <- which(shifted<low|shifted>high)
    warnings <- list("OUTLIER_FLAGS_DO_NOT_JUSTIFY_REMOVAL")
    if(iqr==0) warnings <- c(warnings,list("ZERO_IQR"))
    list(sampleSizes=list(A=.sc_sizes(length(a))),warnings=warnings,
        options=list(method="Tukey",multiplier=1.5,quantile="linear"),
        details=list(q1=origin+q[1],q3=origin+q[2],iqr=iqr,lowerFence=origin+low,upperFence=origin+high,
                     outliers=lapply(flags,function(i)list(index=i-1L,value=a[i])),count=length(flags)))
}
.sc_vif <- function(x) {
    if(is.matrix(x)) x <- lapply(seq_len(nrow(x)),function(i)x[i,])
    if(!is.list(x) || !length(x) || !is.null(names(x))) .sc_invalid("INVALID_SHAPE")
    if(length(x)>5000L) .sc_invalid("RESOURCE_LIMIT")
    if(any(!vapply(x,function(row)(is.list(row)||is.numeric(row))&&is.null(dim(row)),logical(1)))) .sc_invalid("INVALID_SHAPE")
    ns <- lengths(x); p <- ns[1]; n <- length(x)
    if(any(ns>20L)) .sc_invalid("RESOURCE_LIMIT")
    if(any(ns!=p)) .sc_invalid("INVALID_SHAPE")
    rows <- lapply(x,.sc_array2,minimum=1L,magnitude=1e100)
    if(n<=p+1L) .sc_invalid("INSUFFICIENT_SAMPLE")
    mat <- do.call(rbind,rows)
    unit <- vapply(seq_len(p),function(i) {v <- .sc_diag_center(mat[,i]); v/sqrt(sum(v^2))},numeric(n))
    # The contract checks the diagonal in an unpivoted QR. Use R's LINPACK
    # with zero tolerance to retain original order, preserving detection.
    qr0 <- qr(unit,tol=0,LAPACK=FALSE); r <- qr.R(qr0); diagonal <- abs(diag(r))
    if(min(diagonal)<=1e-10*max(diagonal)) .sc_invalid("DEGENERATE_VARIANCE")
    inv <- backsolve(r,diag(p)); vifs <- pmax(1,rowSums(inv^2)); maximum <- max(vifs)
    warnings <- list("VIF_THRESHOLDS_ARE_HEURISTIC"); if(maximum>10) warnings <- c(warnings,list("VIF_HIGH"))
    list(sampleSizes=list(A=.sc_sizes(n)),warnings=warnings,options=list(centered=TRUE,standardized=TRUE),
        details=list(predictors=lapply(seq_len(p),function(i)list(term=paste0("x",i),vif=vifs[i],tolerance=1/vifs[i])),maxVif=maximum))
}
.sc_distribution <- function(family,operation,x,df=NULL,n=NULL,p=NULL,loc=0,scale=1) {
    x <- .sc_real(x); loc <- .sc_real(loc); scale <- .sc_real(scale)
    if(!is.character(family)||length(family)!=1L||is.na(family)) .sc_invalid("INVALID_PARAMETERS")
    if(family=="normal" && scale>0 && is.null(df)&&is.null(n)&&is.null(p)) {
        d <- function(x)stats::dnorm(x,loc,scale); cdf <- function(x)stats::pnorm(x,loc,scale)
        sf <- function(x)stats::pnorm(x,loc,scale,lower.tail=FALSE); lsf <- function(x)stats::pnorm(x,loc,scale,lower.tail=FALSE,log.p=TRUE)
        q <- function(x)stats::qnorm(x,loc,scale)
    } else if(family %in% c("t","chi2") && is.null(n)&&is.null(p)&&loc==0&&scale==1 && .sc_real(df)>0) {
        if(family=="t") {
            d <- function(x)stats::dt(x,df); cdf <- function(x)stats::pt(x,df); sf <- function(x)stats::pt(x,df,lower.tail=FALSE)
            lsf <- function(x) log(sf(x)); q <- function(x)stats::qt(x,df)
        } else {
            d <- function(x)stats::dchisq(x,df); cdf <- function(x)stats::pchisq(x,df); sf <- function(x)stats::pchisq(x,df,lower.tail=FALSE)
            lsf <- function(x) log(sf(x)); q <- function(x)stats::qchisq(x,df)
        }
    } else if(family=="binomial" && is.null(df)&&loc==0&&scale==1 && .sc_real(p)>=0 && p<=1) {
        kn <- .sc_count(0,n); n <- kn[2]
        d <- function(x)if(x!=floor(x)) 0 else stats::dbinom(x,n,p)
        cdf <- function(x)stats::pbinom(x,n,p); sf <- function(x)stats::pbinom(x,n,p,lower.tail=FALSE)
        lsf <- function(x)log(sf(x)); q <- function(x)stats::qbinom(x,n,p)
    } else .sc_invalid("INVALID_PARAMETERS")
    op <- .sc_choice(operation,c("cdf","sf","logsf",if(family=="binomial")"pmf" else "pdf","ppf"),"INVALID_OPERATION")
    if(op=="ppf"&&(x<=0||x>=1)) .sc_invalid("INVALID_PROBABILITY")
    if(family=="chi2"&&op %in% c("cdf","sf","logsf")) {
        if(df<1e-300||(x>0&&x/2==0)) .sc_invalid("INVALID_INPUT_OR_RANGE")
        upper <- sf(x)
        if(!is.finite(upper)||upper<0||upper>1) .sc_invalid("INVALID_INPUT_OR_RANGE")
        value <- switch(op,sf=upper,cdf=if(upper<.5)1-upper else cdf(x),
                        logsf=if(upper>0) {if(upper>=.5)log1p(-cdf(x)) else log(upper)} else .sc_invalid("INVALID_INPUT_OR_RANGE"))
    } else value <- switch(op,cdf=cdf(x),sf=sf(x),logsf=lsf(x),pdf=d(x),pmf=d(x),ppf=q(x))
    if(!is.finite(value)||(op %in% c("cdf","sf","pmf")&&(value<0||value>1))||
       (op=="logsf"&&value>0)) .sc_invalid("INVALID_INPUT_OR_RANGE")
    list(estimate=.sc_estimate(op,value,"scalar"),options=list(family=family,operation=op,x=x,df=df,n=n,p=p,loc=loc,scale=scale),
        warnings=if(value==0&&op %in% c("cdf","sf"))list("TAIL_ZERO_CHECK_SUPPORT_OR_PRECISION") else list())
}
