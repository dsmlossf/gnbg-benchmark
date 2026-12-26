# Edition-specific protocols

## GNBG and GNBG-II

All 48 archived configurations are evaluated using the original GNBG component model. The two datasets are distinct; F01 is identical in these input archives, but this does not justify substituting files across editions.

Default budget, bounds, acceptance threshold and optimum value come from the original fixture. Error is absolute best-so-far objective minus known optimum. Historical acceptance follows the reference implementation's strict per-observation condition `abs(f-f*) < AcceptanceThreshold`; its first evaluation is reported. Target times use the common non-strict best-so-far error test. Historical examples have different/unspecified run counts; the runner requires an explicit count.

## GNBG-III

The 24 named `F<number>_*.mat` files in the official-name Python archive are used. The extra lowercase `f1.mat` in that archive is not the named competition F1 and is excluded. The 24 named objective parameters agree with the independent GNBG-III-Python archive in the supplied Library.

- Budget: 500,000 FEs.
- Checkpoints: 10K, 50K, 100K, 150K, 200K, 250K, 300K, 350K, 400K, 450K, 500K.
- Targets: 1e-1, 1e-3, 1e-5, 1e-8.
- F23: additive Gaussian noise with the frozen noise level.
- F24: Gaussian component-center shifts, clipped to original center bounds; frozen period 20,000 and shift scale 15.
- Benchmark RNG: independent seeded NumPy MT19937 state, not shared with the optimizer; runner seeds follow 100000 + 1000 × function + repeat. This makes population/single-row behavior reproducible; legacy runs sharing one global RNG with the optimizer need not match.

Historical F24 code checked for a shift only at entry to a fitness call. A population call could skip a change boundary, even though the protocol describes changes at evaluation-count multiples. The API defaults to the original archived call-boundary behavior (`dynamic_mode="call_boundary"`): a batch crossing a boundary does not shift unless a later call starts at an exact positive multiple. The optional research variant `dynamic_mode="evaluation"` shifts exactly before evaluations 20,001, 40,001, etc., even inside batches. This opt-in mode is distinct from the original benchmark protocol; report the chosen mode. Separate benchmark RNG still differs from historical interleaving of global RNG calls.

The archived GNBG-III evaluator consumes one normal draw per value whenever a NoiseLevel field exists, including zero noise. The API preserves this otherwise redundant draw, including invalid attempted rows, to keep the benchmark stream consistent.

The historical competition protocol assesses absolute error of the best observed objective so far. In noisy problems, the incumbent can fall below the true optimum, causing its absolute error to increase thereafter. In dynamic problems this incumbent may predate the latest change. The API reports the archived competition-style metric; it does not introduce a new dynamic tracking score or silently replace with a contemporary offline-error metric. First target hits are retained even if error subsequently increases. Do not equate historical best-so-far with current environment performance.

`gnbg.runner.expected_running_time` implements sum(hit FEs or full unsuccessful budget) / number of successes; returns infinity for no success. Aggregate official reporting across repeats remains caller-controlled.

## GNBG-IV

Uses the 36 frozen NPZ pair instances from the competition v1 archive, with no regeneration. F01–F12 bases, F13–F24 transformed partners; each pair uses the same underlying instance. Global best value zero. Bounds [-5,5]; budget 10,000D; dimensions 10,20,40; 30 runs. Algorithm seeds use the original SHA-256 rule, with identical seeds for the base and transformed partner for the same optimizer name, dimension, pair and repeat.

Checkpoints: 1, 3, 6, 10, 20, 50, 100% of budget. Success at error ≤1e-6. The target-time score averages 1e-1 through 1e-6: each reached target with hit FE h contributes clip(log(B/max(h,B/100))/log(100),0,1), otherwise zero. Higher is better. This is the archived score, not a newly claimed final ranking rule.

The original five-dimension research manifest is included for provenance only. Only 10,20,40 are active competition dimensions in this API. A budget override scales the checkpoints and score denominator; such results are not standard competition runs.

## Common enforcement

Shape and budget checks occur before any evaluation. Invalid rows count and return infinity. This is exactly the GNBG-IV policy and an explicit safety/consistency decision for earlier editions, which expected participant-controlled boundaries. No hidden clipping is applied to candidates. The API rejects an entire batch that exceeds remaining FE budget, avoiding legacy off-by-one behavior. A new run must instantiate a fresh problem.
