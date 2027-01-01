# @wauprianto/statcore · 1.2.1

A local ESM statistical engine with TypeScript declarations and no runtime dependencies. Target a supported Node LTS runtime (Node 22.12+ in 22.x or Node 24.11+ in 24.x) or a modern ES2022 browser with a bundler. StatCore 1.2.1 is a numerical reliability patch preserving 39 registered statistical methods, including exact inference and generalized linear models. Confirm [the npm version](https://www.npmjs.com/package/@wauprianto/statcore) is available before running `npm install @wauprianto/statcore@1.2.1`. Otherwise install the verified tarball from the matching [GitHub Release](https://github.com/wauprianto/StatCore/releases) or build the SDK from the reviewed source checkout with `npm ci`, `npm run sdk` and `npm pack --workspace @wauprianto/statcore`.

```ts
import { analyze, describe, tTestIndependent } from "@wauprianto/statcore";

const result = tTestIndependent({
  groupA: [81, 85, 90, 87, 92],
  groupB: [76, 79, 83, 80, 85],
});
console.log(result.pValue); // about 0.03377
console.log(describe([1, null, 3], "omit").details.mean); // 2
const tail = analyze("distribution", { family: "normal", operation: "sf", x: 2 });
console.log(tail.estimate?.value);
```

Check `result.status` before using numeric fields. Invalid inputs yield a structured error. Use `methods` for supported IDs. The generic API accepts snake_case parameters. Independent samples use Welch by default. Set `equalVar: true` for the pooled model only when justified.

[Method matrix, assumptions and validation limits](https://github.com/wauprianto/StatCore/blob/main/docs/studio.md) · MIT


Advanced methods share the Python result contract. See [method limitations and examples](https://github.com/wauprianto/StatCore/blob/main/docs/advanced.md). Computation runs in the caller’s process.

Use `AnalysisRequest` to type a method and its exact argument names. Numeric constraints are checked when you call `runRequest`. See the [typed adapter example](https://github.com/wauprianto/StatCore/blob/main/examples/adapter.ts).
