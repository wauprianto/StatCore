"""Local Linux benchmark: equivalent validated moments subset in three runtimes.

No full describe/SDK speed comparison is claimed. Peak RSS is per whole
child process (Linux wait4, KiB), not live heap allocation.
"""

import argparse
import json
import math
import os
import platform
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYTHON_PROGRAM = r"""
import json,sys,time
import numpy as np
from statcore_labs.core import samples,center_parts,scaled_sd,checked_variance
n,reps=map(int,sys.argv[1:3])
i=np.arange(n,dtype=np.int64)
values=((i*48271+17)%2147483647%10007-5003).astype(np.float64)/8+1000
def kernel():
    (a,),_=samples(values,minimum=1)
    origin,avg,dev=center_parts(a)
    sd=scaled_sd(dev,len(a)); sample_sd=scaled_sd(dev,len(a)-1)
    return [len(a),origin+avg,float(a.min()),float(a.max()),
            checked_variance(sd),sd,checked_variance(sample_sd),sample_sd]
for _ in range(2): kernel()
start=time.perf_counter()
for _ in range(reps): result=kernel()
print(json.dumps(dict(elapsedSeconds=time.perf_counter()-start,result=result)))
"""

NODE_PROGRAM = r"""
import { performance } from 'node:perf_hooks';
import { centerParts,scaledSd,checkedVariance } from './packages/typescript/dist/moments.js';
const [n,reps]=process.argv.slice(1).map(Number);
const values=Array.from({length:n},(_,i)=>(((i*48271+17)%2147483647%10007)-5003)/8+1000);
function kernel(){
  // Equivalent numeric finite-vector validation/copy pattern used by
  // the stable SDK, without sorting or unrelated describe outputs.
  if(!Array.isArray(values)||values.some(Array.isArray)||values.length>1e6)
    throw new Error('invalid sample');
  const raw=Array.from(values,v=>{
    if(typeof v!=='number'||!Number.isFinite(v))throw new Error('nonfinite');
    return v;
  });
  const a=raw.filter(Number.isFinite);
  if(a.length<2)throw new Error('insufficient sample');
  const A=centerParts(a); let lo=Infinity,hi=-Infinity;
  for(const x of a){lo=Math.min(lo,x);hi=Math.max(hi,x);}
  const sd=scaledSd(A.dev,a.length), sampleSd=scaledSd(A.dev,a.length-1);
  return [a.length,A.mean,lo,hi,checkedVariance(sd),sd,checkedVariance(sampleSd),sampleSd];
}
for(let i=0;i<2;i++)kernel();
let result;
const start=performance.now();
for(let i=0;i<reps;i++)result=kernel();
console.log(JSON.stringify({elapsedSeconds:(performance.now()-start)/1000,result}));
"""


def run_process(command, env):
    """Run one fresh process and retain exact Linux peak RSS via wait4."""
    read_fd, write_fd = os.pipe()
    pid = os.fork()
    if pid == 0:
        try:
            os.close(read_fd)
            os.dup2(write_fd, 1)
            os.close(write_fd)
            os.chdir(ROOT)
            os.execvpe(command[0], command, env)
        except OSError:
            os._exit(127)
    os.close(write_fd)
    with os.fdopen(read_fd) as stdout:
        response = stdout.read()
    _, status, usage = os.wait4(pid, 0)
    if os.waitstatus_to_exitcode(status) != 0:
        raise RuntimeError(f"benchmark child failed: {command[0]}")
    result = json.loads(response)
    result["peakRssKiB"] = usage.ru_maxrss
    if not result["elapsedSeconds"] > 0 or not all(math.isfinite(x) for x in result["result"]):
        raise RuntimeError("nonfinite/invalid benchmark result")
    return result


def matches(a, b):
    return len(a) == len(b) and all(
        math.isclose(x, y, rel_tol=1e-10, abs_tol=1e-12) for x, y in zip(a, b, strict=True)
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=5)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--cargo", default="cargo")
    parser.add_argument("--node", default="node")
    parser.add_argument("--rustc", default="rustc")
    args = parser.parse_args()
    if sys.platform != "linux" or not 3 <= args.trials <= 20:
        raise SystemExit("Linux and 3–20 trials required")
    rust = ROOT / "packages/rust/target/release/examples/benchmark"
    typescript = ROOT / "packages/typescript/dist/moments.js"
    if not rust.is_file() or not typescript.is_file():
        raise SystemExit("Build Rust example in release mode and the TypeScript SDK first")
    env = dict(
        os.environ, PYTHONPATH=str(ROOT / "packages/python/src"), PYTHONDONTWRITEBYTECODE="1"
    )
    # Limit common numerical backend thread pools consistently. The
    # particular operations in this benchmark don't require BLAS.
    env.update(OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1")
    versions = {
        "rustc": subprocess.check_output([args.rustc, "--version"], text=True).strip(),
        "cargo": subprocess.check_output([args.cargo, "--version"], text=True).strip(),
        "node": subprocess.check_output([args.node, "--version"], text=True).strip(),
        "python": platform.python_version(),
        "numpyScipy": subprocess.check_output(
            [
                sys.executable,
                "-c",
                "import numpy,scipy;print(numpy.__version__,scipy.__version__)",
            ],
            text=True,
            env=env,
        ).strip(),
    }
    cpu_model = "unknown"
    for line in Path("/proc/cpuinfo").read_text().splitlines():
        if line.startswith("model name"):
            cpu_model = line.split(":", 1)[1].strip()
            break
    report = {
        "scope": "validated descriptive moments subset, no quantiles/skew/kurtosis or wire envelope",
        "baseCommit": subprocess.check_output(
            ["git", "rev-parse", "--short=12", "HEAD"], text=True, cwd=ROOT
        ).strip(),
        "platform": platform.platform(),
        "cpuModel": cpu_model,
        "versions": versions,
        "threads": env["OMP_NUM_THREADS"],
        "warmupCalls": 2,
        "trialsPerRuntime": args.trials,
        "memory": "Linux wait4 per-child whole-process peak RSS in KiB",
        "fields": [
            "count",
            "mean",
            "min",
            "max",
            "variance",
            "sd",
            "sampleVariance",
            "sampleSd",
        ],
        "measurements": [],
    }
    for n, reps in [(1000, 100), (100000, 20), (1000000, 5)]:
        commands = {
            "Rust": [str(rust), str(n), str(reps)],
            "Python": [sys.executable, "-c", PYTHON_PROGRAM, str(n), str(reps)],
            "TypeScript": [
                args.node,
                "--input-type=module",
                "-e",
                NODE_PROGRAM,
                str(n),
                str(reps),
            ],
        }
        reference = None
        samples = {name: [] for name in commands}
        for trial in range(args.trials):
            order = list(commands)
            order = order[trial % len(order) :] + order[: trial % len(order)]
            for name in order:
                result = run_process(commands[name], env)
                if reference is None:
                    reference = result["result"]
                elif not matches(result["result"], reference):
                    raise RuntimeError(f"numeric values disagree: {n}, {name}")
                samples[name].append(
                    {
                        "millisecondsPerCall": result["elapsedSeconds"] * 1000 / reps,
                        "peakRssKiB": result["peakRssKiB"],
                    }
                )
        group = {
            "n": n,
            "repetitionsPerTrial": reps,
            "matchingResult": reference,
            "runtimes": {},
        }
        for name, rows in samples.items():
            ms = [x["millisecondsPerCall"] for x in rows]
            rss = [x["peakRssKiB"] for x in rows]
            group["runtimes"][name] = {
                "medianMillisecondsPerCall": statistics.median(ms),
                "minMillisecondsPerCall": min(ms),
                "maxMillisecondsPerCall": max(ms),
                "medianPeakRssKiB": statistics.median(rss),
                "minPeakRssKiB": min(rss),
                "maxPeakRssKiB": max(rss),
                "trials": rows,
            }
        report["measurements"].append(group)
        print(f"n={n}: {json.dumps(group['runtimes'], separators=(',', ':'))}", flush=True)
    text = json.dumps(report, indent=2) + "\n"
    if args.output:
        args.output.write_text(text)
    else:
        print(text)


if __name__ == "__main__":
    main()
