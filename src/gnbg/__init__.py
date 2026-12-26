# SPDX-License-Identifier: GPL-3.0-only
# GNBG unified API; see LICENSE and NOTICE.md.
"""Unified GNBG scientific benchmarking API."""
from .problem import Problem,ProblemSpec,BudgetExhausted
from .registry import Registry,Edition,builtins,verify_instances
__version__='0.1.0rc6'
registry=builtins()
load=registry.load
list_versions=registry.list_versions
list_functions=registry.list_functions
list_dimensions=registry.list_dimensions
describe=registry.describe
register=registry.register
from .generation import generate
from .licensing import license_info, license_text

def matlab_path():
    """Directory containing the installed MATLAB wrapper and smoke test."""
    from pathlib import Path
    return Path(__file__).parent / "matlab"

from .optimizer_registry import list_algorithms, describe_algorithms, get_algorithm, register_algorithm
