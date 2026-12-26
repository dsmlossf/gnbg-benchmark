# Contributing to the GNBG ecosystem

GNBG is designed as a single authoritative numerical benchmark platform, with Python as the objective implementation and MATLAB as a compatibility layer. All official editions follow the common GNU GPLv3 project policy (GPL-3.0-only for the combined distribution; earlier upstream grants are retained). The root LICENSE and NOTICE.md apply as described in docs/licensing.md; preserve upstream copyright and license grants.

## Adding an official edition

1. Confirm the benchmark's scientific specification, protocol, source identity, primary designers and contributors.
2. Add an immutable edition identifier and frozen instance manifest, including source identity, file hashes and validation references. Do not rewrite a historical edition.
3. Implement the evaluator in Python. Expose the same objective through the existing MATLAB bridge; do not independently reimplement the objective in MATLAB.
4. Add independent numerical reference checks, boundary and budget tests, and documented target/checkpoint semantics.
5. Update the edition's record in `src/gnbg/data/licensing.json` with its source and scope, confirmed license terms, known rights holders or contributors, and confirmation status. Do not copy or invent licensing grants; preserve their source evidence in the maintainers' records.
6. Follow the common license for new copyright-controlled contributions to the combined codebase, subject to compatibility checks. Disclose any third-party material or institutional conditions before submitting it. No contributor grants rights that they do not hold.
7. Check all previous editions and source/wheel contents. The project maintainer approves any new official edition and release.

## Contributor confirmation

For a new contribution or changed edition, contributors may record a single reusable confirmation covering the material they control:

> I confirm that I have authority to contribute the identified source code, benchmark instances and/or documentation to the GNBG project under its common GNU GPL version 3 policy (GPL-3.0-only), preserving any earlier compatible upstream grants and relevant notices. I have identified any material that is subject to third-party or institutional rights. Existing notices and attribution must be preserved.

Record the contributor, edition or contribution identifiers, applicable license variant, confirmation date, and any exceptions or excluded files. This template does not establish legal authority by itself, and does not require a new license for each future edition. Confirm public redistribution authority before marking a release complete.

For technical extension instructions see docs/extensions.md.
