# @wauprianto/statcore · 1.2.1

A local ESM statistical engine with TypeScript declarations and no runtime dependencies. Target a supported Node LTS runtime (Node 22.12+ in 22.x or Node 24.11+ in 24.x) or a modern ES2022 browser with a bundler. The published 1.2.0 archive was originally validated with Node 24; check the exact package's metadata before upgrading. The source targets an unpublished 1.2.1 reliability patch. Version 1.2.0 is published with 39 registered statistical methods, including six new exact inference and generalized linear model methods. Install it with `npm install @wauprianto/statcore@1.2.0`. Alternatively, build the SDK from the [source repository](https://github.com/wauprianto/StatCore). From its root, run `npm ci`, `npm run sdk` and `npm pack --workspace @wauprianto/statcore`. Install the resulting local tarball in your project.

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
