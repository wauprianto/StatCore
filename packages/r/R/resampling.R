# Equal-arm normal-approximation power calculations, a beta posterior and
# deterministic bounded resampling. The generator is not cryptographic.
.sc_power_plan <- function(delta,s0,s1,power,alpha,alternative,options) {
    power <- .sc_real(power)
    if(power<=.5||power>=1||alpha>=.5) .sc_invalid("INVALID_PARAMETERS")
    if(delta==0||(alternative=="less"&&delta>0)||(alternative=="greater"&&delta<0)) .sc_invalid("INVALID_DIRECTION")
    crit<-stats::qnorm(alpha/if(alternative=="two-sided")2 else 1,lower.tail=FALSE)
    n<-ceiling(((crit*s0+stats::qnorm(power)*s1)/abs(delta))^2)
    if(!is.finite(n)) .sc_invalid("INVALID_INPUT_OR_RANGE")
    if(n>2^52) .sc_invalid("RESOURCE_LIMIT")
    n<-max(2,n)
    list(estimate=.sc_estimate("sample size per arm",n,"observations"),alpha=alpha,
        assumptions=.sc_assumptions("independentGroups","normalApproximation"),details=list(total=2*n,delta=delta),
        options=c(list(targetPower=power,alternative=alternative),options))
}
.sc_power_means <- function(delta,sd,power=.8,alpha=.05,alternative="two-sided") {
    sd<-.sc_real(sd);if(sd<=0) .sc_invalid("INVALID_PARAMETERS")
    delta<-.sc_real(delta)
    .sc_power_plan(delta,sqrt(2)*sd,sqrt(2)*sd,power,alpha,alternative,list(sd=sd,delta=delta))
}
.sc_power_prop <- function(p_a,p_b,power=.8,alpha=.05,alternative="two-sided") {
    a<-.sc_real(p_a);b<-.sc_real(p_b)
    if(a<=0||a>=1||b<=0||b>=1) .sc_invalid("INVALID_PROBABILITY")
    p<-(a+b)/2
    z<-.sc_power_plan(a-b,sqrt(2*p*(1-p)),sqrt(a*(1-a)+b*(1-b)),power,alpha,alternative,list(pA=a,pB=b))
    if(z$estimate$value*min(a,1-a,b,1-b)<5)z$warnings<-list("SMALL_EXPECTED_COUNT")
    z
}
.sc_integer <- function(x,lo,hi,code="INVALID_PARAMETERS") {
    if(!.sc_is_real(x)||!is.finite(x)||x!=floor(x)||x<lo||x>hi) .sc_invalid(code)
    as.double(x)
}
.sc_beta_binomial <- function(k,n,prior_a=1,prior_b=1,alpha=.05) {
    n<-.sc_integer(n,0,100000,"INVALID_COUNTS"); k<-.sc_integer(k,0,n,"INVALID_COUNTS")
    pa<-.sc_real(prior_a);pb<-.sc_real(prior_b)
    if(pa<.1||pa>10000||pb<.1||pb>10000) .sc_invalid("INVALID_PARAMETERS")
    a<-pa+k;b<-pb+(n-k);concentration<-a+b;mean<-a/concentration
    lo<-stats::qbeta(alpha/2,a,b);hi<-stats::qbeta(alpha/2,a,b,lower.tail=FALSE)
    warnings<-list("CREDIBLE_INTERVAL_NOT_CONFIDENCE_INTERVAL")
    if(n==0)warnings<-c(warnings,list("PRIOR_ONLY"))
    list(estimate=.sc_estimate("posterior mean",mean,"proportion"),
        confidenceInterval=.sc_interval("probability",lo,hi,alpha,"equal-tailed Beta posterior"),
        alpha=alpha,assumptions=.sc_assumptions("independentBernoulli","constantProbability"),
        warnings=warnings,sampleSizes=list(A=.sc_sizes(n)),options=list(priorA=pa,priorB=pb),
        details=list(posteriorAlpha=a,posteriorBeta=b,posteriorVariance=mean*(1-mean)/(concentration+1),
                     predictiveSuccessProbability=mean))
}
.sc_rng <- function(seed) {
    # R's signed integer bit pattern 0x80000000 is NA. Split into two
    # unsigned 16-bit limbs and use explicit arithmetic shifts to preserve
    # the complete xorshift32 state, including this otherwise reserved state.
    lo <- seed %% 65536;hi <- floor(seed/65536)
    function(n) {
        a<-lo;b<-hi
        # x ^= x << 13
        lo <<- bitwXor(as.integer(a),as.integer((a*8192)%%65536))
        hi <<- bitwXor(as.integer(b),as.integer((b*8192+floor(a/8))%%65536))
        # x ^= x >> 17
        lo <<- bitwXor(as.integer(lo),as.integer(floor(hi/2)))
        # x ^= x << 5
        a<-lo;b<-hi
        lo <<- bitwXor(as.integer(a),as.integer((a*32)%%65536))
        hi <<- bitwXor(as.integer(b),as.integer((b*32+floor(a/2048))%%65536))
        floor(((hi*65536+lo)/4294967296)*n)+1L
    }
}
.sc_resample_options <- function(repetitions,seed,n) {
    reps <- .sc_integer(repetitions,100,20000);seed <- .sc_integer(seed,1,4294967295)
    if(reps*n>2000000) .sc_invalid("RESOURCE_LIMIT")
    list(reps=reps,seed=seed,rng=.sc_rng(seed))
}
.sc_resample_mean <- function(x) {
    # Neumaier compensation also retains small terms when large signed
    # values cancel. Match the reference browser arithmetic without global
    # RNG state or depending on the platform's long-double accumulator.
    total <- 0; correction <- 0
    for(v in x) {
        next_sum <- total+v
        correction <- correction+if(abs(total)>=abs(v)) (total-next_sum)+v else (v-next_sum)+total
        total <- next_sum
    }
    (total+correction)/length(x)
}
.sc_resample_quantile <- function(x,p) {
    i<-(length(x)-1)*p;lo<-floor(i)+1L
    if(lo==length(x))x[lo] else x[lo]+(x[lo+1L]-x[lo])*(i-floor(i))
}
.sc_bootstrap <- function(values,repetitions=2000,seed=12345,alpha=.05) {
    a<-.sc_array2(values,2L,100000L,1e150);n<-length(a);o<-.sc_resample_options(repetitions,seed,n)
    origin<-.sc_near_origin(a);shifted<-a-origin;center<-origin+.sc_resample_mean(shifted)
    draws<-numeric(o$reps)
    for(i in seq_len(o$reps)) {
        idx<-integer(n)
        for(j in seq_len(n))idx[j]<-o$rng(n)
        draws[i]<-.sc_resample_mean(shifted[idx])
    }
    deviation<-draws-.sc_resample_mean(draws);se<-.sc_sd(deviation,o$reps-1)
    draws<-sort(draws); warnings<-list("MONTE_CARLO_INTERVAL")
    if(min(a)==max(a))warnings<-c(warnings,list("DEGENERATE_BOOTSTRAP"))
    list(estimate=.sc_estimate("mean",center),
        confidenceInterval=.sc_interval("mean",origin+.sc_resample_quantile(draws,alpha/2),
                    origin+.sc_resample_quantile(draws,1-alpha/2),alpha,"percentile bootstrap"),
        alpha=alpha,assumptions=.sc_assumptions("independentUnits","representativeSample"),warnings=warnings,
        sampleSizes=list(A=.sc_sizes(n)),options=list(repetitions=o$reps,seed=o$seed),details=list(bootstrapSE=se))
}
.sc_permutation <- function(group_a,group_b,repetitions=2000,seed=12345,alpha=.05,alternative="two-sided") {
    a<-.sc_array2(group_a,2L,100000L,1e150);b<-.sc_array2(group_b,2L,100000L,1e150)
    na<-length(a);nb<-length(b);n<-na+nb;o<-.sc_resample_options(repetitions,seed,n)
    pooled<-c(a,b);origin<-.sc_near_origin(pooled);shifted<-pooled-origin
    ia<-seq_len(na);ib<-seq.int(na+1L,n)
    obs<-.sc_resample_mean(shifted[ia])-.sc_resample_mean(shifted[ib]);extreme<-0L
    for(rep in seq_len(o$reps)) {
        shuffle<-shifted
        for(i in seq.int(n,2L)) {j<-o$rng(i);tmp<-shuffle[i];shuffle[i]<-shuffle[j];shuffle[j]<-tmp}
        stat<-.sc_resample_mean(shuffle[ia])-.sc_resample_mean(shuffle[ib])
        tol<-1e-12*max(abs(obs),abs(stat))
        include<-switch(alternative,greater=stat>=obs-tol,less=stat<=obs+tol,"two-sided"=abs(stat)>=abs(obs)-tol)
        extreme<-extreme+as.integer(include)
    }
    .sc_inference("mean(A)-mean(B)",0,alternative,alpha,.sc_assumptions("exchangeability","independentUnits"),
        statistic=obs,pValue=(extreme+1)/(o$reps+1),estimate=.sc_estimate("mean(A)-mean(B)",obs),
        warnings=list("MONTE_CARLO_PVALUE"),sampleSizes=list(A=.sc_sizes(na),B=.sc_sizes(nb)),
        options=list(repetitions=o$reps,seed=o$seed,alternative=alternative),
        details=list(extremeCount=extreme,resolution=1/(o$reps+1)))
}
