// Node 24 loads the pure TypeScript catalog directly. Only synthetic parameters reach CI.
import {
  catalog,
  initial,
  parameters,
} from "../apps/playground/src/catalog.ts";
import { runRequest } from "@wauprianto/statcore";
import assert from "node:assert/strict";
const cases = Object.keys(catalog).map((method) => {
  const params = parameters(method, initial(method));
  assert.equal(runRequest({ method, params }).status, "ok", method);
  return [method, params];
});
console.log(JSON.stringify(cases));
