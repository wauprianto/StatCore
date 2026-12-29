import { execFileSync } from "node:child_process";
import { mkdtempSync, copyFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

const cwd = mkdtempSync(join(tmpdir(), "statcore-test-"));
try {
  const archive = process.argv[2];
  const [pkg] = archive
    ? [{ filename: "verified.tgz" }]
    : JSON.parse(
        execFileSync(
          "npm",
          [
            "pack",
            "--workspace",
            "@wauprianto/statcore",
            "--pack-destination",
            cwd,
            "--json",
          ],
          { encoding: "utf8" },
        ),
      );
  if (archive) copyFileSync(archive, join(cwd, pkg.filename));
  copyFileSync("examples/adapter.ts", join(cwd, "adapter.ts"));
  writeFileSync(join(cwd, "package.json"), '{"private":true,"type":"module"}');
  execFileSync(
    "npm",
    [
      "install",
      "--ignore-scripts",
      "--no-audit",
      "--no-fund",
      "--offline",
      "./" + pkg.filename,
    ],
    { cwd },
  );
  writeFileSync(
    join(cwd, "check.ts"),
    `
    import {describe,tTestIndependent,analyze,type Result, type AnalysisRequest} from "@wauprianto/statcore";
    // @ts-expect-error A paired comparison needs both groups.
    const missing: AnalysisRequest = {method:"ttest.paired",params:{group_a:[2,4]}};
    // @ts-expect-error Binomial is currently Python only.
    const unsupported: AnalysisRequest = {method:"distribution",params:{family:"binomial",operation:"pmf",x:2,n:5,p:.4}};
    const r: Result = tTestIndependent({groupA:[81,85,90,87,92],groupB:[76,79,83,80,85]});
    if (r.pValue === null || Math.abs(r.pValue-.03377) > .00001 || describe([1,2,3]).details.mean !== 2 || analyze("unknown",{}).status !== "unsupported") throw Error("Invalid SDK result");
    const posterior = analyze("bayes.beta_binomial",{k:3,n:10});
    if (posterior.status !== "ok" || Math.abs((posterior.estimate?.value ?? 0)-1/3)>1e-10) throw Error("Invalid V3 posterior");
  `,
  );
  execFileSync(
    process.execPath,
    [
      resolve("node_modules/typescript/bin/tsc"),
      "--strict",
      "--target",
      "es2022",
      "--module",
      "nodenext",
      "check.ts",
      "adapter.ts",
    ],
    { cwd, stdio: "inherit" },
  );
  execFileSync(process.execPath, ["adapter.js"], { cwd, stdio: "inherit" });
  execFileSync(process.execPath, ["check.js"], { cwd, stdio: "inherit" });
  console.log(
    "Clean ESM install and strict declarations passed:",
    pkg.filename,
  );
} finally {
  rmSync(cwd, { recursive: true, force: true });
}
