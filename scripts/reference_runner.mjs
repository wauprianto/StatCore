import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  analyze,
  createAdapter,
  describe,
  methods,
  runRequest,
  tTestIndependent,
} from "@wauprianto/statcore";

const replay = createAdapter((request) => request);
const requests = JSON.parse(readFileSync(0, "utf8"));
const results = requests.map((request) => {
  const { method, params } = request;
  const result = runRequest(request);
  assert.deepEqual(analyze(method, params), result);
  assert.deepEqual(replay(request), result);
  return result;
});
const values = [1, null, 3];
assert.deepEqual(
  describe(values, "omit"),
  analyze("describe", {
    values,
    nan_policy: "omit",
  }),
);
const groupA = [3, 5, 11],
  groupB = [2, 8, 7, 1];
for (const equalVar of [true, false]) {
  assert.deepEqual(
    tTestIndependent({ groupA, groupB, equalVar }),
    analyze(equalVar ? "ttest.pooled" : "ttest.welch", {
      group_a: groupA,
      group_b: groupB,
    }),
  );
}
const invalidFlag = tTestIndependent({ groupA, groupB, equalVar: "false" });
console.log(JSON.stringify({ methods, results, invalidFlag }));
