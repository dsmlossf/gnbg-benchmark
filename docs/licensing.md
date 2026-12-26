# Common GNBG licensing policy

The unified GNBG distribution is licensed under GNU General Public License version 3, SPDX identifier `GPL-3.0-only`. The root LICENSE is the unmodified standard license text. This identifies the combined release and new project-controlled contributions under version 3; it does not narrow an earlier upstream grant that may permit additional versions or terms compatible with the combined release.

## Authorization record

On 26 December 2026, Rohit Salgotra, lead designer of GNBG-III and GNBG-IV and project maintainer, confirmed authority to release all their source code and benchmark instance files under GPLv3, including material subject to collaborator or institutional ownership. The common project license and their integration were also approved by the maintainer. This record reflects the maintainer’s confirmation, not independent legal verification of ownership. No statement of exclusive ownership is made.

| Component | License basis for the combined release |
|---|---|
| Original configurable generator and GNBG-I | Existing GPL notice and GPLv3 text in supplied archive; retain attribution, license and notices. |
| GNBG-II | Existing GPL notice and GPLv3 text in supplied archive; retain attribution, license and notices. |
| GNBG-III | GPLv3 release authorization confirmed by project maintainer; correct historical source and immutable instance data. |
| GNBG-IV | GPLv3 release authorization confirmed by project maintainer; original competition source and immutable instance data. |
| API integration, MATLAB adapter and future editions | GNU GPLv3 (GPL-3.0-only) common distribution license; preserve any upstream rights and verify authority for newly incorporated contributions. |

## Permanent release documents

Maintainers use the same root LICENSE, NOTICE.md, CONTRIBUTING.md and this policy for every edition. When adding an official edition, update the relevant attribution, provenance and authorization record in src/gnbg/data/licensing.json. Record any third-party materials, preserve their notices, and verify the maintainer or contributor has authority before releasing new material. Do not create another license text for each edition.

The distribution license is declared in package metadata. All four common documents are included in both the source and installed wheel. Any distributed binary wheel should be accompanied by its matching corresponding source release in accordance with GPLv3. The API exposes the common license and per-edition records, rather than requiring bespoke statements.

## Future contributions

Contributors should confirm authority to distribute identified source, data and documentation under the project’s common licensing terms. They must disclose third-party or institutional rights and preserve any existing compatible grants. The shared contributor confirmation template in CONTRIBUTING.md may be reused. This policy does not supersede any legal obligations relating to third-party material or grant rights over unapproved future contributions.

Standard license: https://www.gnu.org/licenses/gpl-3.0.html
