# Validation and provenance

## Input archives

- `GNBG.zip`: supplied archive. The first GNBG edition uses `GNBG_Instances.MATLAB-main_modified/f1.mat` through `f24.mat`; the project maintainer has confirmed these files are the authoritative original GNBG-I instances. The historical directory name is a provenance path, not a statement that the benchmark has been modified. This candidate preserves their numerical content.
- `GNBG.zip` → `GNBG-II-main/GNBG_Instances.Python-main.zip`: 24 GNBG-II files, with the archived GNBG reference equation.
- `GNBG.zip` → `GNBG-III-main/GNBG_III_Python.zip`: 24 named competition files and its Python fitness/harness. The project maintainer confirmed that this is the correct GNBG-III source. The corresponding objective parameters were cross-checked against the separate `GNBG-III-Python.zip`.
- `GNBG_IV_Competition_v1.zip`: current 10/20/40-dimensional participant package. All 36 pair files matched the pre-existing original manifest SHA-256 hashes. Geometry and smooth-core objective routines are retained from that package.
- `Python GNBG Generator.zip`: original Python port, extended with an explicit config dictionary. The objective math is shared across generated and classic frozen instances.
- `GNBG_Python_Platform_v0.1.zip`: architecture baseline. The former demonstration-only scaffold is replaced with a native registry, genuine objective engines, data files and runner honoring the same explicit registration principles.

`src/gnbg/data/manifest.json` records every configuration's original file hash and installed NPZ hash. Float64 conversion preserves numerical values of all objective-relevant fields; historical preallocated FE histories and optimizer state are deliberately excluded. `tools/import_instances.py` reproduces the conversion. The original IV manifest and protocols are included without modification.

## Regression evidence

Tests use 1,440 golden objective values (10 per configuration) produced from the archived source data, independently of this API's wrapper. For GNBG and II the independent scalar row/column expression mirrors the archived equation; for III the actual archived Python fitness function was used; for IV the original participant evaluator was executed. `tools/verify_against_archives.py` describes the exact regeneration procedure. The baseline golden vectors are committed to `tests/reference_vectors.json`.

Observed validation stack: Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0 (maintainer only). Reference tolerance: rtol 5e-12, atol 1e-9. Largest |difference| = approximately 2.98e-4 across very large objective magnitudes; largest difference scaled by max(1, |reference|) = 5.74e-14. Not a bitwise guarantee. All 144 configurations passed the tolerance test.

Additional checks include all known optima except noisy F23; invalid rows and budget exhaustion; individual/population consistency; a GNBG-III F24 shift across 20,000 FEs, direct archived scalar comparison; generator reproducibility and rotation options; registry extension and collision rejection; paired IV run seeds, output CSV and NPZ; and the Python side of the MATLAB bridge.

The default configurable generator was additionally compared to the supplied Python port: 30 objective values agreed with maximum scaled relative discrepancy 3.08e-16. All center placement, conditioning and modality choices were smoke-tested. A built wheel was installed into a separate directory and the 10-test suite, CLI checksum verification, CLI smoke run and packaged MATLAB adapter presence checks all passed.

The data regression is not a new performance study and does not compare optimizers. Cross-OS CI remains outstanding for the Python release; actual MATLAB execution is deferred and is not a Python v1.0 release gate. The project maintainer has confirmed GPLv3 release authority for GNBG-III and GNBG-IV; the combined distribution declares GPL-3.0-only while preserving upstream grants.

## Optimizer extension candidate (rc6)

The eight built-in optimizers are independent reference variants. The
optimizer-specific tests exercise each on a bounded synthetic sphere using
small/partial/full-generation budgets, repeat seeded runs in the same numerical
environment, run each optimizer on an instance of each edition, and test local
module loading, entry-point discovery without import, explicit process-local
registration and provenance. These complement, not replace, the 1,440 archived
objective regression comparisons. They are not publication-quality optimizer
performance validation or evidence of equivalence to author implementations.
Full cross-platform CI, noisy/dynamic long-horizon behavior and full official
competition budgets are not certified by these local smoke tests.
