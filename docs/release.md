# Release checklist

The public rc5 release passed the 16-job GitHub Actions validation and was published to PyPI. The rc6 optimizer extension candidate requires its own validation and publication. The v1.0 release targets Python independently of MATLAB. The canonical API repository is https://github.com/dsmlossf/gnbg-benchmark; the existing website is https://dsmlossf.github.io/.

- [x] Recover source archives; load all four editions.
- [x] Freeze historical parameters and verify IV pair files.
- [x] Objective reference regression, accounting, dynamic and registration tests.
- [x] Python adapter for MATLAB, and MATLAB class/example.
- [x] Explicitly label MATLAB adapter experimental and defer its runtime validation to a later release; it is not a Python v1.0 release gate.
- [x] Preserve the archived GNBG-III call-boundary dynamic mode by default; optional per-evaluation mode explicitly separated.
- [x] GNBG-I and GNBG-III supplied benchmark sources confirmed by project maintainer; frozen parameters retained.
- [x] Adopt GPLv3 as the common project licensing policy; document the lead designer’s instruction to include GNBG-III and GNBG-IV, preserving upstream notices.
- [x] Include permanent license, notice, contributor and licensing policy files in the wheel and source release, plus machine-readable edition records.
- [x] Record the project maintainer’s 26 December 2026 confirmation of authority for GPLv3 release of GNBG-III/IV source and instance data, including collaborator/institutional contributions within the confirmed authority. Select GPL-3.0-only for the combined distribution; preserve prior GNBG/GNBG-II GPL notices.
- [x] Declare the combined distribution license in README and package metadata.
- [x] Publish matching source and wheel for rc5, preserving all upstream notices.
- [ ] Publish rc6 after its own complete CI run.
- [x] Configure GitHub Actions to build a source distribution and wheel, install the actual wheel, and test across Windows/macOS/Linux and supported Python versions; test minimum NumPy on Linux.
- [x] Observe passing GitHub Actions runs for rc5.
- [ ] Observe passing full CI for rc6, including new optimizer tests (local tests do not certify other OSes).
- [x] Establish PyPI project and Trusted Publishing of tagged releases.
- [x] Add independent optimizer registry, eight documented baselines and external plugin contract.
- [ ] Complete official citation metadata before stable v1.0.
- [ ] Optionally add standardized aggregate tables, plots and independently versioned external pack discovery.
- [ ] Tag Python v1.0 only when its release gates are complete.

## Deferred MATLAB adapter release

- [ ] Execute actual MATLAB smoke tests on supported MATLAB/Python releases.
- [ ] Verify batch conversion, input-output semantics and interoperability overhead.
- [ ] Document validated MATLAB/Python compatibility; remove experimental label only after validation.

The official competition site remains separate and untouched. Preparing the rc6 source tree does not itself publish rc6 or update GitHub. The bundled GPL text preserves upstream licensing; absence of license in an archive is not permission to redistribute. See NOTICE.md.
