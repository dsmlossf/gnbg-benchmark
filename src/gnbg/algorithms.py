# SPDX-License-Identifier: GPL-3.0-only
"""GNBG-maintained continuous minimization baselines (independent implementations).

These are documented reference variants, not author-provided implementations.
All use only the objective, bounds, budget and run seed. No benchmark internals.
"""
import math
import numpy as np


def random_search(objective, dimension, bounds, budget, seed):
    """Uniform random search, evaluated in batches of at most 256."""
    rng = np.random.default_rng(seed)
    while objective.remaining:
        n = min(256, objective.remaining)
        objective(rng.uniform(bounds[:, 0], bounds[:, 1], size=(n, dimension)))


def _initial(objective, dimension, bounds, rng, size):
    n = min(size, objective.remaining)
    if n == 0:
        return np.empty((0, dimension)), np.empty(0)
    x = rng.uniform(bounds[:, 0], bounds[:, 1], (n, dimension))
    return x, np.asarray(objective(x), dtype=float)


def _indices(rng, high, m, *excluded):
    """Uniform index per row, avoiding the row-specific excluded indices."""
    a = rng.integers(high, size=m)
    while True:
        bad = np.zeros(m, dtype=bool)
        for e in excluded:
            bad |= a == e
        if not bad.any():
            return a
        a[bad] = rng.integers(high, size=int(bad.sum()))


def _cross(rng, x, mutant, cr):
    m, d = x.shape
    mask = rng.random((m, d)) < cr
    mask[np.arange(m), rng.integers(d, size=m)] = True
    return np.where(mask, mutant, x)


def de(objective, dimension, bounds, budget, seed):
    """Synchronous DE/rand/1/bin, N=50, F=.5, CR=.9, clipping."""
    rng = np.random.default_rng(seed)
    lo, hi = bounds.T
    x, y = _initial(objective, dimension, bounds, rng, 50)
    n = len(x)
    while objective.remaining and n >= 4:
        m = min(n, objective.remaining)
        i = np.arange(m)
        a = _indices(rng, n, m, i)
        b = _indices(rng, n, m, i, a)
        c = _indices(rng, n, m, i, a, b)
        mutant = np.clip(x[a] + .5 * (x[b] - x[c]), lo, hi)
        trial = _cross(rng, x[:m], mutant, .9)
        f = np.asarray(objective(trial))
        take = i[f <= y[:m]]
        x[take] = trial[take]
        y[take] = f[take]


def pso(objective, dimension, bounds, budget, seed):
    """Global-best inertia-weight PSO, N=40, w=.7298, c1=c2=1.49618."""
    rng = np.random.default_rng(seed)
    lo, hi = bounds.T
    span = hi - lo
    x, y = _initial(objective, dimension, bounds, rng, 40)
    n = len(x)
    if not n:
        return
    v = rng.uniform(-.2 * span, .2 * span, x.shape)
    best, best_y = x.copy(), y.copy()
    while objective.remaining:
        m = min(n, objective.remaining)
        g = best[np.argmin(best_y)].copy()
        v[:m] = np.clip(.7298 * v[:m]
                          + 1.49618 * rng.random((m, dimension)) * (best[:m] - x[:m])
                          + 1.49618 * rng.random((m, dimension)) * (g - x[:m]),
                          -.2 * span, .2 * span)
        raw = x[:m] + v[:m]
        v[:m][(raw < lo) | (raw > hi)] = 0
        x[:m] = np.clip(raw, lo, hi)
        f = np.asarray(objective(x[:m]))
        take = np.flatnonzero(f < best_y[:m])
        best[take], best_y[take] = x[take], f[take]


def ga(objective, dimension, bounds, budget, seed):
    """Real-coded (mu+lambda) GA: N=50, tournament-2, blend, Gaussian mutation."""
    rng = np.random.default_rng(seed)
    lo, hi = bounds.T
    x, y = _initial(objective, dimension, bounds, rng, 50)
    n = len(x)
    while objective.remaining and n:
        m = min(n, objective.remaining)
        a, b, c, d = rng.integers(n, size=(4, m))
        p1 = x[np.where(y[a] <= y[b], a, b)]
        p2 = x[np.where(y[c] <= y[d], c, d)]
        alpha = rng.uniform(-.25, 1.25, (m, dimension))
        child = alpha * p1 + (1 - alpha) * p2
        child += (rng.random(child.shape) < 1 / dimension) * rng.normal(
            0, .1 * (hi - lo), child.shape)
        child = np.clip(child, lo, hi)
        f = np.asarray(objective(child))
        pool, values = np.concatenate((x, child)), np.concatenate((y, f))
        keep = np.argsort(values, kind="stable")[:n]
        x, y = pool[keep], values[keep]


def _positive_cauchy(rng, loc):
    f = loc + .1 * rng.standard_cauchy(len(loc))
    while (f <= 0).any():
        bad = f <= 0
        f[bad] = loc[bad] + .1 * rng.standard_cauchy(int(bad.sum()))
    return np.minimum(f, 1.0)


def _adaptive_de(objective, dimension, bounds, budget, seed, variant):
    """Common current-to-pbest/1/bin engine; mode-specific success adaptation."""
    rng = np.random.default_rng(seed)
    lo, hi = bounds.T
    n_requested = max(4, 18 * dimension) if variant == "lshade" else 100
    x, y = _initial(objective, dimension, bounds, rng, n_requested)
    n_initial = len(x)
    archive = np.empty((0, dimension))
    # JADE uses scalar means; SHADE/L-SHADE use cyclic history.
    h = 1 if variant == "jade" else (6 if variant == "lshade" else 100)
    mf, mcr = np.full(h, .5), np.full(h, .5)
    memory_pos = 0
    while objective.remaining and len(x) >= 4:
        n = len(x)
        m = min(n, objective.remaining)
        i = np.arange(m)
        k = rng.integers(h, size=m)
        f = _positive_cauchy(rng, mf[k])
        cr = np.clip(rng.normal(mcr[k], .1), 0, 1)
        if variant == "jade":
            psize = np.full(m, max(2, math.ceil(.05 * n)), dtype=int)
        elif variant == "shade":
            psize = np.maximum(2, np.ceil(rng.uniform(min(2 / n, .2), .2, m) * n).astype(int))
        else:
            psize = np.full(m, max(2, math.ceil(.11 * n)), dtype=int)
        ranks = np.argsort(y, kind="stable")
        pbest = ranks[(rng.random(m) * psize).astype(int)]
        a = _indices(rng, n, m, i)
        combined = np.concatenate((x, archive))
        b = _indices(rng, len(combined), m, i, a)
        mutant = x[:m] + f[:, None] * (x[pbest] - x[:m] + x[a] - combined[b])
        # Midpoint repair uses the target vector and the violated bound.
        mutant = np.where(mutant < lo, (x[:m] + lo) * .5, mutant)
        mutant = np.where(mutant > hi, (x[:m] + hi) * .5, mutant)
        trial = _cross(rng, x[:m], mutant, cr[:, None])
        fy = np.asarray(objective(trial))
        better = fy < y[:m]
        take = fy <= y[:m]
        if better.any():
            archive = np.concatenate((archive, x[:m][better]))
            delta = y[:m][better] - fy[better]
            # Equal weights if a nonfinite difference prevents stable normalization.
            if np.all(np.isfinite(delta)) and np.max(delta) > 0:
                w = delta / np.max(delta)
                w /= w.sum()
            else:
                w = np.full(len(delta), 1 / len(delta))
            sf, sc = f[better], cr[better]
            if variant == "jade":
                mf[0] = .9 * mf[0] + .1 * (np.sum(sf**2) / np.sum(sf))
                mcr[0] = .9 * mcr[0] + .1 * np.mean(sc)
            else:
                mf[memory_pos] = np.sum(w * sf**2) / np.sum(w * sf)
                # SHADE-style weighted arithmetic CR; L-SHADE-style Lehmer CR.
                if variant == "lshade" and np.sum(w * sc) > 0:
                    mcr[memory_pos] = np.sum(w * sc**2) / np.sum(w * sc)
                else:
                    mcr[memory_pos] = np.sum(w * sc)
                memory_pos = (memory_pos + 1) % h
        idx = i[take]
        x[idx], y[idx] = trial[take], fy[take]
        if variant == "lshade":
            target = max(4, int(round(n_initial + (4 - n_initial)
                                      * (budget - objective.remaining) / budget)))
            if target < len(x):
                keep = np.argsort(y, kind="stable")[:target]
                x, y = x[keep], y[keep]
        capacity = int(round(1.4 * len(x))) if variant == "lshade" else len(x)
        if len(archive) > capacity:
            archive = archive[rng.choice(len(archive), capacity, replace=False)]


def jade(objective, dimension, bounds, budget, seed):
    """JADE-style adaptive DE with p-best, external archive and scalar means."""
    _adaptive_de(objective, dimension, bounds, budget, seed, "jade")


def shade(objective, dimension, bounds, budget, seed):
    """SHADE-style adaptive DE with success-history F/CR memory."""
    _adaptive_de(objective, dimension, bounds, budget, seed, "shade")


def lshade(objective, dimension, bounds, budget, seed):
    """L-SHADE-style DE with success history and linear population reduction."""
    _adaptive_de(objective, dimension, bounds, budget, seed, "lshade")


def _reflect_unit(x):
    r = np.mod(x, 2.0)
    return np.where(r <= 1.0, r, 2.0 - r)


def cmaes(objective, dimension, bounds, budget, seed):
    """Positive-weight full-covariance CMA-ES baseline with reflected bounds.

    No active negative covariance weights, restarts or author's package.
    The adaptation uses actual reflected displacements in normalized space.
    """
    rng = np.random.default_rng(seed)
    lo, hi = bounds.T
    d = dimension
    lam = 4 + int(3 * math.log(d))
    mu = lam // 2
    w = np.log(mu + .5) - np.log(np.arange(1, mu + 1))
    w /= w.sum()
    meff = 1 / np.sum(w**2)
    cc = (4 + meff / d) / (d + 4 + 2 * meff / d)
    cs = (meff + 2) / (d + meff + 5)
    c1 = 2 / ((d + 1.3)**2 + meff)
    cmu = min(1 - c1, 2 * (meff - 2 + 1 / meff) / ((d + 2)**2 + meff))
    damping = 1 + 2 * max(0, math.sqrt((meff - 1) / (d + 1)) - 1) + cs
    chi = math.sqrt(d) * (1 - 1 / (4 * d) + 1 / (21 * d * d))
    mean = rng.uniform(0, 1, d)
    sigma, covariance = .3, np.eye(d)
    ps, pc = np.zeros(d), np.zeros(d)
    generation = 0
    while objective.remaining:
        vals, vecs = np.linalg.eigh((covariance + covariance.T) * .5)
        vals = np.clip(vals, 1e-20, 1e20)
        covariance = (vecs * vals) @ vecs.T
        scale = np.sqrt(vals)
        m = min(lam, objective.remaining)
        ys = (rng.normal(size=(m, d)) * scale) @ vecs.T
        points = _reflect_unit(mean + sigma * ys)
        fy = np.asarray(objective(np.clip(lo + points * (hi - lo), lo, hi)))
        if m < lam:
            break  # final partial generation was evaluated, no further adaptation needed
        generation += 1
        selected = points[np.argsort(fy, kind="stable")[:mu]]
        steps = (selected - mean) / sigma
        mean = w @ selected
        yw = w @ steps
        whitened = vecs @ ((vecs.T @ yw) / scale)
        ps = (1 - cs) * ps + math.sqrt(cs * (2 - cs) * meff) * whitened
        hsig = float(np.linalg.norm(ps) / math.sqrt(1 - (1 - cs)**(2 * generation))
                     < (1.4 + 2 / (d + 1)) * chi)
        pc = (1 - cc) * pc + hsig * math.sqrt(cc * (2 - cc) * meff) * yw
        rank_mu = (steps.T * w) @ steps
        covariance = ((1 - c1 - cmu + c1 * (1 - hsig) * cc * (2 - cc)) * covariance
                      + c1 * np.outer(pc, pc) + cmu * rank_mu)
        sigma = float(np.clip(sigma * np.exp(np.clip(cs / damping *
                           (np.linalg.norm(ps) / chi - 1), -5, 5)), 1e-12, 2.0))
