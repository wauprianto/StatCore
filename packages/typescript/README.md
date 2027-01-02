# @wauprianto/statcore

> This source and package target 1.2.2. At release preparation, the verified public stable version is 1.2.1. Registry publication is independent: verify the exact 1.2.2 version on [npm](https://www.npmjs.com/package/@wauprianto/statcore/v/1.2.2) before using the command below. Otherwise use the verified prior version 1.2.1 or build from reviewed source with `npm ci` and `npm run sdk`.

Run statistical analyses locally with an ESM package that includes TypeScript declarations and has no runtime dependencies. Use Node 22.12+ within 22.x or 24.11+ within 24.x, or a modern ES2022 browser with a bundler.

[Version 1.2.1](https://www.npmjs.com/package/@wauprianto/statcore/v/1.2.1) preserves all 39 method IDs and fixes cancellation in probit log likelihoods and deviance residuals. If you fitted nearly separated binary data, [review the upgrade notes](https://github.com/wauprianto/StatCore/blob/main/docs/compatibility.md).

```sh
npm install @wauprianto/statcore@1.2.2
```

Save the following as `example.mjs` and run `node example.mjs`.

```ts
import { analyze, describe, tTestIndependent } from "@wauprianto/statcore";

const result = tTestIndependent({
  groupA: [81, 85, 90, 87, 92],
  groupB: [76, 79, 83, 80, 85],
});
if (result.status !== "ok") throw Error(result.error?.code);
console.log(result.pValue); // about 0.03377
console.log(describe([1, null, 3], "omit").details.mean); // 2
const tail = analyze("distribution", { family: "normal", operation: "sf", x: 2 });
console.log(tail.estimate?.value); // about 0.02275
```

Check `result.status` before using numeric fields. Invalid inputs yield a structured error. Use `methods` for supported IDs. The generic API accepts snake_case parameters. Independent samples use Welch by default. Set `equalVar: true` for the pooled model only when justified.

[Method matrix, assumptions and validation limits](https://github.com/wauprianto/StatCore/blob/main/docs/studio.md) · MIT

Advanced methods share the Python result contract. See [method limitations and examples](https://github.com/wauprianto/StatCore/blob/main/docs/advanced.md). Computation runs in the caller’s process.

Use `AnalysisRequest` to type a method and its exact argument names. Numeric constraints are checked when you call `runRequest`. See the [typed adapter example](https://github.com/wauprianto/StatCore/blob/main/examples/adapter.ts).

[Replay a request](https://github.com/wauprianto/StatCore/blob/main/docs/community.md) · [Inspect the 1.2.1 checks](https://github.com/wauprianto/StatCore/blob/main/docs/releases/v1.2.1.md) · [Build from source](https://github.com/wauprianto/StatCore/blob/main/CONTRIBUTING.md)

[Support the maintainer on GitHub Sponsors](https://github.com/sponsors/wauprianto) to help keep numerical results consistent across runtimes, or [share a test case](https://github.com/wauprianto/StatCore/blob/main/SUPPORT.md).
