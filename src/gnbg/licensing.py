# SPDX-License-Identifier: GPL-3.0-only
# GNBG unified API; see LICENSE and NOTICE.md.
"""Inspect packaged licensing records without modifying benchmark or legal state."""
from importlib import metadata, resources
from pathlib import Path
import json


def license_info(edition=None):
    """Return a fresh copy of the common policy or one built-in edition's record.

    GNBG-I aliases GNBG. The record includes the common distribution license and maintainer authorization;
    it does not independently establish ownership.
    """
    document = resources.files("gnbg").joinpath("data", "licensing.json")
    info = json.loads(document.read_text(encoding="utf-8"))
    if edition is None:
        return info
    key = str(edition).strip().upper()
    if key == "GNBG-I":
        key = "GNBG"
    if key not in info["editions"]:
        raise KeyError(f"No bundled licensing record for {edition!r}; consult the extension's own notices.")
    return dict(edition=key, common_license_policy=info["common_license_policy"],
                license_expression=info["license_expression"],
                **info["editions"][key])


def license_text():
    """Return the unmodified standard GPLv3 text bundled with the project."""
    # Source/editable checkout: use the same root license shipped into wheels.
    root_license = Path(__file__).resolve().parents[2] / "LICENSE"
    if root_license.is_file() and (root_license.parent / "pyproject.toml").is_file():
        return root_license.read_text(encoding="utf-8")
    dist = metadata.distribution("gnbg-benchmark")
    text = dist.read_text("licenses/LICENSE")
    if text is None:  # older wheel layouts
        text = dist.read_text("LICENSE")
    if not text:
        raise FileNotFoundError("Installed GNBG GPLv3 text is missing")
    return text
