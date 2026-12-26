# SPDX-License-Identifier: GPL-3.0-only
"""An adapter example. Replace the toy random search with your own algorithm."""
import numpy as np

def optimize(objective, dimension, bounds, budget, seed):
    rng = np.random.default_rng(seed)
    while objective.remaining:
        n = min(objective.remaining, 32)
        objective(rng.uniform(bounds[:, 0], bounds[:, 1], (n, dimension)))
