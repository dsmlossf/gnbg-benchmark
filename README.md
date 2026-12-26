# GNBG Python API

**Development release candidate 0.1.0rc6** — unified, offline scientific benchmarking toolkit with Python as the sole objective-function implementation and an optional, experimental MATLAB adapter. The v1.0 release targets Python; MATLAB runtime validation is deferred to a later release.

GNBG, GNBG-II, GNBG-III and GNBG-IV are available through one interface. Future editions can be registered without changing existing implementations or frozen instances.

**Official website:** [dsmlossf.github.io](https://dsmlossf.github.io/) · **Source repository:** [dsmlossf/gnbg-benchmark](https://github.com/dsmlossf/gnbg-benchmark)

## Install from PyPI or source

The package is published on [PyPI](https://pypi.org/project/gnbg-benchmark/).
For the latest published candidate, use:

```bash
python -m pip install --pre gnbg-benchmark
python -m gnbg.cli verify
```

Use a specific published version for reproducible experiments. The steps below
install from the current source checkout.

Python 3.10 or later, NumPy 1.24 or later. MATLAB, SciPy, internet access and MATLAB Engine are **not required to evaluate benchmarks**. SciPy is only used by the maintainer conversion/verification tools.

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install .
gnbg list
gnbg verify
```

For development, use `python -m pip install -e .`. A GitHub checkout can be installed with `python -m pip install git+https://github.com/dsmlossf/gnbg-benchmark.git`; pin a tag or full commit for published experiments. The distribution name is `gnbg-benchmark`; the import is `gnbg`.

## Quick start

```python
import gnbg

print(gnbg.list_versions())
print(gnbg.describe("GNBG-IV"))
p = gnbg.load("GNBG-IV", function=13, dimension=20, seed=42)

x = p.sample()          # uniform point; no evaluation consumed
f = p.evaluate(x)       # scalar
population = p.sample(8)
values = p(population)  # eight evaluations, shape (8,)
print(p.remaining, p.summary())
```

Use `gnbg.load("GNBG-II", function=2)` or `gnbg.load("GNBG-III", 24)` for fixed-dimension historical editions. GNBG and GNBG-I are aliases for the first edition; they are not two copies of the suite.

| Edition | Functions | Dimension(s) | FEs/run (archived default) |
|---|---:|---|---|
| GNBG (I) | 24 | 30 | 500,000 F01–F15; 1,000,000 F16–F24 |
| GNBG-II | 24 | 30 | 500,000 F01–F15; 1,000,000 F16–F24 |
| GNBG-III | 24 | 30 | 500,000; includes noisy F23 and dynamic F24 |
| GNBG-IV | 24 | 10, 20, 40 | 10,000 × D; 30 repeats |

The first three editions use [-100,100] per coordinate in these archived fixtures. GNBG-IV uses [-5,5]. Always query `p.bounds` rather than hard-coding bounds. GNBG-IV F01–F12 are base problems and F13–F24 are their geometry-transformed partners.

**144 supported configurations, 108 immutable data files.** The historical .mat data have been converted once to lossless float64-compatible NPZ parameters (no historical run histories). The 36 GNBG-IV pair files are byte-for-byte copies of the competition package. Every file is hash-checked at load. Benchmark data are included in the installed package; no runtime downloads.

## Select or add optimization algorithms

Eight NumPy-only baselines are available: `random`, `de`, `pso`, `ga`,
`cmaes`, `jade`, `shade` and `lshade`. These are maintained, documented
GNBG reference variants, not exact reproductions of authors' source code.

```bash
gnbg algorithms
gnbg run GNBG-IV --algorithm de --dimensions 10 --functions 1 13 --runs 1 --budget 300 --out demo_de
```

Use `module:callable`, optionally with `--algorithm-path` for a reviewed
local checkout, or `plugin:ID` for an installed package exposing the
`gnbg.optimizers` entry-point group. Third-party code is never fetched
automatically. See [optimizer defaults and plugin guide](docs/optimizers.md)
for the algorithm contract, settings, template, attribution and limitations.

## Original configurable generator

```python
p = gnbg.generate(
    dimension=40, components=5, seed=42,
    config={"H_pattern": 5, "Lb_H": 1, "Ub_H": 1e4,
            "localModalitySymmetry": 2, "Rotation": 3,
            "MinConProb": 0.3, "MaxConProb": 0.3}
)
print(p(p.sample(10)))
```

See [generator options](docs/generator.md). Generated instances are research configurations, not frozen competition instances.

## Experimental MATLAB compatibility (not a Python v1.0 dependency)

MATLAB users keep their algorithms in MATLAB but call the same installed Python package. There is no separate MATLAB objective implementation.

```matlab
addpath('src/gnbg/matlab');
p = GNBGProblem('GNBG-IV', 13, 20, 'Seed', 42);
X = p.sample(8);
f = p.evaluate(X);
disp(p.Remaining);
disp(p.summary());
```

See [MATLAB setup](src/gnbg/matlab/README.md). The Python side of the adapter is tested; the MATLAB wrapper is a candidate pending verification with MATLAB itself.

## Evaluation and experiment runs

- Optimize the **raw objective value** returned by the evaluator (minimize). Historical editions may have negative optimum values. GNBG-IV objective equals error.
- `p.bounds` is an array of shape (D,2); `p.lower_bounds`, `p.upper_bounds` each have shape (D,).
- `p.evaluate(x)` consumes one FE for (D,) or N FEs for (N,D); over-budget requests raise `gnbg.BudgetExhausted` without partial consumption.
- Invalid/non-finite/out-of-domain candidate rows return positive infinity and consume an FE. Structural errors (wrong shape or over-budget batch) consume none.
- `p.summary()` reports evaluated count, best objective/error, accepted target times, available checkpoint errors, completion, and GNBG-IV target score. `p.history`, `p.convergence`, and `p.error_history` return copies. `p.save_trace(path)` saves an NPZ without padding incomplete runs.
- `p.reference()` is for verification/analysis only. Benchmarks are public research fixtures, not a sandbox. Optimizers must not inspect objective internals or reference optima.
- `budget=...` is allowed for smoke tests/research; `standard_budget` flags overrides. Reduced results are not official competition results.
- Use a fresh `load` per run and keep algorithm and benchmark random seeds explicit.

A runner supports Python optimizer functions with `optimize(objective, dimension, bounds, budget, seed)`. The objective accepts a candidate vector or population and exposes `remaining`.

```python
from gnbg.runner import run_experiment, random_search
run_experiment(random_search, version="GNBG-IV", dimensions=[10],
               functions=[1, 13], runs=1, budget=100,
               algorithm_name="Smoke", out="smoke_results", traces=True)
```

The default GNBG-IV full campaign is 2,160 runs and 504 million FEs per optimizer; no smoke-budget override should be used for official results. Explicitly choose runs for I–III; historical source examples do not establish a universal repetition count. The runner exports CSV/JSON, optional traces, errors and incomplete runs. It is serial, with no automatic restart or official cross-edition ranking. See [protocols](docs/protocols.md).

CLI:

```bash
gnbg describe GNBG-IV
gnbg smoke GNBG-IV --function 13 --dimension 10 --budget 100
gnbg run GNBG-IV --algorithm gnbg.runner:random_search --name Demo --dimensions 10 --functions 1 13 --runs 1 --budget 100 --out demo
```

## Extension model

`Edition`, `ProblemSpec`, `Problem` and `Registry` provide an explicit registration interface. See [future editions](docs/extensions.md) for a minimal new-edition example. Existing IDs cannot be overwritten. Built-in data are separate from code, and version-specific policies remain independent. No invented GNBG-V problems are included.

## Common licensing and contributor policy

The unified GNBG distribution is licensed under **GNU GPLv3 (GPL-3.0-only)**. Rohit Salgotra, project maintainer and lead designer of GNBG-III and GNBG-IV, confirmed authority to release their complete source code and benchmark instance files under GPLv3 on 26 December 2026, including collaborator or institution-controlled contributions within his confirmed authority. The original copyright notices and earlier upstream license grants are retained. The standard license, shared notices and contribution policy ship in the source release and wheel. See [the license policy](docs/licensing.md).

```python
print(gnbg.license_info())            # project policy and per-edition records
print(gnbg.license_info("GNBG-IV"))   # GNBG-IV record
print(gnbg.license_text())            # standard GPLv3 license text
```

```bash
gnbg license
gnbg license GNBG-IV
gnbg license --text
```

The shared [CONTRIBUTING.md](CONTRIBUTING.md) applies to new editions; retain provenance and update the edition record rather than writing a new license each time.

## Verification and release status

```bash
python -m unittest discover -s tests -v
```

See [validation and provenance](docs/validation.md) and [release checklist](docs/release.md). The numerical tests use archived source references; they validate this candidate, not the authenticity of files beyond the supplied archives. The common licensing authorization is recorded. The rc5 release passed cross-platform CI and was published to PyPI. The new optimizer layer requires fresh cross-platform CI, publication checks and citation metadata before the official Python v1.0 release. Actual MATLAB runtime tests are explicitly deferred to a later adapter release.
