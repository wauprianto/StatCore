import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  createAdapter,
  runRequest,
  analyze,
  methods,
} from "@wauprianto/statcore";

test("request envelopes are strict data only", () => {
  for (const r of [
    null,
    {},
    { method: "describe", params: [] },
    { method: "describe", params: { method: "describe" } },
    { method: ["describe"], params: {} },
    { method: "describe", params: {}, extra: 1 },
  ])
    assert.equal(runRequest(r).error.code, "INVALID_INPUT_OR_RANGE");
  assert.equal(
    runRequest({ method: "__proto__", params: {} }).status,
    "unsupported",
  );
  for (const method of methods)
    assert.equal(
      runRequest({ method, params: {} }).error.code,
      "INVALID_INPUT_OR_RANGE",
    );
});
test("explicit adapters leave the built-in registry unchanged", () => {
  const input = Object.freeze([{ v: 2 }, { v: 4 }]);
  const convert = createAdapter((rows) => ({
    method: "describe",
    params: { values: rows.map((x) => x.v) },
  }));
  assert.deepEqual(convert(input), analyze("describe", { values: [2, 4] }));
  assert.throws(() => createAdapter("remote"), TypeError);
  assert.throws(
    () =>
      createAdapter(() => {
        throw Error("invalid input");
      })(input),
    /invalid input/,
  );
  assert.ok(Object.isFrozen(methods));
});
test("replay the same request file as the CLI", () => {
  const request = JSON.parse(readFileSync("examples/request.json", "utf8"));
  assert.ok(Math.abs(runRequest(request).pValue - 0.03376928288476102) < 1e-12);
});
