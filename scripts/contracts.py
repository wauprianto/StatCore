"""Regenerate checked-in language-neutral JSON contracts from the API."""

import inspect
import json
import re
from pathlib import Path

from statcore_labs.core import METHODS

root = Path(__file__).resolve().parents[1]
folder = root / "packages/contracts"


def save(path, data):
    (folder / path).write_text(
        json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def obj(**fields):
    return dict(
        type="object", properties=fields, required=list(fields), additionalProperties=False
    )


def opt(t):
    return {"anyOf": [t, {"type": "null"}]}


num = {"type": "number"}
string = {"type": "string"}
integer = {"type": "integer", "minimum": 0}
prob = {"type": "number", "exclusiveMinimum": 0, "exclusiveMaximum": 1}
vector = {"type": "array", "minItems": 1, "items": opt(num)}


def enum(*values):
    return {"enum": list(values)}


alt = enum("two-sided", "less", "greater")
types = {
    "group_a": vector,
    "group_b": vector,
    "values": vector,
    "groups": {
        "type": "array",
        "minItems": 2,
        "maxItems": 30,
        "items": {"type": "array", "minItems": 2, "items": num},
    },
    "y": {"type": "array", "minItems": 2, "items": num},
    "repetitions": {"type": "integer", "minimum": 100, "maximum": 20000},
    "seed": {"type": "integer", "minimum": 1, "maximum": 4294967295},
    "correction": enum("holm", "bonferroni", "bh", "benjamini-hochberg", "fdr_bh"),
    "prior_a": {"type": "number", "minimum": 0.1, "maximum": 10000},
    "prior_b": {"type": "number", "minimum": 0.1, "maximum": 10000},
    "alpha": prob,
    "alternative": alt,
    "nan_policy": enum("raise", "omit"),
    "family": enum("normal", "t", "chi2", "binomial"),
    "operation": enum("cdf", "pdf", "pmf", "sf", "logsf", "ppf"),
    "table": {
        "type": "array",
        "minItems": 2,
        "items": {"type": "array", "minItems": 2, "items": integer},
    },
    "p": dict(type="number", minimum=0, maximum=1),
    "power": dict(prob, exclusiveMinimum=0.5),
}
for key in ("df", "sd", "scale"):
    types[key] = dict(type="number", exclusiveMinimum=0)
for key in ("p_a", "p_b", "p0"):
    types[key] = prob
for key in ("k", "k_a", "k_b", "n", "n_a", "n_b"):
    types[key] = dict(integer, minimum=1 if key.startswith("n") else 0)
schema = "https://json-schema.org/draft/2020-12/schema"
variants = []
registry = {}
for name, func in sorted(METHODS.items()):
    params = inspect.signature(func).parameters
    fields = {key: types.get(key, num) for key in params}
    if name.startswith("regression.") or name == "diagnostics.vif":
        fields["x"] = {
            "type": "array",
            "minItems": 2,
            "items": {"type": "array", "minItems": 1, "items": num},
        }
    if name in {"rank.mannwhitney_exact", "rank.wilcoxon_exact"}:
        for key in ("group_a", "group_b"):
            fields[key] = {"type": "array", "minItems": 1, "maxItems": 64, "items": num}
    if name == "ci.median_exact":
        fields["values"] = {"type": "array", "minItems": 1, "maxItems": 1000, "items": num}
    if name == "ci.proportion_exact":
        fields["n"] = dict(integer, minimum=1, maximum=100000)
    if name == "regression.probit":
        fields["y"] = {
            "type": "array",
            "minItems": 2,
            "maxItems": 5000,
            "items": {"enum": [0, 1]},
        }
    if name == "regression.poisson":
        fields["y"] = {
            "type": "array",
            "minItems": 2,
            "maxItems": 5000,
            "items": dict(integer, maximum=1000000000),
        }
    if name in {"regression.probit", "regression.poisson"}:
        fields["x"]["maxItems"] = 5000
        fields["x"]["items"]["maxItems"] = 20
    if name in {"diagnostics.normality", "diagnostics.outliers"}:
        fields["values"] = {"type": "array", "minItems": 1, "items": num}
    if name == "bayes.beta_binomial":
        fields["n"] = dict(integer, maximum=100000)
    body = obj(**fields)
    body["required"] = [
        key for key, par in params.items() if par.default == inspect.Parameter.empty
    ]
    registry[name] = dict(
        python=func.__module__ + "." + func.__name__,
        typescript=True,
        required=body["required"],
        parameters=list(params),
        defaults={
            k: v.default for k, v in params.items() if v.default is not inspect.Parameter.empty
        },
    )
    if name == "distribution":
        registry[name]["typescriptOperations"] = {
            "normal": ["cdf", "sf", "pdf", "ppf"],
            "t": ["cdf", "sf", "pdf", "ppf"],
            "chi2": ["cdf", "sf"],
        }
    variants.append(obj(method={"const": name}, params=body))
save("methods.json", registry)
save("schemas/input-v1.json", {"$schema": schema, "oneOf": variants})
codes = set()
for file in (root / "packages/python/src/statcore_labs").glob("*.py"):
    codes.update(re.findall(r'"([A-Z][A-Z_]{5,})"', file.read_text(encoding="utf-8")))
codes = {
    c
    for c in codes
    if c.startswith(
        (
            "INVALID_",
            "INPUT_",
            "NONFINITE_",
            "LENGTH_",
            "RESOURCE_",
            "DEGENERATE_",
            "UNSUPPORTED_",
            "INSUFFICIENT_",
            "NEAR_",
            "DUPLICATE_",
        )
    )
}
save("error-codes.json", sorted(codes))
result = obj(
    schemaVersion={"const": "1.0"},
    method=string,
    status=enum("ok", "invalid", "unsupported"),
    statistic=opt(num),
    df=opt(num),
    pValue=opt(dict(type="number", minimum=0, maximum=1)),
    alpha=opt(prob),
    decision=enum("reject", "fail_to_reject", "not_applicable"),
    hypothesis=opt(obj(H0=string, H1=string, alternative=alt)),
    estimate=opt(obj(estimand=string, value=num, unit=string)),
    confidenceInterval=opt(
        obj(
            estimand=string,
            low=opt(num),
            high=opt(num),
            level=prob,
            method=string,
            bound=enum("upper", "lower", "both"),
        )
    ),
    effectSize=opt(obj(name=string, value=num, definition=string)),
    sampleSizes=dict(
        type="object",
        additionalProperties=obj(original=integer, included=integer, omitted=integer),
    ),
    assumptions=dict(
        type="object",
        additionalProperties=enum("supported", "violated", "unknown", "not_applicable"),
    ),
    warnings=dict(type="array", items=string),
    details={"type": "object"},
    options={"type": "object"},
    error=opt(obj(code=enum(*sorted(codes)), message=string)),
    provenance={
        "oneOf": [
            obj(sdk=string, numpy=string, scipy=string, reference=string),
            obj(sdk=string, runtime={"const": "typescript"}, reference=string),
            obj(
                sdk=string,
                runtime={"const": "r"},
                rVersion=string,
                contractSdk=string,
                reference=string,
            ),
        ]
    },
)
result["$schema"] = schema
result["if"] = {"properties": {"status": {"const": "ok"}}}
result["then"] = {"properties": {"error": {"type": "null"}, "method": enum(*sorted(METHODS))}}
result["else"] = {"properties": {"error": {"type": "object"}}}
save("schemas/result-v1.json", result)
