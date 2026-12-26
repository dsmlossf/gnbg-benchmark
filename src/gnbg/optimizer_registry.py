# SPDX-License-Identifier: GPL-3.0-only
"""Explicit optimizer discovery, registration and trusted external code loading."""
from dataclasses import dataclass
from importlib import import_module, metadata
from pathlib import Path
import hashlib
import inspect
import json
import re
from typing import Callable
from . import algorithms as _a

GROUP = "gnbg.optimizers"


@dataclass(frozen=True)
class Optimizer:
    name: str
    function: Callable
    description: str
    source: str = "registered"
    selector: str = ""
    distribution: str = ""
    distribution_version: str = ""
    source_sha256: str = ""
    vcs_commit: str = ""

    def provenance(self):
        return {k: v for k, v in self.__dict__.items() if k != "function"}


_BUILTINS = {
    "random": (_a.random_search, "Uniform random search"),
    "de": (_a.de, "DE/rand/1/bin (GNBG baseline)"),
    "pso": (_a.pso, "Inertia-weight global-best PSO (GNBG baseline)"),
    "ga": (_a.ga, "Real-coded elitist GA (GNBG baseline)"),
    "cmaes": (_a.cmaes, "Positive-weight full-covariance CMA-ES (GNBG baseline)"),
    "jade": (_a.jade, "JADE-style adaptive DE (GNBG baseline)"),
    "shade": (_a.shade, "SHADE-style success-history DE (GNBG baseline)"),
    "lshade": (_a.lshade, "L-SHADE-style population-reduction DE (GNBG baseline)"),
}
_ALIASES = {"random_search": "random", "cma-es": "cmaes", "l-shade": "lshade"}
_REGISTERED = {}


def _entry_points():
    # Listing reads installed metadata only, without importing plugin code.
    return tuple(metadata.entry_points(group=GROUP))


def list_algorithms():
    """Built-in/registered IDs and explicitly selectable entry points."""
    plugins = sorted({f"plugin:{ep.name}" for ep in _entry_points()})
    return tuple(_BUILTINS) + tuple(sorted(_REGISTERED)) + tuple(plugins)


def describe_algorithms():
    result = [{"name": name, "source": "builtin", "description": desc}
              for name, (_, desc) in _BUILTINS.items()]
    result.extend({"name": name, "source": "registered", "description": item.description}
                  for name, item in sorted(_REGISTERED.items()))
    result.extend({"name": f"plugin:{ep.name}", "source": "entry-point",
                   "description": ep.value,
                   "distribution": getattr(ep.dist, "name", None),
                   "version": getattr(ep.dist, "version", None)}
                  for ep in sorted(_entry_points(), key=lambda e: (e.name, e.value)))
    return result


def _source_hash(fn):
    try:
        path = inspect.getsourcefile(fn)
        if path:
            return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except (OSError, TypeError):
        pass
    return ""


def _dist_info(fn, dist=None):
    """Best-effort distribution and VCS attribution; never log URL credentials."""
    if dist is None:
        top_level = getattr(fn, "__module__", "").split(".")[0]
        matches = metadata.packages_distributions().get(top_level, [])
        if len(matches) == 1:
            try:
                dist = metadata.distribution(matches[0])
            except metadata.PackageNotFoundError:
                pass
    if dist is None:
        return "", "", ""
    commit = ""
    try:
        data = json.loads(dist.read_text("direct_url.json") or "{}")
        commit = str(data.get("vcs_info", {}).get("commit_id", ""))
    except (ValueError, OSError, TypeError):
        pass
    return str(dist.name), str(dist.version), commit


def _external(name, fn, desc, source, selector, dist=None):
    if not callable(fn):
        raise TypeError(f"Optimizer {selector!r} is not callable")
    package, version, commit = _dist_info(fn, dist)
    return Optimizer(name, fn, desc, source, selector, package, version,
                     _source_hash(fn), commit)


def register_algorithm(name, fn, *, description="User-registered optimizer"):
    """Register a trusted callable for this Python process; existing IDs protected."""
    if not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9_-]*", name):
        raise ValueError("Use lowercase optimizer IDs containing letters, numbers, - or _")
    if name in _BUILTINS or name in _ALIASES or name in _REGISTERED:
        raise ValueError(f"Optimizer {name!r} already exists")
    item = _external(name, fn, description, "registered", name)
    _REGISTERED[name] = item
    return item


def resolve_algorithm(selector):
    """Resolve a built-in ID, registered ID, plugin:ID, module:callable or callable.

    Imports occur only for an explicitly chosen optimizer. This is not a sandbox.
    """
    if callable(selector):
        for name, (fn, desc) in _BUILTINS.items():
            if selector is fn:
                return Optimizer(name, fn, desc, "builtin", name, source_sha256=_source_hash(fn))
        name = getattr(selector, "__name__", type(selector).__name__)
        ident = f"{getattr(selector, '__module__', '')}:{getattr(selector, '__qualname__', name)}"
        return _external(name, selector, "User-supplied callable", "callable", ident)
    if not isinstance(selector, str) or not selector:
        raise TypeError("Optimizer must be a nonempty selector or callable")
    key = _ALIASES.get(selector.lower(), selector.lower())
    if key in _BUILTINS:
        fn, desc = _BUILTINS[key]
        return Optimizer(key, fn, desc, "builtin", key, source_sha256=_source_hash(fn))
    if key in _REGISTERED:
        return _REGISTERED[key]
    if selector.startswith("plugin:"):
        name = selector.split(":", 1)[1]
        matches = [ep for ep in _entry_points() if ep.name == name]
        if len(matches) != 1:
            raise ValueError(f"Expected one installed optimizer entry point {name!r}, found {len(matches)}")
        ep = matches[0]
        return _external(selector, ep.load(), ep.value, "entry-point", selector, ep.dist)
    module, sep, attr = selector.partition(":")
    if sep and module and attr:
        fn = import_module(module)
        for part in attr.split("."):
            fn = getattr(fn, part)
        return _external(selector, fn, "External optimizer", "module", selector)
    raise ValueError(f"Unknown optimizer {selector!r}; use 'gnbg algorithms', module:callable or plugin:ID")


def get_algorithm(selector):
    """Return the selected callable."""
    return resolve_algorithm(selector).function
