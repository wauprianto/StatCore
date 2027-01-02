# Group comparison, rank inference, standardized effects, and proportion tests.
.sc_array2 <- function(x, minimum=2L, cap=50000L, magnitude=Inf) {
    if (is.list(x) && any(vapply(x, function(v) is.list(v) || length(v)>1L, logical(1L))))
        .sc_invalid("INVALID_SHAPE")
    if (!is.numeric(x) && !is.list(x) || !is.null(dim(x)) || is.object(x)) .sc_invalid("INVALID_SHAPE")
    if (length(x)>cap) .sc_invalid("RESOURCE_LIMIT")
    if (length(x)<minimum) .sc_invalid("INSUFFICIENT_SAMPLE")
    a <- .sc_vector(x, cap=cap, exact=TRUE)
    if (any(abs(a)>magnitude)) .sc_invalid("INVALID_INPUT_OR_RANGE")
    a
}
.sc_groups2 <- function(groups, minimum=2L, magnitude=Inf) {
    if (!is.list(groups) || length(groups)<2L || !is.null(names(groups))) .sc_invalid("INVALID_SHAPE")
    if (length(groups)>30L) .sc_invalid("RESOURCE_LIMIT")
    a <- lapply(groups,.sc_array2,minimum=minimum,magnitude=magnitude)
    if (sum(lengths(a))>50000L) .sc_invalid("RESOURCE_LIMIT")
    a
}
.sc_group_sizes <- function(groups) stats::setNames(lapply(lengths(groups),.sc_sizes),paste0("G",seq_along(groups)))
.sc_moments <- function(a,magnitude=Inf) {
    if (any(abs(a)>magnitude)) .sc_invalid("INVALID_INPUT_OR_RANGE")
    c <- .sc_center(a)
    list(n=length(a),center=c,variance=.sc_var(.sc_sd(c$dev,length(a)-1)))
}
.sc_group_summary <- function(a,magnitude=Inf) {
    m <- lapply(a,.sc_moments,magnitude=magnitude)
    anchor <- m[[1L]]$center
    list(m=m,anchor=anchor,
         summary=lapply(m,function(x) list(n=x$n,mean=.sc_mean(x$center),variance=x$variance)),
         relative=vapply(m,function(x).sc_contrast(x$center,anchor),numeric(1L)))
}
.sc_group_hyp <- function() list(H0="all group means equal",H1="at least one group mean differs",alternative="greater")
.sc_anova_oneway <- function(groups,alpha=.05) {
    a <- .sc_groups2(groups); m <- .sc_group_summary(a)
    ns <- lengths(a); n <- sum(ns); k <- length(a); v <- vapply(m$m,function(x)x$variance,numeric(1))
    grand <- sum(ns*m$relative)/n
    between <- sum(ns*(m$relative-grand)^2); within <- sum((ns-1)*v)
    if (within<=0) .sc_invalid("DEGENERATE_VARIANCE")
    d1 <- k-1; d2 <- n-k; f <- (between/d1)/(within/d2)
    list(alpha=alpha,hypothesis=.sc_group_hyp(),statistic=f,df=d2,pValue=stats::pf(f,d1,d2,lower.tail=FALSE),
         sampleSizes=.sc_group_sizes(a),assumptions=.sc_assumptions("independentUnits","normalResiduals","equalVariance"),
         effectSize=list(name="eta squared",value=between/(between+within),definition="SS between / SS total"),
         details=list(dfBetween=d1,dfWithin=d2,ssBetween=between,ssWithin=within,groups=m$summary),
         options=list(method="classical"))
}
.sc_anova_welch <- function(groups,alpha=.05) {
    a <- .sc_groups2(groups); m <- .sc_group_summary(a)
    ns <- lengths(a); k <- length(a); v <- vapply(m$m,function(x)x$variance,numeric(1))
    if (any(v<=0)) .sc_invalid("DEGENERATE_VARIANCE")
    w <- ns/v; total <- sum(w); mean <- sum(w/total*m$relative)
    term <- sum((1-w/total)^2/(ns-1))
    d1 <- k-1; d2 <- (k*k-1)/(3*term)
    f <- (sum(w*(m$relative-mean)^2)/d1)/(1+2*(k-2)*term/(k*k-1))
    list(alpha=alpha,hypothesis=.sc_group_hyp(),statistic=f,df=d2,pValue=stats::pf(f,d1,d2,lower.tail=FALSE),
         sampleSizes=.sc_group_sizes(a),assumptions=list(independentUnits="unknown",normalMeans="unknown",equalVariance="not_applicable"),
         options=list(method="Welch"),details=list(dfBetween=d1,dfWithin=d2,
             weightedMean=sum(c(m$anchor$origin,m$anchor$offset,mean)),groups=m$summary))
}
.sc_posthoc_welch <- function(groups,alpha=.05) {
    a <- .sc_groups2(groups); m <- .sc_group_summary(a,1e100)$m
    pairs <- list()
    for(i in seq_len(length(a)-1L)) for(j in seq.int(i+1L,length(a))) {
        x <- m[[i]]; y <- m[[j]]
        va <- x$variance/x$n; vb <- y$variance/y$n; v <- va+vb
        if(v<=0) .sc_invalid("DEGENERATE_VARIANCE")
        df <- 1/((va/v)^2/(x$n-1)+(vb/v)^2/(y$n-1))
        diff <- .sc_contrast(x$center,y$center); t <- diff/sqrt(v)
        pairs[[length(pairs)+1L]] <- list(group1=paste0("G",i),group2=paste0("G",j),diff=diff,t=t,df=df,
            pValue=2*stats::pt(abs(t),df,lower.tail=FALSE),adjustedPValue=0,reject=FALSE)
    }
    p <- vapply(pairs,function(x)x$pValue,numeric(1)); adj <- stats::p.adjust(p,"holm")
    for(i in seq_along(pairs)) {pairs[[i]]$adjustedPValue <- adj[i]; pairs[[i]]$reject <- adj[i]<=alpha}
    warnings <- list("PAIRWISE_WELCH_HOLM_NOT_AN_OMNIBUS_TEST")
    if(any(p==0)) warnings <- c(warnings,list("PAIRWISE_P_ZERO_CHECK_PRECISION_OR_BOUNDARY"))
    list(alpha=alpha,sampleSizes=.sc_group_sizes(a),assumptions=.sc_assumptions("independentSamples","normalityWithinGroups"),
         warnings=warnings,options=list(correction="holm",method="welch_t"),details=list(pairwise=pairs,comparisonCount=length(pairs)))
}
.sc_hedges <- function(group_a,group_b,nan_policy="raise") {
    g <- .sc_samples(group_a,group_b,two=TRUE,policy=nan_policy,cap_total=50000L)
    a <- .sc_moments(g$a,1e100); b <- .sc_moments(g$b,1e100)
    df <- a$n+b$n-2
    v <- ((a$n-1)*a$variance+(b$n-1)*b$variance)/df
    if(v<=0) .sc_invalid("DEGENERATE_VARIANCE")
    diff <- .sc_contrast(a$center,b$center); sd <- sqrt(v); d <- diff/sd; j <- 1-3/(4*df-1); h <- j*d
    list(estimate=.sc_estimate("Hedges g",h,"standardized"),
         effectSize=list(name="Hedges g",value=h,definition="Independent pooled standardized mean difference with J approximation"),
         df=df,sampleSizes=g$ns,assumptions=.sc_assumptions("independentSamples","equalVariances"),
         options=list(nanPolicy=nan_policy,correction="J_approximation"),
         details=list(cohenD=d,correctionFactor=j,pooledSD=sd,meanDifference=diff))
}
.sc_rank <- function(x) {
    counts <- as.double(rle(sort(x))$lengths)
    list(r=rank(x,ties.method="average"),tieSum=sum(counts^3-counts),tied=sum(counts[counts>1]))
}
.sc_normal_tail <- function(z,alt) switch(alt,"two-sided"=2*stats::pnorm(abs(z),lower.tail=FALSE),
    less=stats::pnorm(z),greater=stats::pnorm(z,lower.tail=FALSE))
.sc_rank_effect <- function(value,def) list(name="rank biserial",value=value,definition=def)
.sc_rank_mann <- function(group_a,group_b,alpha=.05,alternative="two-sided") {
    a <- .sc_array2(group_a); b <- .sc_array2(group_b); n <- as.double(length(a)); m <- as.double(length(b))
    if(n+m>50000) .sc_invalid("RESOURCE_LIMIT")
    r <- .sc_rank(c(a,b)); u <- sum(r$r[seq_len(n)])-n*(n+1)/2
    v <- n*m/12*((n+m+1)-r$tieSum/((n+m)*(n+m-1)))
    if(v<=0) .sc_invalid("DEGENERATE_VARIANCE")
    z <- (u-n*m/2)/sqrt(v)
    .sc_inference("rank location",0,alternative,alpha,.sc_assumptions("independentUnits","similarShapeForLocation"),
        statistic=u,pValue=.sc_normal_tail(z,alternative),sampleSizes=list(A=.sc_sizes(n),B=.sc_sizes(m)),
        warnings=if(min(n,m)<8) list("SMALL_SAMPLE_ASYMPTOTIC") else list(),
        effectSize=.sc_rank_effect(2*u/(n*m)-1,"2U/(nA*nB)-1"),
        options=list(method="normal approximation",continuityCorrection=FALSE,alternative=alternative),
        details=list(z=z,uOther=n*m-u,tieSum=r$tieSum))
}
.sc_rank_wilcoxon <- function(group_a,group_b,alpha=.05,alternative="two-sided") {
    a <- .sc_array2(group_a); b <- .sc_array2(group_b)
    if(length(a)!=length(b)) .sc_invalid("LENGTH_MISMATCH")
    d <- a-b; .sc_finite(d); d <- d[d!=0]; n <- as.double(length(d))
    if(n<2) .sc_invalid("INSUFFICIENT_SAMPLE")
    r <- .sc_rank(abs(d)); pos <- sum(r$r[d>0]); neg <- sum(r$r[d<0])
    v <- n*(n+1)*(2*n+1)/24-r$tieSum/48
    if(v<=0) .sc_invalid("DEGENERATE_VARIANCE")
    z <- (pos-n*(n+1)/4)/sqrt(v)
    .sc_inference("signed rank location",0,alternative,alpha,.sc_assumptions("independentPairs","symmetricDifferences"),
        statistic=pos,pValue=.sc_normal_tail(z,alternative),
        sampleSizes=list(A=.sc_sizes(length(a),n),B=.sc_sizes(length(b),n)),
        warnings=if(n<8) list("SMALL_SAMPLE_ASYMPTOTIC") else list(),
        effectSize=.sc_rank_effect((pos-neg)/(pos+neg),"(W+ - W-)/(W+ + W-)"),
        options=list(method="normal approximation",continuityCorrection=FALSE,alternative=alternative,zeroMethod="wilcox"),
        details=list(z=z,wNegative=neg,zerosOmitted=length(a)-n,tieSum=r$tieSum))
}
.sc_rank_kruskal <- function(groups,alpha=.05) {
    a <- .sc_groups2(groups); ns <- lengths(a); n <- as.double(sum(ns)); k <- length(a)
    r <- .sc_rank(unlist(a,use.names=FALSE)); factor <- 1-r$tieSum/(n^3-n)
    if(factor<=0) .sc_invalid("DEGENERATE_VARIANCE")
    sums <- vapply(split(r$r,rep(seq_along(a),ns)),sum,numeric(1))
    h <- max(0,(12*sum(sums^2/ns)/(n*(n+1))-3*(n+1))/factor)
    list(alpha=alpha,hypothesis=list(H0="all group rank distributions equal",H1="at least one group differs",alternative="greater"),
        statistic=h,df=k-1,pValue=stats::pchisq(h,k-1,lower.tail=FALSE),sampleSizes=.sc_group_sizes(a),
        assumptions=.sc_assumptions("independentUnits","similarShapeForLocation"),
        warnings=if(min(ns)<5) list("SMALL_SAMPLE_ASYMPTOTIC") else list(),
        effectSize=list(name="epsilon squared",value=max(0,(h-k+1)/(n-k)),definition="max(0,(H-k+1)/(N-k))"),
        options=list(method="tie-corrected asymptotic"),details=list(meanRanks=.sc_array(sums/ns),tieCorrection=factor))
}

# Conditional rank counts use radix-2^26 limbs in a dense, bounded DP. Each
# addition is exact, including the maximum 2^64 sign permutations.
.sc_dp_add <- function(dst,src) {
    base <- .sc_big_base; carry <- 0
    for(i in 1:3) {t <- dst[,i]+src[,i]+carry; carry <- floor(t/base); dst[,i] <- t-carry*base}
    if(any(carry!=0)) .sc_invalid("INVALID_INPUT_OR_RANGE")
    dst
}
.sc_dp_tail <- function(dp,obs,alt) {
    # Convert exact individual counts only after integer combinatorial work.
    d <- dp[,1]+dp[,2]*.sc_big_base+dp[,3]*.sc_big_base^2
    total <- sum(d); low <- sum(d[seq_len(obs+1L)]); high <- sum(d[seq.int(obs+1L,length(d))])
    min(1,switch(alt,less=low,greater=high,"two-sided"=2*min(low,high))/total)
}
.sc_big_decimal <- function(x) {
    digits <- character()
    repeat {
        rem <- 0; out <- numeric(length(x))
        for(i in rev(seq_along(x))) {t <- rem*.sc_big_base+x[i]; out[i] <- floor(t/10); rem <- t-10*out[i]}
        digits <- c(as.character(rem),digits); x <- .sc_big_trim(out)
        if(length(x)==1L && x==0) break
    }
    paste0(digits,collapse="")
}
.sc_choose_string <- function(n,k) {
    x <- 1; k <- min(k,n-k)
    for(j in seq_len(k)) x <- .sc_big_div(.sc_big_mul(x,n-j+1),j)
    .sc_big_decimal(x)
}
.sc_rank_mann_exact <- function(group_a,group_b,alpha=.05,alternative="two-sided") {
    a <- .sc_array2(group_a,1L,64L); b <- .sc_array2(group_b,1L,64L); n <- length(a); m <- length(b)
    if(n+m>64L) .sc_invalid("RESOURCE_LIMIT")
    r <- .sc_rank(c(a,b)); ranks <- as.integer(2*r$r); maxsum <- sum(ranks)
    zero <- matrix(0,maxsum+1L,3L); dp <- replicate(n+1L,zero,simplify=FALSE); dp[[1L]][1L,1L] <- 1
    for(i in seq_along(ranks)) {
        v <- ranks[i]; src <- seq_len(maxsum+1L-v); dst <- src+v
        for(j in rev(seq_len(min(n,i)))) dp[[j+1L]][dst,] <- .sc_dp_add(dp[[j+1L]][dst,,drop=FALSE],dp[[j]][src,,drop=FALSE])
    }
    obs <- sum(ranks[seq_len(n)]); u <- (obs-n*(n+1))/2
    .sc_inference("rank location",0,alternative,alpha,.sc_assumptions("independentUnits","exchangeableUnderNull","similarShapeForLocation"),
        statistic=u,pValue=.sc_dp_tail(dp[[n+1L]],obs,alternative),sampleSizes=list(A=.sc_sizes(n),B=.sc_sizes(m)),
        warnings=if(r$tied) list("TIES_CONDITIONAL_EXACT") else list(),
        options=list(method="conditional exact permutation",alternative=alternative,twoSidedConvention="twice min of inclusive tails, capped at 1"),
        details=list(uOther=n*m-u,tiedObservations=r$tied,permutations=.sc_choose_string(n+m,n)),
        effectSize=.sc_rank_effect(2*u/(n*m)-1,"2U/(nA*nB)-1"))
}
.sc_rank_wilcoxon_exact <- function(group_a,group_b,alpha=.05,alternative="two-sided") {
    a <- .sc_array2(group_a,1L,64L); b <- .sc_array2(group_b,1L,64L)
    if(length(a)!=length(b)) .sc_invalid("LENGTH_MISMATCH")
    d <- a-b; .sc_finite(d); d <- d[d!=0]; n <- length(d)
    if(!n) .sc_invalid("INSUFFICIENT_SAMPLE")
    r <- .sc_rank(abs(d)); ranks <- as.integer(2*r$r); maxsum <- sum(ranks)
    dp <- matrix(0,maxsum+1L,3L); dp[1L,1L] <- 1
    for(v in ranks) {src <- seq_len(maxsum+1L-v); dst <- src+v; dp[dst,] <- .sc_dp_add(dp[dst,,drop=FALSE],dp[src,,drop=FALSE])}
    obs <- sum(ranks[d>0]); pos <- obs/2; neg <- (maxsum-obs)/2
    warnings <- if(r$tied) list("TIES_CONDITIONAL_EXACT") else list()
    if(n!=length(a)) warnings <- c(warnings,list("ZERO_DIFFERENCES_OMITTED"))
    total <- 1; for(i in seq_len(n)) total <- .sc_big_mul(total,2)
    .sc_inference("signed rank location",0,alternative,alpha,.sc_assumptions("independentPairs","symmetricDifferences"),
        statistic=pos,pValue=.sc_dp_tail(dp,obs,alternative),sampleSizes=list(A=.sc_sizes(length(a),n),B=.sc_sizes(length(b),n)),
        warnings=warnings,options=list(method="conditional exact sign permutation",alternative=alternative,zeroMethod="wilcox",
          twoSidedConvention="twice min of inclusive tails, capped at 1"),
        details=list(wNegative=neg,zerosOmitted=length(a)-n,tiedObservations=r$tied,permutations=.sc_big_decimal(total)),
        effectSize=.sc_rank_effect((pos-neg)/(pos+neg),"(W+ - W-)/(W+ + W-)"))
}

# Error-free product decomposition for signed proportion contrasts. Inputs
# to these products are bounded by 2^53, so Dekker splitting cannot overflow.
.sc_two_prod <- function(a,b) {
    split <- function(x) {c <- (2^27+1)*x; hi <- c-(c-x); c(hi,x-hi)}
    aa <- split(a); bb <- split(b); p <- a*b
    e <- ((aa[1]*bb[1]-p)+aa[1]*bb[2]+aa[2]*bb[1])+aa[2]*bb[2]
    c(p,e)
}
.sc_z_fields <- function(value,null,contrast,se,alternative,alpha,ns,label,small,...,float_null=FALSE) {
    if(se==0) .sc_invalid("DEGENERATE_VARIANCE")
    z <- contrast/se
    .sc_inference(label,null,alternative,alpha,list(independentBernoulli="unknown",expectedCountsAtLeast5=if(small)"violated" else "supported"),
        statistic=z,pValue=.sc_normal_tail(z,alternative),sampleSizes=ns,
        estimate=.sc_estimate(label,value,"proportion"),warnings=if(small)list("SMALL_EXPECTED_COUNT") else list(),
        options=list(alternative=alternative,null=null),...,float_null=float_null)
}
.sc_z_one <- function(k,n,p0,alpha=.05,alternative="two-sided") {
    kn <- .sc_count(k,n); k <- kn[1]; n <- kn[2]; p0 <- .sc_real(p0)
    if(p0<=0 || p0>=1) .sc_invalid("INVALID_PROBABILITY")
    p <- .sc_two_prod(n,p0); contrast <- sum(c(k,-p))/n
    ci <- .sc_score_wilson(k,n,alpha,alternative)$confidenceInterval
    exp_count <- .sc_two_prod(n,min(p0,1-p0))
    .sc_z_fields(k/n,p0,contrast,sqrt(p0)*sqrt(1-p0)/sqrt(n),alternative,alpha,list(A=.sc_sizes(n)),
        "proportion",(exp_count[1]-5)+exp_count[2]<0,confidenceInterval=ci,float_null=TRUE)
}
.sc_z_two <- function(k_a,n_a,k_b,n_b,alpha=.05,alternative="two-sided") {
    an <- .sc_count(k_a,n_a); bm <- .sc_count(k_b,n_b)
    a <- an[1]; n <- an[2]; b <- bm[1]; m <- bm[2]
    successes <- a+b; failures <- (n-a)+(m-b); total <- n+m
    p <- successes/total; q <- failures/total
    am <- .sc_two_prod(a,m); bn <- .sc_two_prod(b,n)
    contrast <- sum(c(am[1],-bn[1],am[2],-bn[2]))/(n*m)
    # Preserve the exact total's low component and compare expected counts
    # without a sum that discards low bits on platforms with binary64 sums.
    total_lo <- (n-(total-m))+(m-(total-(total-m)))
    lhs <- .sc_two_prod(min(n,m),min(successes,failures))
    rhs <- .sc_two_prod(5,total)
    small <- (lhs[1]-rhs[1])+(lhs[2]-rhs[2]-5*total_lo)<0
    .sc_z_fields(contrast,0,contrast,sqrt(p)*sqrt(q)*.sc_hypot(1/sqrt(n),1/sqrt(m)),alternative,alpha,
        list(A=.sc_sizes(n),B=.sc_sizes(m)),"p(A)-p(B)",
        small,
        details=list(pooledProportion=p))
}
