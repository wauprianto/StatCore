import { analyze, type Result, type Params } from "./index.js";
import type { AnalysisRequest } from "./inputs.js";

function record(x: unknown): x is Params {
  return (
    x !== null &&
    typeof x === "object" &&
    !Array.isArray(x) &&
    (Object.getPrototypeOf(x) === Object.prototype ||
      Object.getPrototypeOf(x) === null)
  );
}

/** Replay a decoded JSON request. All computations go through the built-in registry. */
export function runRequest(request: unknown): Result {
  if (
    record(request) &&
    Object.keys(request).length === 2 &&
    Object.hasOwn(request, "method") &&
    Object.hasOwn(request, "params") &&
    typeof request.method === "string" &&
    record(request.params) &&
    !Object.hasOwn(request.params, "method")
  ) {
    return analyze(request.method, request.params);
  }
  return {
    ...analyze("unknown", {}),
    status: "invalid",
    error: {
      code: "INVALID_INPUT_OR_RANGE",
      message: "invalid input or range",
    },
  };
}

/** Explicit local extension point. A converter can select a method without registering code globally. */
export function createAdapter<T>(
  prepare: (data: T) => AnalysisRequest,
): (data: T) => Result {
  if (typeof prepare !== "function")
    throw new TypeError("Expected a local callable");
  return (data) => runRequest(prepare(data));
}
