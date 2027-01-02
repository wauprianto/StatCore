# Bounded, centered and scaled regression. The original-unit coefficient
# transformation and model diagnostics follow the StatCore 1.2.3 contract.
.sc_model_design <- function(x,y) {
    if(is.matrix(x)) x <- lapply(seq_len(nrow(x)),function(i)x[i,])
    if(!is.list(x)||!length(x)||!is.null(names(x))||
       (!is.list(y)&&!is.numeric(y))||!is.null(dim(y))||is.object(y)) .sc_invalid("INVALID_SHAPE")
    row_ok <- function(row) (is.list(row)||is.numeric(row))&&is.null(dim(row))&&!is.object(row)
    if(!row_ok(x[[1]])||!length(x[[1]])) .sc_invalid("INVALID_SHAPE")
    n <- length(x); p <- length(x[[1]])
    if(n>5000L||p>20L) .sc_invalid("RESOURCE_LIMIT")
    if(any(!vapply(x,row_ok,logical(1)))||any(lengths(x)!=p)||
       (is.list(y)&&any(vapply(y,function(v)is.list(v)||length(v)>1,logical(1))))) .sc_invalid("INVALID_SHAPE")
    if(n!=length(y)) .sc_invalid("LENGTH_MISMATCH")
    if(n<=p+1L) .sc_invalid("INSUFFICIENT_SAMPLE")
    a <- do.call(rbind,lapply(x,.sc_array2,minimum=1L,magnitude=1e100))
    b <- .sc_array2(y,minimum=1L,magnitude=1e100)
    means <- colMeans(a); centered <- sweep(a,2L,means,"-"); scales <- sqrt(colMeans(centered^2))
    if(any(scales==0)) .sc_invalid("DEGENERATE_VARIANCE")
    if(any(scales<1e-13*abs(means))) .sc_invalid("NEAR_CONSTANT")
    design <- cbind(1,sweep(centered,2L,scales,"/"))
    transform <- diag(c(1,1/scales)); transform[1L,-1L] <- -means/scales
    .sc_finite(list(design,transform))
    list(a=design,y=b,transform=transform,n=n,k=p+1L)
}
.sc_model_qr <- function(a,q=TRUE) {
    # Zero tolerance retains original column order in LINPACK QR; assess
    # the actual unpivoted diagonal ourselves using the reference threshold.
    z <- qr(a,LAPACK=FALSE,tol=0)
    r <- qr.R(z); d <- abs(diag(r))
    if(any(!is.finite(d))||min(d)<=1e-10*max(d)||any(z$pivot!=seq_len(ncol(a)))) .sc_invalid("DEGENERATE_VARIANCE")
    list(r=r,q=if(q) qr.Q(z) else NULL)
}
.sc_model_coeff <- function(coef,se,alpha,df=NULL) {
    if(any(se<=0)) .sc_invalid("DEGENERATE_VARIANCE")
    crit <- if(is.null(df)) stats::qnorm(alpha/2,lower.tail=FALSE) else stats::qt(alpha/2,df,lower.tail=FALSE)
    lapply(seq_along(coef),function(j) {
        z <- coef[j]/se[j]
        p <- 2*if(is.null(df))stats::pnorm(abs(z),lower.tail=FALSE) else stats::pt(abs(z),df,lower.tail=FALSE)
        list(term=if(j==1L)"intercept" else paste0("x",j-1L),estimate=coef[j],se=se[j],statistic=z,pValue=p,
             ciLow=coef[j]-crit*se[j],ciHigh=coef[j]+crit*se[j])
    })
}
.sc_model_inference <- function(statistic,p,df,alpha) list(statistic=statistic,pValue=p,df=df,alpha=alpha,
    hypothesis=list(H0="all predictor coefficients = 0",H1=paste("at least one predictor coefficient",intToUtf8(8800L),"0"),alternative="greater"))
.sc_ols <- function(x,y,alpha,hc3=FALSE) {
    des <- .sc_model_design(x,y); a <- des$a; y <- des$y; tr <- des$transform; n <- des$n; k <- des$k; df <- n-k
    avg <- mean(y); yc <- y-avg; sst <- sum(yc^2)
    if(sst==0) .sc_invalid("DEGENERATE_VARIANCE")
    if(sqrt(sst/n)<1e-13*abs(avg)) .sc_invalid("NEAR_CONSTANT")
    qr <- .sc_model_qr(a); q <- qr$q; r <- qr$r
    gamma <- as.vector(backsolve(r,crossprod(q,yc))); predicted <- as.vector(a%*%gamma); residual <- yc-predicted
    sse <- sum(residual^2)
    if(sse<=sst*1e-24) .sc_invalid("DEGENERATE_VARIANCE")
    mse <- sse/df; fitted <- avg+predicted; coef <- as.vector(tr%*%gamma); coef[1] <- coef[1]+avg
    inv <- backsolve(r,diag(k)); h <- pmin(1,pmax(0,rowSums(q^2)))
    warnings <- list()
    if(hc3) {
        if(any(1-h<=1e-12)) .sc_invalid("DEGENERATE_VARIANCE")
        factor <- inv%*%t(q*(residual/(1-h))); sc <- max(abs(factor))
        if(sc==0||!is.finite(sc)) .sc_invalid("DEGENERATE_VARIANCE")
        .sc_model_qr(t(factor/sc),FALSE)
        se <- sqrt(rowSums((tr%*%factor)^2))
        robust <- .sc_model_qr(t(factor[-1L,,drop=FALSE]/sc),FALSE)$r
        z <- forwardsolve(t(robust),gamma[-1L]/sc)
        f <- sum(z^2)/(k-1L)
        warnings <- list("HC3_NOT_CLUSTER_ROBUST")
        if(n<50||df<20)warnings <- c(warnings,list("HC3_SMALL_SAMPLE_APPROXIMATION"))
        if(max(h)>.5)warnings <- c(warnings,list("HC3_HIGH_LEVERAGE"))
        assumptions <- .sc_assumptions("independentErrors","linearMean","largeSampleApproximation")
        options <- list(intercept=TRUE,standardErrors="HC3",coefficientInference="t",modelInference="Wald F")
    } else {
        se <- sqrt(mse*rowSums((tr%*%inv)^2)); f <- (max(0,sst-sse)/(k-1))/mse
        assumptions <- .sc_assumptions("independentErrors","linearMean","homoskedasticErrors","normalErrors")
        options <- list(intercept=TRUE,standardErrors="classical")
    }
    rem <- 1-h
    std <- lapply(seq_len(n),function(i)if(rem[i]>1e-12)residual[i]/sqrt(mse*rem[i]) else NULL)
    cooks <- lapply(seq_len(n),function(i)if(rem[i]>1e-12)residual[i]^2*h[i]/(k*mse*rem[i]^2) else NULL)
    if(any(rem<=1e-12))warnings <- c(warnings,list("HIGH_LEVERAGE_DIAGNOSTIC_UNDEFINED"))
    r2 <- max(0,min(1,1-sse/sst))
    c(.sc_model_inference(f,stats::pf(f,k-1,df,lower.tail=FALSE),df,alpha),
      list(estimate=.sc_estimate("R squared",r2,"proportion"),sampleSizes=list(A=.sc_sizes(n)),
           assumptions=assumptions,options=options,warnings=warnings,
           details=list(modelDf=k-1,residualDf=df,coefficients=.sc_model_coeff(coef,se,alpha,df),
                adjustedR2=1-(1-r2)*(n-1)/df,sse=sse,sst=sst,rmse=sqrt(sse/n),residualStandardError=sqrt(mse),
                fitted=.sc_array(fitted),residuals=.sc_array(residual),leverage=.sc_array(h),
                standardizedResiduals=std,cooksDistance=cooks,varianceInflationFactors=.sc_array(n*rowSums(inv^2)[-1L]),
                durbinWatson=sum(diff(residual)^2)/sse)))
}
.sc_linear <- function(x,y,alpha=.05) .sc_ols(x,y,alpha)
.sc_linear_hc3 <- function(x,y,alpha=.05) .sc_ols(x,y,alpha,TRUE)

.sc_logit_values <- function(a,y,b) {
    z <- as.vector(a%*%b); t <- exp(-abs(z)); p <- ifelse(z>=0,1/(1+t),t/(1+t))
    w <- t/(1+t)^2
    residual <- ifelse(y==1,ifelse(z>=0,t/(1+t),1/(1+t)),-p)
    s <- (1-2*y)*z
    list(z=z,p=p,w=w,res=residual,ll=-sum(pmax(s,0)+log1p(t)))
}
.sc_logistic <- function(x,y,alpha=.05) {
    des <- .sc_model_design(x,y); a <- des$a; y <- des$y; tr <- des$transform; n <- des$n; k <- des$k
    if(any(!y%in%c(0,1))) .sc_invalid("INVALID_PARAMETERS")
    rate <- mean(y); if(rate==0||rate==1) .sc_invalid("DEGENERATE_VARIANCE")
    .sc_model_qr(a,FALSE)
    beta <- c(log(rate/(1-rate)),rep(0,k-1L)); converged <- FALSE
    for(it in seq_len(100)) {
        fit <- .sc_logit_values(a,y,beta)
        r <- .sc_model_qr(a*sqrt(fit$w),FALSE)$r
        step <- as.vector(backsolve(r,forwardsolve(t(r),crossprod(a,fit$res))))
        if(max(abs(step))<=1e-8) {converged <- TRUE;break}
        accepted <- FALSE
        for(j in 0:24) {
            c <- beta+step*.5^j
            if(max(abs(c))>30) next
            trial <- .sc_logit_values(a,y,c)
            if(trial$ll>=fit$ll-1e-12*max(1,n)) {beta<-c;accepted<-TRUE;break}
        }
        if(!accepted)break
    }
    if(!converged) .sc_invalid("DEGENERATE_VARIANCE")
    fit <- .sc_logit_values(a,y,beta); qr <- .sc_model_qr(a*sqrt(fit$w)); q<-qr$q;r<-qr$r
    coef <- as.vector(tr%*%beta); se <- sqrt(rowSums((tr%*%backsolve(r,diag(k)))^2))
    null_ll <- n*(rate*log(rate)+(1-rate)*log1p(-rate))
    lr <- max(0,2*(fit$ll-null_ll)); r2 <- max(0,1-fit$ll/null_ll)
    s <- (1-2*y)*fit$z; dr <- sign(fit$res)*sqrt(2*(pmax(s,0)+log1p(exp(-abs(fit$z)))))
    h <- pmin(1,pmax(0,rowSums(q^2))); warnings <- if(min(sum(y),n-sum(y))<10*k)list("LOW_EVENTS_PER_PARAMETER") else list()
    c(.sc_model_inference(lr,stats::pchisq(lr,k-1,lower.tail=FALSE),k-1,alpha),
      list(estimate=.sc_estimate("McFadden R squared",r2,"proportion"),sampleSizes=list(A=.sc_sizes(n)),
           assumptions=list(independentUnits="unknown",linearLogit="unknown",binaryResponse="supported",largeSampleApproximation="unknown"),
           options=list(intercept=TRUE,standardErrors="Wald"),warnings=warnings,
           details=list(converged=TRUE,modelDf=k-1,coefficients=.sc_model_coeff(coef,se,alpha),
                logLikelihood=fit$ll,nullLogLikelihood=null_ll,deviance=-2*fit$ll,nullDeviance=-2*null_ll,
                aic=2*k-2*fit$ll,bic=k*log(n)-2*fit$ll,brierScore=sum(fit$res^2)/n,
                fitted=.sc_array(fit$p),residuals=.sc_array(fit$res),pearsonResiduals=.sc_array(fit$res/sqrt(fit$w)),
                devianceResiduals=.sc_array(dr),leverage=.sc_array(h))))
}
.sc_poisson_sat <- function(y) {
    if(y==0)return(0)
    if(y<20)return(y*log(y)-y-sum(log(seq_len(y))))
    z <- 1/y
    -.5*log(2*pi*y)-z*(1/12-z*z*(1/360-z*z*(1/1260-z*z/1680)))
}
.sc_poisson_loss <- function(y,mu) {
    if(y==0)return(mu)
    t <- (y-mu)/mu
    if(abs(t)<1e-4)return(mu*t*t*(.5+t*(-1/6+t*(1/12+t*(-1/20+t/30)))))
    max(0,y*log(y/mu)-y+mu)
}
.sc_glm_values <- function(a,y,b,probit) {
    z <- as.vector(a%*%b)
    if(max(abs(z))>30) .sc_invalid("DEGENERATE_VARIANCE")
    if(probit) {
        sign <- 2*y-1;t <- sign*z
        loss <- -stats::pnorm(t,log.p=TRUE); pdf <- exp(-z*z/2)/sqrt(2*pi)
        mills <- exp(-t*t/2-.5*log(2*pi)+loss);w <- mills*(mills+t)
        mu <- stats::pnorm(z);sf <- stats::pnorm(-z);res <- ifelse(y==1,sf,-mu)
        var <- mu*sf;expected <- pdf^2/var;score <- sign*mills
    } else {
        mu <- exp(z);res <- y-mu;loss <- mapply(.sc_poisson_loss,y,mu,USE.NAMES=FALSE)
        w <- var <- expected <- mu;score <- res
    }
    list(mu=mu,res=res,w=w,var=var,expected=expected,score=score,loss=loss)
}
.sc_glm <- function(x,y,alpha,probit) {
    des <- .sc_model_design(x,y);a<-des$a;y<-des$y;tr<-des$transform;n<-des$n;k<-des$k
    if(probit) {if(any(!y%in%c(0,1))) .sc_invalid("INVALID_PARAMETERS")}
    else if(any(y<0|y>1e9|y!=floor(y))) .sc_invalid("INVALID_PARAMETERS")
    rate<-mean(y);if(rate==0||(probit&&rate==1)) .sc_invalid("DEGENERATE_VARIANCE")
    .sc_model_qr(a,FALSE)
    null <- c(if(probit)stats::qnorm(rate) else log(rate),rep(0,k-1L));b<-null;converged<-FALSE
    for(it in seq_len(100)) {
        fit <- .sc_glm_values(a,y,b,probit);loss<-sum(fit$loss)
        r <- .sc_model_qr(a*sqrt(fit$w),FALSE)$r
        step <- as.vector(backsolve(r,forwardsolve(t(r),crossprod(a,fit$score))))
        if(max(abs(step))<=1e-8) {converged<-TRUE;break}
        accepted<-FALSE
        for(j in 0:24) {
            c <- b+step*.5^j
            if(max(abs(c))>30)next
            next_fit<-tryCatch(.sc_glm_values(a,y,c,probit),statcore_error=function(e)NULL)
            if(!is.null(next_fit)&&sum(next_fit$loss)<=loss+1e-12*max(1,n)) {b<-c;accepted<-TRUE;break}
        }
        if(!accepted) .sc_invalid("DEGENERATE_VARIANCE")
    }
    if(!converged) .sc_invalid("DEGENERATE_VARIANCE")
    fit <- .sc_glm_values(a,y,b,probit)
    r <- .sc_model_qr(a*sqrt(fit$w),FALSE)$r
    q <- .sc_model_qr(a*sqrt(fit$expected))$q
    se<-sqrt(rowSums((tr%*%backsolve(r,diag(k)))^2))
    null_loss<-sum(.sc_glm_values(a,y,null,probit)$loss);loss<-sum(fit$loss)
    sat <- if(probit)0 else sum(vapply(y,.sc_poisson_sat,numeric(1)))
    ll<-sat-loss;null_ll<-sat-null_loss;lr<-max(0,2*(null_loss-loss))
    pearson<-fit$res/sqrt(fit$var);phi<-sum(pearson^2)/(n-k);warnings<-list()
    if(probit&&min(sum(y),n-sum(y))<10*k)warnings<-list("LOW_EVENTS_PER_PARAMETER")
    if(!probit&&phi>1.5)warnings<-list("POISSON_OVERDISPERSION")
    details <- list(converged=TRUE,modelDf=k-1,residualDf=n-k,
        coefficients=.sc_model_coeff(as.vector(tr%*%b),se,alpha),
        logLikelihood=ll,nullLogLikelihood=null_ll,deviance=2*loss,nullDeviance=2*null_loss,
        aic=2*k-2*ll,bic=k*log(n)-2*ll,fitted=.sc_array(fit$mu),residuals=.sc_array(fit$res),
        pearsonResiduals=.sc_array(pearson),devianceResiduals=.sc_array(sign(fit$res)*sqrt(2*fit$loss)),
        leverage=.sc_array(pmin(1,pmax(0,rowSums(q^2)))))
    assumptions<-list(independentUnits="unknown",largeSampleApproximation="unknown")
    if(probit) {
        details$brierScore<-sum(fit$res^2)/n
        assumptions<-c(assumptions,list(linearProbit="unknown",binaryResponse="supported"))
    } else {
        details<-c(details,list(pearsonChiSquared=sum(pearson^2),dispersion=phi,rmse=sqrt(sum(fit$res^2)/n)))
        assumptions<-c(assumptions,list(linearLogMean="unknown",countResponse="supported",equidispersion="unknown"))
    }
    c(.sc_model_inference(lr,stats::pchisq(lr,k-1,lower.tail=FALSE),k-1,alpha),
      list(estimate=.sc_estimate("McFadden R squared",max(0,1-ll/null_ll),"proportion"),
           sampleSizes=list(A=.sc_sizes(n)),assumptions=assumptions,
           options=list(intercept=TRUE,standardErrors="Wald",information=if(probit)"observed" else "expected"),
           warnings=warnings,details=details))
}
.sc_probit <- function(x,y,alpha=.05) .sc_glm(x,y,alpha,TRUE)
.sc_poisson <- function(x,y,alpha=.05) .sc_glm(x,y,alpha,FALSE)
