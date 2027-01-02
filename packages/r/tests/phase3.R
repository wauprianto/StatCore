library(statcorelabs)
near <- function(x,y,tol=1e-8) stopifnot(isTRUE(all.equal(x,y,tolerance=tol,check.attributes=FALSE)))
ok <- function(method,...) {
    z <- statcore_analyze(method,...)
    stopifnot(identical(z$status,"ok"),identical(z$provenance$sdk,"0.3.0"))
    z
}
invalid <- function(method,code,...) {
    z <- statcore_analyze(method,...)
    stopifnot(identical(z$status,"invalid"),identical(z$error$code,code))
}
# Deterministic independent reference in original model units.
x <- cbind(seq_len(40)/10,rep(c(-2,-1,0,2,1),8))
a <- cbind(1,x)
y <- 1+2*x[,1]-.5*x[,2]+rep(c(-.2,.3,-.5,.4,.2,-.1,0,.3),5)
z <- ok("regression.linear",x=x,y=y)
ref <- stats::lm(y~x)
coef <- function(z,key) vapply(z$details$coefficients,function(row)row[[key]],numeric(1))
near(coef(z,"estimate"),stats::coef(ref));near(coef(z,"se"),sqrt(diag(stats::vcov(ref))))
near(z$statistic,summary(ref)$fstatistic[1])
near(unlist(z$details$fitted),stats::fitted(ref));near(unlist(z$details$leverage),stats::hatvalues(ref))
near(unlist(z$details$cooksDistance),stats::cooks.distance(ref))
z <- ok("regression.linear_hc3",x=x,y=y)
bread <- solve(crossprod(a));e <- stats::residuals(ref);h <- stats::hatvalues(ref)
cov <- bread%*%crossprod(a*(e/(1-h)))%*%bread
near(coef(z,"estimate"),stats::coef(ref));near(coef(z,"se"),sqrt(diag(cov)))
beta <- stats::coef(ref)[-1]; f <- as.numeric(crossprod(beta,solve(cov[-1,-1],beta)))/length(beta)
near(z$statistic,f);near(z$pValue,stats::pf(f,2,37,lower.tail=FALSE))
# Independent base R GLM plus observed probit information in original units.
b <- rep(c(0,1,0,0,1,1,1,0,1,0),4)
for(method in c("regression.logistic","regression.probit","regression.poisson")) {
    response <- if(method=="regression.poisson")rep(c(0,1,3,2,7,1,2,0,5,3),4) else b
    family <- switch(method,"regression.logistic"=stats::binomial("logit"),
        "regression.probit"=stats::binomial("probit"),"regression.poisson"=stats::poisson())
    fit <- stats::glm(response~x,family=family,control=stats::glm.control(epsilon=1e-12,maxit=100))
    z <- ok(method,x=x,y=response)
    near(coef(z,"estimate"),stats::coef(fit),1e-6);near(unlist(z$details$fitted),stats::fitted(fit),1e-6)
    near(z$details$logLikelihood,as.numeric(stats::logLik(fit)),1e-8)
    near(z$details$aic,stats::AIC(fit),1e-8)
    if(method=="regression.probit") {
        eta <- stats::predict(fit); t <- (2*response-1)*eta
        mills <- exp(stats::dnorm(t,log=TRUE)-stats::pnorm(t,log.p=TRUE))
        observed <- crossprod(a*sqrt(mills*(mills+t)))
        near(coef(z,"se"),sqrt(diag(solve(observed))),1e-6)
    } else near(coef(z,"se"),sqrt(diag(stats::vcov(fit))),1e-6)
}
invalid("regression.linear","DEGENERATE_VARIANCE",x=matrix(1:8,ncol=1),y=2*(1:8))
invalid("regression.linear_hc3","DEGENERATE_VARIANCE",x=matrix(c(0,0,0,0,1),ncol=1),y=c(1,2,3,4,8))
for(method in c("regression.logistic","regression.probit")) {
    invalid(method,"DEGENERATE_VARIANCE",x=matrix(1:8,ncol=1),y=c(rep(0,4),rep(1,4)))
    invalid(method,"INVALID_PARAMETERS",x=matrix(1:8,ncol=1),y=c(0,1,0,1,0,1,0,2))
}
invalid("regression.poisson","INVALID_PARAMETERS",x=matrix(1:8,ncol=1),y=c(0,1,0,1,0,1,0,-1))
invalid("regression.poisson","DEGENERATE_VARIANCE",x=matrix(1:8,ncol=1),y=rep(0,8))
invalid("regression.linear","NEAR_CONSTANT",x=matrix(1e16+2*(1:8),ncol=1),y=rep(c(1,2),4))
z <- ok("power.means",delta=.5,sd=1)
near(z$estimate$value,ceiling(2*((stats::qnorm(.975)+stats::qnorm(.8))/.5)^2))
z <- ok("power.proportions",p_a=.4,p_b=.6)
near(z$estimate$value,ceiling(((stats::qnorm(.975)*sqrt(.5)+stats::qnorm(.8)*sqrt(.48))/.2)^2))
invalid("power.means","INVALID_DIRECTION",delta=.5,sd=1,alternative="less")
for(k in c(0,3,9)) {
    z <- ok("bayes.beta_binomial",k=k,n=9,prior_a=.5,prior_b=1.5)
    near(z$estimate$value,(k+.5)/11)
    near(c(z$confidenceInterval$low,z$confidenceInterval$high),stats::qbeta(c(.025,.975),k+.5,10.5-k))
}
stopifnot("PRIOR_ONLY" %in% unlist(ok("bayes.beta_binomial",k=0,n=0)$warnings))
# Frozen cross-language generator examples include the sign bit and largest
# valid unsigned state, plus translation invariance and repeatability.
z <- ok("bootstrap.mean",values=c(1,2,4,8),repetitions=117,seed=4294967295)
near(z$confidenceInterval$low,1.725);near(z$confidenceInterval$high,6.55)
near(z$details$bootstrapSE,1.3054987258044044)
p <- ok("permutation.mean",group_a=c(1,3,7),group_b=c(2,4,8),repetitions=117,seed=2147483648)
stopifnot(p$details$extremeCount==79);near(p$pValue,80/118)
a <- c(0,2,4);b <- c(4,6,8,10)
p <- ok("permutation.mean",group_a=a,group_b=b,repetitions=100,seed=4294967295)
p2 <- ok("permutation.mean",group_a=a+1e16,group_b=b+1e16,repetitions=100,seed=4294967295)
near(p$pValue,p2$pValue);near(p$statistic,p2$statistic)
stopifnot(identical(statcore_to_json(p),statcore_to_json(ok("permutation.mean",group_a=a,group_b=b,repetitions=100,seed=4294967295))))
stopifnot("DEGENERATE_BOOTSTRAP" %in% unlist(ok("bootstrap.mean",values=rep(2,10),repetitions=100)$warnings))
near(ok("bootstrap.mean",values=c(1e150,1,-1e150),repetitions=100,seed=2147483648)$estimate$value,1/3)
invalid("bootstrap.mean","INVALID_PARAMETERS",values=c(1,2),seed=0)
invalid("bootstrap.mean","RESOURCE_LIMIT",values=1:101,repetitions=20000)
invalid("bayes.beta_binomial","INVALID_COUNTS",k=1,n=0)
stopifnot(length(statcore_methods())==39L)
cat("Native R SDK phase 3: 10 additional methods; independent model, power, posterior and seeded resampling checks passed.\n")
