# Optimizers and external repositories

GNBG is the authoritative objective-evaluation and experiment-accounting framework.
The optimizer layer is independent and optional for researchers implementing their
own algorithms. The frozen GNBG data, objective definitions, official budgets,
noise/dynamic modes and run-seed policies are unchanged.

## Built-in reference baselines

```bash
gnbg algorithms
gnbg algorithms --json
gnbg run GNBG-IV --algorithm de --dimensions 10 20 40 --runs 30 --out results_de --traces
```

For a short test, add `--functions 1 13 --dimensions 10 --runs 1 --budget 300`.
A budget override is not an official competition run. The output folder must not
already exist. The command is serial. All baselines minimize the raw objective.
They consume exactly the remaining function-evaluation budget, including
partial generations; initial population size is capped by the budget.

| ID | Implementation and defaults |
|---|---|
| random | Uniform random search (batch size 256), smoke baseline |
| de | Synchronous DE/rand/1/bin, N=50, F=0.5, CR=0.9, clipped bounds |
| pso | Global-best inertia PSO, N=40, w=0.7298, c1=c2=1.49618, velocity capped to 20% of range, clipped bounds and zero velocity on impact |
| ga | Real-coded (mu+lambda) elitist GA, N=50, tournament-2, blend coefficient uniform [-0.25,1.25], per-coordinate mutation probability 1/D and Gaussian standard deviation 0.1 times range, clipping |
| cmaes | Positive-weight full-covariance CMA-ES, lambda=4+floor(3 ln D), mu=floor(lambda/2), log weights, normalized [0,1] variables, uniform initial mean, sigma=0.3, reflected bounds and adaptation from reflected displacements; eigenvalue/sigma limits for numerical stability; no restarts or active negative weights |
| jade | JADE-style current-to-pbest/1/bin, N=100, p=0.05 (min 2 candidates), external archive size N, midpoint repair, Cauchy F and Gaussian CR, scalar means initialized to 0.5 and learning rate 0.1; successful F uses Lehmer mean and CR arithmetic mean |
| shade | SHADE-style current-to-pbest/1/bin, N=100, p sampled between min(2/N,0.2) and 0.2, archive size N, midpoint repair, memory H=100, Cauchy F/Gaussian CR centered on a randomly selected history slot; improvement-weighted Lehmer F and arithmetic CR |
| lshade | L-SHADE-style current-to-pbest/1/bin, initial N=18D, min N=4, linear reduction by evaluation progress, p=0.11, archive size round(1.4N), memory H=6, improvement-weighted Lehmer F/CR; CR uses zero when all successful CR values are zero (no terminal-memory marker) |

These are independent GNBG-maintained reference variants, not copies or verified
bit-for-bit reproductions of the original authors' code. In particular, SHADE and
L-SHADE differ across published revisions; the table specifies the choices made
here. CMA-ES is not pycma. This release tests budget compliance, deterministic
repetition within a numerical environment, bounds and interoperability; it does
not establish equivalence to canonical published performance, rankings or
competition results. Use a pinned external author implementation when exact
replication is required. Built-ins require only NumPy and do not download data.

On GNBG-III F23 (noisy) and F24 (dynamic), these generic baselines use observed
fitness without special noise handling or change detection; they are not
specialized dynamic/noise-robust algorithms. Batch sizes can interact with the
archived call-boundary mode; specify and report `--dynamic-mode evaluation` if
that protocol is required. Do not mix protocol modes.

Algorithm background (attribution, not claims of implementation equivalence):
- DE: Storn & Price (1997), [Differential Evolution](https://doi.org/10.1023/A:1008202821328).
- PSO: Kennedy & Eberhart (1995), [Particle swarm optimization](https://doi.org/10.1109/ICNN.1995.488968).
- CMA-ES: Hansen (2016), [The CMA Evolution Strategy: A Tutorial](https://arxiv.org/abs/1604.00772).
- JADE: Zhang & Sanderson (2009), [Adaptive Differential Evolution With Optional External Archive](https://doi.org/10.1109/TEVC.2009.2014613).
- SHADE: Tanabe & Fukunaga (2013), [Success-history based parameter adaptation for Differential Evolution](https://doi.org/10.1109/CEC.2013.6557555).
- L-SHADE: Tanabe & Fukunaga (2014), [Improving the Search Performance of SHADE Using Linear Population Size Reduction](https://metahack.org/CEC2014-Tanabe-Fukunaga.pdf).

## Adapter contract

An optimizer receives five positional arguments and may return any value (the
runner ignores the return value). `objective` accepts a vector (one FE) or a
population of rows (one FE per row), and exposes `remaining` and `used`.
`bounds` has shape (dimension, 2). Only the objective is authoritative for
accounting, so do not call it after the budget is exhausted. Initialize RNG with
the provided seed. Do not access reference optima or benchmark internals.

```python
import numpy as np

def optimize(objective, dimension, bounds, budget, seed):
    rng = np.random.default_rng(seed)
    while objective.remaining:
        n = min(32, objective.remaining)
        objective(rng.uniform(bounds[:, 0], bounds[:, 1], (n, dimension)))
```

GNBG records incomplete runs and exceptions in results.csv; it does not silently
pad or complete an external optimizer's run. The runner does not sandbox
third-party code. Only execute code you trust, review the code and its license,
and pin the repository revision for reproducibility.

## External repository: local checkout

Clone a repository yourself, pin its commit, install its requirements locally
and add an adapter matching the contract above if needed. Select the module
and callable (not the repository URL):

```bash
gnbg run GNBG-IV --algorithm my_adapter:optimize --algorithm-path /path/to/checkout --name MyAlgorithm --dimensions 10 --functions 1 13 --runs 1 --budget 300 --out external_demo
```

The directory should contain my_adapter.py or the importable package. In
Windows PowerShell use a quoted Windows path. When omitted, module:callable
selectors can resolve the current directory and installed Python packages.
Arbitrary repositories may not implement the contract directly; provide a
thin adapter around the original optimization API. Do not copy or redistribute
other repositories' code without authorization.

## External repository: installed package or plugin

If a repository is a Python package, install a reviewed version, e.g. using
`python -m pip install "git+https://github.com/OWNER/REPO.git@COMMIT_SHA"`
(replace the placeholders with an actual reviewed repository and pinned full
commit). Then select `package.module:optimize` with `--algorithm`.
GNBG never clones, installs or downloads algorithms at runtime.

Independent algorithm authors can expose their function as a Python entry point
in the package's pyproject.toml:

```toml
[project.entry-points."gnbg.optimizers"]
my-algorithm = "my_package.adapter:optimize"
```

After installation, `gnbg algorithms` lists `plugin:my-algorithm`; select it as:

```bash
gnbg run GNBG-IV --algorithm plugin:my-algorithm --dimensions 10 --functions 1 --runs 1 --budget 300 --out plugin_demo
```

A working independent package template is in `examples/optimizer_plugin/`.
From the GNBG source repository:

```bash
python -m pip install ./examples/optimizer_plugin
gnbg algorithms
gnbg run GNBG-IV --algorithm plugin:example-random --dimensions 10 --functions 1 --runs 1 --budget 300 --out plugin_example
```

Discovery reads installed entry-point metadata but does not import plugin code.
Duplicate plugin IDs are rejected when selected. Explicit selection imports and
executes the trusted plugin; this is normal Python code execution, not a security
boundary. No third-party algorithm code is bundled in GNBG.

## Python interface

```python
import gnbg
from gnbg.runner import run_experiment

print(gnbg.list_algorithms())
fn = gnbg.get_algorithm("de")
# gnbg.register_algorithm("my_opt", optimize)  # process-local registration

run_experiment("de", version="GNBG-IV", dimensions=[10],
               functions=[1, 13], runs=1, budget=300, out="python_demo")
# Direct callable and module:callable forms remain supported.
```

`--name`/algorithm_name may override the result label and seed key; keep it
consistent across paired comparisons. Existing callable labels and explicitly
supplied names retain their previous seed behavior. The settings.json file now
also records the selected optimizer's identifier, source category and, when
available, installed package version, VCS commit and source-file SHA-256.
This is best-effort provenance, not a complete lockfile or a guarantee about
other files/dependencies imported by the optimizer. Record the full external
repository commit, environment, parameters and any adapter changes in papers.
