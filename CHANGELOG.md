# Changelog

## 0.1.0rc6 — optimizer extension candidate

- Add eight NumPy-only GNBG reference optimizer variants: random, DE, PSO,
  real-coded GA, positive-weight CMA-ES, JADE-style, SHADE-style and L-SHADE-style.
- Add optimizer discovery, aliases, process-local registration, selection by
  module:callable or installed entry point, and explicit local checkout paths.
- Record best-effort optimizer provenance in experiment settings.
- Add independent plugin template and tests for deterministic budget compliance,
  bounds, all four editions, discovery and external adapter execution.
- Keep all frozen data, objective engines, protocol policies, and explicit
  algorithm-label seed behavior unchanged. Update README for public PyPI
  availability (rc5); defer any rc6 publication until fresh CI.


## 0.1.0rc5
- Configure canonical source repository and official website in metadata.
- Python-first release checklist; MATLAB adapter explicitly experimental and deferred.
- Cross-platform wheel and source-distribution CI, isolated installed-wheel tests, and complete source manifest.
- No changes to benchmark instances, numerical methods or evaluation protocols.

## 0.1.0rc4
- Record project maintainer confirmation of full GPLv3 release authority for GNBG-III and GNBG-IV.
- Declare GPL-3.0-only as the combined distribution license in project and wheel metadata, preserving all earlier upstream notices and grants.
- Include shared source notices; benchmark files, equations, dynamic policy and evaluation budgets unchanged.

## 0.1.0rc3
- Common GPLv3 project policy and lead designer’s direction to include GNBG-III/IV documented; retain prior notices and avoid inferring exclusive ownership.
- Permanent licensing and contributor documents packaged with the wheel and source distribution.
- Machine-readable edition licensing records; Python and CLI license inspection.
- All numerical benchmark files, algorithms and historical default protocols unchanged.

## 0.1.0rc2
- Recognize the supplied GNBG-I and GNBG-III sources as authoritative, as confirmed by the project maintainer. No benchmark instance fields or mathematical definitions changed.
- Default to historical GNBG-III dynamic call-boundary behavior; preserve per-evaluation shifting as an opt-in research mode.
- Add common GPLv3 licensing plan; public distribution remains pending rights-holder confirmation.

## 0.1.0rc1
- Unified four-implementation registry with frozen instance manifest.
- Original configurable GNBG generation, static/noisy/dynamic evaluation, GNBG-IV paired geometry.
- Budget enforcement, evaluation and convergence history, per-edition target/checkpoint summaries, runner and CLI.
- Thin MATLAB adapter and extension interface.
- 144 configuration golden-reference regression and release gate documentation.
