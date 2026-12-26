"""Tests of the optimizer boundary (not evidence of algorithm competitiveness)."""
import csv
import json
from pathlib import Path
import sys
import tempfile
import unittest
import numpy as np
import gnbg
from gnbg.runner import run_experiment
from gnbg.optimizer_registry import resolve_algorithm

IDS = ("random", "de", "pso", "ga", "cmaes", "jade", "shade", "lshade")


class Sphere:
    def __init__(self, budget, bounds):
        self.remaining = budget
        self.bounds = bounds
        self.points = []

    def __call__(self, x):
        x = np.atleast_2d(np.asarray(x, dtype=float))
        assert x.shape[1] == len(self.bounds)
        assert len(x) <= self.remaining and len(x) > 0
        assert np.all(np.isfinite(x))
        assert np.all(x >= self.bounds[:, 0])
        assert np.all(x <= self.bounds[:, 1])
        self.remaining -= len(x)
        self.points.extend(x.copy())
        return np.sum(x * x, axis=1)


def tiny_optimizer(objective, dimension, bounds, budget, seed):
    """External adapter-contract example."""
    while objective.remaining:
        objective(np.mean(bounds, axis=1))


class TestOptimizers(unittest.TestCase):
    def test_catalog_and_aliases(self):
        self.assertEqual(gnbg.list_algorithms()[:8], IDS)
        self.assertIs(gnbg.get_algorithm("CMA-ES"), gnbg.get_algorithm("cmaes"))
        self.assertIs(gnbg.get_algorithm("L-SHADE"), gnbg.get_algorithm("lshade"))
        self.assertIs(gnbg.get_algorithm("random_search"), gnbg.get_algorithm("random"))
        with self.assertRaises(ValueError):
            gnbg.get_algorithm("unknown_algorithm")
        with self.assertRaises(ValueError):
            gnbg.register_algorithm("de", tiny_optimizer)

    def test_budgets_bounds_and_reproducibility(self):
        for name in IDS:
            for d, budget in ((1, 1), (3, 3), (3, 4), (5, 19), (10, 1001), (40, 53)):
                with self.subTest(name=name, d=d, budget=budget):
                    b = np.column_stack((np.full(d, -3.), np.full(d, 7.)))
                    a, c = Sphere(budget, b), Sphere(budget, b)
                    fn = gnbg.get_algorithm(name)
                    fn(a, d, b, budget, 53)
                    fn(c, d, b, budget, 53)
                    self.assertEqual(a.remaining, 0)
                    self.assertEqual(len(a.points), budget)
                    np.testing.assert_array_equal(a.points, c.points)

    def test_all_algorithms_on_all_editions(self):
        with tempfile.TemporaryDirectory() as t:
            for name in IDS:
                for v in gnbg.list_versions():
                    with self.subTest(name=name, version=v):
                        d = gnbg.list_dimensions(v)[0]
                        f = run_experiment(name, version=v, functions=[1], dimensions=[d],
                                           runs=1, out=Path(t)/f"{name}-{v}", budget=401)
                        with f.open() as file:
                            row = next(csv.DictReader(file))
                        self.assertEqual(row["status"], "ok", row["error"])
                        self.assertEqual(row["evaluations"], "401")
                        self.assertEqual(row["invalid"], "0")
                        self.assertEqual(row["complete"], "True")
                        settings = json.loads((f.parent/"settings.json").read_text())
                        self.assertEqual(settings["optimizer"]["source"], "builtin")
                        self.assertEqual(settings["optimizer"]["name"], name)

    def test_register_external(self):
        with tempfile.TemporaryDirectory() as t:
            name = "test_external_optimizer"
            if name not in gnbg.list_algorithms():
                gnbg.register_algorithm(name, tiny_optimizer)
            self.assertIs(gnbg.get_algorithm(name), tiny_optimizer)
            with self.assertRaises(ValueError):
                gnbg.register_algorithm(name, tiny_optimizer)
            f = run_experiment(name, version="GNBG-IV", functions=[1], dimensions=[10],
                               runs=1, out=Path(t)/"registered", budget=7)
            with f.open() as file:
                row = next(csv.DictReader(file))
            self.assertEqual(row["status"], "ok")

    def test_module_and_entry_point(self):
        # Real import and installed-entry-point metadata, with no network or pip.
        with tempfile.TemporaryDirectory() as t:
            p = Path(t)
            module = "gnbg_test_extension_xyz"
            (p/f"{module}.py").write_text(
                "def optimize(objective, dimension, bounds, budget, seed):\n"
                "    while objective.remaining:\n"
                "        objective(bounds.mean(axis=1))\n", encoding="utf-8")
            dist = p/"gnbg_test_extension_xyz-0.2.dist-info"
            dist.mkdir()
            (dist/"METADATA").write_text("Name: gnbg-test-extension-xyz\nVersion: 0.2\n")
            (dist/"top_level.txt").write_text(module+"\n")
            (dist/"entry_points.txt").write_text(
                f"[gnbg.optimizers]\nexternal-xyz = {module}:optimize\n")
            (dist/"direct_url.json").write_text(json.dumps({
                "url": "https://example.invalid/repo.git",
                "vcs_info": {"vcs": "git", "commit_id": "a"*40}
            }))
            sys.path.insert(0, t)
            try:
                self.assertIn("plugin:external-xyz", gnbg.list_algorithms())
                self.assertNotIn(module, sys.modules)  # discovery doesn't import
                for j, selector in enumerate((f"{module}:optimize", "plugin:external-xyz")):
                    spec = resolve_algorithm(selector)
                    self.assertEqual(spec.distribution_version, "0.2")
                    self.assertEqual(spec.vcs_commit, "a"*40)
                    self.assertEqual(len(spec.source_sha256), 64)
                    f = run_experiment(selector, version="GNBG-IV", dimensions=[10],
                                       functions=[13], runs=1, out=p/f"external-{j}", budget=9)
                    with f.open() as file:
                        row = next(csv.DictReader(file))
                    self.assertEqual(row["status"], "ok")
                    self.assertEqual(row["evaluations"], "9")
            finally:
                sys.path.remove(t)
                sys.modules.pop(module, None)


if __name__ == "__main__":
    unittest.main()
