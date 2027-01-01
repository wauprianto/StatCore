import numpy as np
import pytest
from scipy import optimize, special, stats
from statcore_labs.glm import poisson, probit

X = [[1, 0], [2, 1], [4, 0], [5, 2], [5, 1], [7, 3], [8, 1], [9, 0], [11, 4], [13, 4]]
Y_BINARY = [0, 1, 0, 1, 1, 0, 0, 1, 0, 1]
Y_COUNT = [0, 1, 3, 2, 4, 5, 2, 1, 7, 6]


@pytest.mark.parametrize(
    "method,y,link", [(probit, Y_BINARY, "probit"), (poisson, Y_COUNT, "poisson")]
)
def test_glm_reference(method, y, link):
    a = np.column_stack((np.ones(len(X)), X))
    y = np.array(y)

    def score(b):
        eta = a @ b
        if link == "probit":
            t = (2 * y - 1) * eta
            return a.T @ ((2 * y - 1) * np.exp(stats.norm.logpdf(t) - special.log_ndtr(t)))
        return a.T @ (y - np.exp(eta))

    def info(b):
        eta = a @ b
        if link == "probit":
            t = (2 * y - 1) * eta
            v = np.exp(stats.norm.logpdf(t) - special.log_ndtr(t))
            w = v * (v + t)
        else:
            w = np.exp(eta)
        return (a.T * w) @ a

    ref = optimize.root(score, np.zeros(3), jac=lambda b: -info(b), tol=1e-11)
    assert ref.success
    beta = ref.x
    eta = a @ beta
    if link == "probit":
        mu = special.ndtr(eta)
        ll = sum(special.log_ndtr((2 * y - 1) * eta))
        null = sum(y * np.log(y.mean()) + (1 - y) * np.log1p(-y.mean()))
        dev = -2 * ll
    else:
        mu = np.exp(eta)
        ll = sum(stats.poisson.logpmf(y, mu))
        null = sum(stats.poisson.logpmf(y, y.mean()))
        dev = 2 * sum(special.xlogy(y, y / mu) - (y - mu))
    se = np.sqrt(np.diag(np.linalg.inv(info(beta))))
    out = method(X, y)
    assert out["status"] == "ok"
    d = out["details"]
    assert d["fitted"] == pytest.approx(mu)
    assert d["residuals"] == pytest.approx(y - mu)
    assert d["logLikelihood"] == pytest.approx(ll)
    assert d["nullLogLikelihood"] == pytest.approx(null)
    assert d["deviance"] == pytest.approx(dev)
    assert d["aic"] == pytest.approx(6 - 2 * ll)
    assert d["bic"] == pytest.approx(3 * np.log(len(X)) - 2 * ll)
    assert out["statistic"] == pytest.approx(2 * (ll - null))
    assert out["pValue"] == pytest.approx(stats.chi2.sf(2 * (ll - null), 2))
    assert sum(d["leverage"]) == pytest.approx(3)
    for j, c in enumerate(d["coefficients"]):
        assert c["estimate"] == pytest.approx(beta[j])
        assert c["se"] == pytest.approx(se[j])
        assert c["pValue"] == pytest.approx(2 * stats.norm.sf(abs(beta[j] / se[j])))
        assert c["ciHigh"] == pytest.approx(beta[j] + stats.norm.isf(0.025) * se[j])
    if link == "poisson":
        assert d["dispersion"] == pytest.approx(sum((y - mu) ** 2 / mu) / (len(y) - 3))


def test_invalid_and_nonexistent_glm_fits():
    x = [[i] for i in range(8)]
    assert probit(x, [0] * 4 + [1] * 4)["error"]["code"] == "DEGENERATE_VARIANCE"
    assert probit(x, [0, 0, 0, 0, 0, 0, 0, 2])["error"]["code"] == "INVALID_PARAMETERS"
    assert poisson(x, [0] * 8)["error"]["code"] == "DEGENERATE_VARIANCE"
    assert poisson(x, [0, 1, 0.5, 2, 1, 2, 1, 2])["error"]["code"] == "INVALID_PARAMETERS"
    assert poisson(x, [0, 1, -1, 2, 1, 2, 1, 2])["error"]["code"] == "INVALID_PARAMETERS"
    assert poisson(x, [0, 1, 1, 2, 1, 2, 1, 1e10])["error"]["code"] == "INVALID_PARAMETERS"
    assert (
        poisson([[0], [0], [0], [0], [1], [1], [1], [1]], [0, 0, 0, 0, 1, 3, 2, 4])["error"][
            "code"
        ]
        == "DEGENERATE_VARIANCE"
    )


def test_overdispersion_and_original_units():
    y = [0, 12, 0, 1, 0, 20, 0, 3, 0, 30]
    out = poisson(X, y)
    assert "POISSON_OVERDISPERSION" in out["warnings"]
    scaled = [[10 + 2 * a, -5 + 3 * b] for a, b in X]
    fit = poisson(scaled, y)
    assert fit["details"]["fitted"] == pytest.approx(out["details"]["fitted"])
    assert fit["details"]["coefficients"][1]["estimate"] == pytest.approx(
        out["details"]["coefficients"][1]["estimate"] / 2
    )


def test_near_separation_and_large_count_stability():
    x = [[i] for i in range(-10, 11)]
    near = [0] * 10 + [1, 0] + [1] * 9
    fit = probit(x, near)
    assert fit["status"] == "ok"
    assert fit["details"]["coefficients"][1]["estimate"] == pytest.approx(0.7815638386327889)
    # Independent original-unit score root and stable log_ndtr.
    assert fit["details"]["devianceResiduals"][0] == pytest.approx(
        -1.5095717425332857e-08, rel=1e-8, abs=0
    )
    assert fit["details"]["devianceResiduals"][10] == pytest.approx(
        1.4530055145290581, rel=1e-8, abs=0
    )
    assert fit["details"]["devianceResiduals"][11] == pytest.approx(
        -1.4530055145290575, rel=1e-8, abs=0
    )
    assert fit["details"]["devianceResiduals"][-1] == pytest.approx(
        3.3600934645459555e-07, rel=1e-8, abs=0
    )
    quasi = probit([[0]] * 4 + [[1]] * 4, [0, 0, 0, 1, 1, 1, 1, 1])
    assert quasi["error"]["code"] == "DEGENERATE_VARIANCE"
    counts = [900_000_000 + i % 3 for i in range(21)]
    large = poisson(x, counts)
    assert large["status"] == "ok"
    assert 0 < large["details"]["deviance"] < 1e-6
