# GNBG unified API integration (2026-12-26); distributed under GNU GPLv3.
# Adapted from upstream GNBG sources; original notices and prior license grants retained.
"""
***********************************GNBG***********************************
Author: Danial Yazdani
Last Edited: December 14, 2023
Title: Generalized Numerical Benchmark Generator (GNBG)
--------
Description:
    This module is the GNBG problem instance generator. By manipulating the
    parameters in `benchmark_generator`, users can generate a variety of
    problem instances. (Python port of BenchmarkGenerator.m)
--------
Reference:
    D. Yazdani, M. N. Omidvar, D. Yazdani, K. Deb, and A. H. Gandomi, "GNBG: A
    Generalized and Configurable Benchmark Generator for Continuous Numerical
    Optimization," arXiv preprint arXiv:2312.07083, 2023.

If you are using GNBG and this code in your work, you should cite the
reference provided above.
--------
License:
    This program is to be used under the terms of the GNU General Public License
    (http://www.gnu.org/copyleft/gpl.html).
    Author: Danial Yazdani
    e-mail: danial DOT yazdani AT gmail DOT com
    Copyright notice: (c) 2023 Danial Yazdani
**************************************************************************

Porting notes
-------------
* Arrays are 0-based and the rotation matrices are stored as an array of shape
  (o, Dimension, Dimension) (MATLAB used (Dimension, Dimension, o)).
* MATLAB fills matrices column-major. `_rand` reproduces that order so that,
  with `numpy.random.RandomState(1)` (an MT19937 generator, like MATLAB's
  `rng(1)`), the stream of uniform numbers is consumed in the same order as in
  the MATLAB code. Patterns that use `randperm`, `randi` or `betarnd` draw from
  the same generator but do not reproduce MATLAB's exact values.
* Invalid option numbers raise `ValueError` (MATLAB only printed a warning and
  then crashed later with a confusing error).
"""
from types import SimpleNamespace

import numpy as np


def _rand(rng, *shape):
    """Equivalent of MATLAB rand(shape): uniform [0,1), filled column-major."""
    n = int(np.prod(shape))
    return rng.random_sample(n).reshape(shape, order="F")


def _assign_upper(theta, mask, values):
    """MATLAB `theta(mask) = values` where `mask` is a logical matrix.

    MATLAB logical indexing walks the matrix column-by-column, NumPy's
    boolean indexing walks it row-by-row, so the positions are ordered
    explicitly to keep identical semantics.
    """
    cols, rows = np.nonzero(mask.T)  # row-major walk of mask.T == column-major walk of mask
    theta[rows, cols] = values


def rotation(theta, dimension):
    """Rotation matrix generator (product of Givens rotations).

    R = G(p1,q1) @ G(p2,q2) @ ... over all p<q with theta[p,q] != 0, in the
    same order as the MATLAB double loop. Right-multiplying by a Givens matrix
    only changes columns p and q, so it is done in place on those columns.
    """
    R = np.eye(dimension)
    for p in range(dimension - 1):
        for q in range(p + 1, dimension):
            t = theta[p, q]
            if t != 0:
                c, s = np.cos(t), np.sin(t)
                col_p = R[:, p].copy()
                col_q = R[:, q].copy()
                R[:, p] = c * col_p + s * col_q
                R[:, q] = -s * col_p + c * col_q
    return R


def benchmark_generator(rng=None, config=None):
    """Create a GNBG problem instance.

    Parameters
    ----------
    rng : numpy.random.RandomState, optional
        Random generator used to build the instance. Pass the same seeded
        generator (e.g. ``np.random.RandomState(1)``) to get identical
        instances. If omitted, ``RandomState(1)`` is used.

    Returns
    -------
    types.SimpleNamespace
        The `GNBG` structure (attribute names match the MATLAB struct).
    """
    if rng is None:
        rng = np.random.RandomState(1)

    config = {} if config is None else dict(config)
    GNBG = SimpleNamespace()
    GNBG.FirstPoint = config.get("FirstPoint", 100000)          # Sample best-found objective value when this many function evaluations are reached.
    GNBG.SecondPoint = config.get("SecondPoint", 250000)         # Same, for the second sampling point.
    GNBG.MaxEvals = config.get("MaxEvals", 500000)            # Maximum number of function evaluations.
    GNBG.AcceptanceThreshold = config.get("AcceptanceThreshold", 1e-08)  # The FE count needed to reach this error is saved as a performance indicator.
    GNBG.Dimension = config.get("Dimension", 30)               # Dimension number
    GNBG.o = config.get("o", 1)                        # Number of components
    o, D = GNBG.o, GNBG.Dimension

    # ------------------------------------------------------------------ #
    # Initializing the minimum/center position of components
    # ------------------------------------------------------------------ #
    GNBG.MinCoordinate = config.get("MinCoordinate", -100)
    GNBG.MaxCoordinate = config.get("MaxCoordinate", 100)
    GNBG.MinRandOptimaPos = config.get("MinRandOptimaPos", -80)
    GNBG.MaxRandOptimaPos = config.get("MaxRandOptimaPos", 80)
    GNBG.MinExclusiveRange = config.get("MinExclusiveRange", -30)      # Must be LARGER than MinRandOptimaPos
    GNBG.MaxExclusiveRange = config.get("MaxExclusiveRange", 30)       # Must be SMALLER than MaxRandOptimaPos
    GNBG.ComponentPositioningMethod = config.get("ComponentPositioningMethod", 4)
    # (1) Random positions, uniform inside the search range
    # (2) Random positions, uniform inside [MinRandOptimaPos, MaxRandOptimaPos]
    # (3) Random positions inside [MinRandOptimaPos, MaxRandOptimaPos] but not within [MinExclusiveRange, MaxExclusiveRange]
    # (4) Random OVERLAPPING positions, uniform inside [MinRandOptimaPos, MaxRandOptimaPos].
    #     Remember to also set SigmaPattern to 2.
    m = GNBG.ComponentPositioningMethod
    if m == 1:
        GNBG.Component_MinimumPosition = GNBG.MinCoordinate + (GNBG.MaxCoordinate - GNBG.MinCoordinate) * _rand(rng, o, D)
    elif m == 2:
        GNBG.Component_MinimumPosition = GNBG.MinRandOptimaPos + (GNBG.MaxRandOptimaPos - GNBG.MinRandOptimaPos) * _rand(rng, o, D)
    elif m == 3:
        # numbers in [MinRandOptimaPos, MinExclusiveRange)
        lower_range = GNBG.MinRandOptimaPos + (GNBG.MinExclusiveRange - GNBG.MinRandOptimaPos) * _rand(rng, o, D)
        # numbers in (MaxExclusiveRange, MaxRandOptimaPos]
        upper_range = GNBG.MaxExclusiveRange + (GNBG.MaxRandOptimaPos - GNBG.MaxExclusiveRange) * _rand(rng, o, D)
        # randomly choose whether to take from lower_range or upper_range
        selector = rng.randint(0, 2, size=o * D).reshape((o, D), order="F")
        GNBG.Component_MinimumPosition = selector * lower_range + (1 - selector) * upper_range
    elif m == 4:
        # GNBG.o overlapping minimum positions
        GNBG.Component_MinimumPosition = GNBG.MinRandOptimaPos + np.tile(
            (GNBG.MaxRandOptimaPos - GNBG.MinRandOptimaPos) * _rand(rng, 1, D), (o, 1))
    else:
        raise ValueError("Wrong number is chosen for GNBG.ComponentPositioningMethod.")

    # ------------------------------------------------------------------ #
    # Defining the minimum values of the components
    # ------------------------------------------------------------------ #
    GNBG.MinSigma = config.get("MinSigma", -99)
    GNBG.MaxSigma = config.get("MaxSigma", -98)
    GNBG.SigmaPattern = config.get("SigmaPattern", 1)
    # (1) A random sigma value for EACH component.
    # (2) A random sigma value for ALL components. Must be used for overlapping scenarios, or for
    #     instances with multiple global optima.
    # (3) Manually defined values for sigma.
    s = GNBG.SigmaPattern
    if s == 1:
        GNBG.ComponentSigma = GNBG.MinSigma + (GNBG.MaxSigma - GNBG.MinSigma) * _rand(rng, o, 1)[:, 0]
    elif s == 2:
        GNBG.ComponentSigma = GNBG.MinSigma + np.repeat((GNBG.MaxSigma - GNBG.MinSigma) * rng.random_sample(), o)
    elif s == 3:
        GNBG.ComponentSigma = np.asarray(config.get("ComponentSigma", [-1000.0, -950.0]), dtype=float)  # USER-DEFINED==>one value per component (length must equal GNBG.o)
        if GNBG.ComponentSigma.size != o:
            raise ValueError("SigmaPattern 3: the number of user-defined sigma values must equal GNBG.o.")
    else:
        raise ValueError("Wrong number is chosen for GNBG.SigmaPattern.")

    # ------------------------------------------------------------------ #
    # Diagonal elements of H for components (configuring condition number)
    # ------------------------------------------------------------------ #
    GNBG.H_pattern = config.get("H_pattern", 3)
    # (1) Condition number is 1, all diagonal elements of H are set to GNBG.H_value.
    # (2) Condition number is 1 for every component, but the diagonal value differs between components
    #     (uniform in [Lb_H, Ub_H]).
    # (3) Random condition number: each diagonal element is uniform in [Lb_H, Ub_H].
    # (4) Condition number is Ub_H/Lb_H: two randomly selected diagonal elements are set to Lb_H and Ub_H,
    #     the rest follow a symmetric Beta distribution (alpha = beta, 0 < alpha <= 1) scaled to [Lb_H, Ub_H].
    # (5) Condition number is Ub_H/Lb_H: a random permutation of linspace(Lb_H, Ub_H, Dimension) per component.
    h = GNBG.H_pattern
    if h == 1:
        GNBG.H_value = config.get("H_value", 1)
        GNBG.Component_H = GNBG.H_value * np.ones((o, D))
    elif h == 2:
        GNBG.Lb_H = config.get("Lb_H", 1)
        GNBG.Ub_H = config.get("Ub_H", 5)
        GNBG.Component_H = (GNBG.Lb_H + (GNBG.Ub_H - GNBG.Lb_H) * _rand(rng, o, 1)) * np.ones((o, D))
    elif h == 3:
        GNBG.Lb_H = config.get("Lb_H", 1)
        GNBG.Ub_H = config.get("Ub_H", 10 ** 5)
        GNBG.Component_H = GNBG.Lb_H + (GNBG.Ub_H - GNBG.Lb_H) * _rand(rng, o, D)
    elif h == 4:
        GNBG.Lb_H = config.get("Lb_H", 1)
        GNBG.Ub_H = config.get("Ub_H", 10 ** 5)
        GNBG.alpha = config.get("alpha", 0.2)   # alpha = beta = 1 gives a uniform distribution on [0, 1]
        GNBG.beta = GNBG.alpha  # alpha = beta because a symmetric distribution is needed
        GNBG.Component_H = GNBG.Lb_H + (GNBG.Ub_H - GNBG.Lb_H) * rng.beta(GNBG.alpha, GNBG.beta, size=(o, D))
        for ii in range(o):
            random_indices = rng.permutation(D)[:2]
            GNBG.Component_H[ii, random_indices[0]] = GNBG.Lb_H
            GNBG.Component_H[ii, random_indices[1]] = GNBG.Ub_H
    elif h == 5:
        GNBG.Lb_H = config.get("Lb_H", 1)
        GNBG.Ub_H = config.get("Ub_H", 10 ** 5)
        GNBG.H_Values = np.linspace(GNBG.Lb_H, GNBG.Ub_H, D)
        GNBG.Component_H = np.empty((o, D))
        for ii in range(o):
            GNBG.Component_H[ii, :] = GNBG.H_Values[rng.permutation(D)]
    else:
        raise ValueError("Wrong number is chosen for GNBG.H_pattern.")

    # ------------------------------------------------------------------ #
    # Parameters of transformation T (modality of components / basin local optima)
    # ------------------------------------------------------------------ #
    GNBG.MinMu = config.get("MinMu", 0.2)
    GNBG.MaxMu = config.get("MaxMu", 0.5)
    GNBG.MinOmega = config.get("MinOmega", 5)
    GNBG.MaxOmega = config.get("MaxOmega", 50)
    GNBG.localModalitySymmetry = config.get("localModalitySymmetry", 3)
    # 1 Unimodal, smooth, and regular components
    # 2 Multimodal symmetric components
    # 3 Multimodal asymmetric components
    # 4 Manually defined values
    l = GNBG.localModalitySymmetry
    if l == 1:
        GNBG.Mu = np.zeros((o, 2))
        GNBG.Omega = np.zeros((o, 4))
    elif l == 2:
        GNBG.Mu = np.tile(GNBG.MinMu + (GNBG.MaxMu - GNBG.MinMu) * _rand(rng, o, 1), (1, 2))
        GNBG.Omega = np.tile(GNBG.MinOmega + (GNBG.MaxOmega - GNBG.MinOmega) * _rand(rng, o, 1), (1, 4))
    elif l == 3:
        GNBG.Mu = GNBG.MinMu + (GNBG.MaxMu - GNBG.MinMu) * _rand(rng, o, 2)
        GNBG.Omega = GNBG.MinOmega + (GNBG.MaxOmega - GNBG.MinOmega) * _rand(rng, o, 4)
    elif l == 4:
        # USER-DEFINED==>one row per component: Mu has 2 columns, Omega has 4 columns.
        # (A single row is replicated for all components for convenience.)
        GNBG.Mu = np.broadcast_to(np.asarray(config.get("Mu", [[1.0, 1.0]]), float), (o,2)).copy()
        GNBG.Omega = np.broadcast_to(np.asarray(config.get("Omega", [[10.0, 10.0, 10.0, 10.0]]), float), (o,4)).copy()
    else:
        raise ValueError("Wrong number is chosen for GNBG.localModalitySymmetry.")

    # ------------------------------------------------------------------ #
    # Linearity of the basin of components
    # ------------------------------------------------------------------ #
    GNBG.MaxLambda = config.get("MaxLambda", 1)
    GNBG.MinLambda = config.get("MinLambda", 1)
    GNBG.LambdaConfigMethod = config.get("LambdaConfigMethod", 1)
    # 1 All lambda are set to GNBG.LambdaValue4ALL
    # 2 Randomly set lambda of each component in [MinLambda, MaxLambda]. Note that large ranges may
    #   result in the existence of invisible components.
    if GNBG.LambdaConfigMethod == 1:
        GNBG.LambdaValue4ALL = config.get("LambdaValue4ALL", 0.25)  # 0.5: linear basin; >0.5: super-linear basin; 0<value<0.5: sub-linear basin
        GNBG.lambda_ = GNBG.LambdaValue4ALL * np.ones(o)
    elif GNBG.LambdaConfigMethod == 2:
        GNBG.lambda_ = GNBG.MinLambda + (GNBG.MaxLambda - GNBG.MinLambda) * _rand(rng, o, 1)[:, 0]
    else:
        raise ValueError("Wrong number is chosen for GNBG.LambdaConfigMethod.")
    # `lambda` is a reserved word in Python; the same array is also exposed under the MATLAB name.
    setattr(GNBG, "lambda", GNBG.lambda_)

    # ------------------------------------------------------------------ #
    # Variable interaction structure and rotation matrices
    # ------------------------------------------------------------------ #
    GNBG.MinAngle = config.get("MinAngle", -np.pi)
    GNBG.MaxAngle = config.get("MaxAngle", np.pi)
    GNBG.Rotation = config.get("Rotation", 3)
    # (1) Without rotation
    # (2) Random rotation, fully connected, random angle for each plane of each component
    # (3) Random rotation, interactions defined randomly via connection probability ConnectionProbability
    #     (can differ per component) and random angles
    # (4) One random angle per component (fully connected, same angle for all planes in a component)
    # (5) Specified angle for all components (fully connected, same angle for all planes)
    # (6) Random angles generating a chain-like variable interaction structure
    # (7) Partially separable structure with user-defined group sizes and angles
    r = GNBG.Rotation
    GNBG.RotationMatrix = np.full((o, D, D), np.nan)
    upper_all = np.triu(np.ones((D, D), dtype=bool), 1)
    if r == 1:
        for ii in range(o):
            GNBG.RotationMatrix[ii] = np.eye(D)
    elif r == 2:
        for ii in range(o):
            GNBG.ThetaMatrix = np.zeros((D, D))
            _assign_upper(GNBG.ThetaMatrix, upper_all,
                          GNBG.MinAngle + (GNBG.MaxAngle - GNBG.MinAngle) * _rand(rng, int(upper_all.sum()), 1)[:, 0])
            GNBG.RotationMatrix[ii] = rotation(GNBG.ThetaMatrix, D)
    elif r == 3:
        GNBG.MinConProb = config.get("MinConProb", 0.75)  # For an identical ConnectionProbability for all components, set MinConProb == MaxConProb.
        GNBG.MaxConProb = config.get("MaxConProb", 0.75)
        GNBG.ConnectionProbability = GNBG.MinConProb + (GNBG.MaxConProb - GNBG.MinConProb) * _rand(rng, o, 1)[:, 0]
        for ii in range(o):
            GNBG.ThetaMatrix = np.zeros((D, D))
            upper_triangle = np.triu(_rand(rng, D, D) < GNBG.ConnectionProbability[ii], 1)
            _assign_upper(GNBG.ThetaMatrix, upper_triangle,
                          GNBG.MinAngle + (GNBG.MaxAngle - GNBG.MinAngle) * _rand(rng, int(upper_triangle.sum()), 1)[:, 0])
            GNBG.RotationMatrix[ii] = rotation(GNBG.ThetaMatrix, D)
    elif r == 4:
        GNBG.Angle = GNBG.MinAngle + (GNBG.MaxAngle - GNBG.MinAngle) * _rand(rng, o, 1)[:, 0]
        for ii in range(o):
            GNBG.ThetaMatrix = np.zeros((D, D))
            GNBG.ThetaMatrix[upper_all] = GNBG.Angle[ii]
            GNBG.RotationMatrix[ii] = rotation(GNBG.ThetaMatrix, D)
    elif r == 5:
        GNBG.Angle = np.broadcast_to(np.asarray(config.get("Angle", 1.48353),float),(o,)).copy()  # User-specified angle for all planes in all components
        for ii in range(o):
            GNBG.ThetaMatrix = np.zeros((D, D))
            GNBG.ThetaMatrix[upper_all] = GNBG.Angle[ii]
            GNBG.RotationMatrix[ii] = rotation(GNBG.ThetaMatrix, D)
    elif r == 6:
        for ii in range(o):
            GNBG.ThetaMatrix = np.zeros((D, D))
            idx = np.arange(D - 1)
            GNBG.ThetaMatrix[idx, idx + 1] = GNBG.MinAngle + (GNBG.MaxAngle - GNBG.MinAngle) * _rand(rng, D - 1, 1)[:, 0]
            GNBG.RotationMatrix[ii] = rotation(GNBG.ThetaMatrix, D)
    elif r == 7:
        # USER-DEFINED==>S: number and sizes of the groups of interacting variables (sum(S) <= Dimension).
        S = list(config.get("S", [10, 10, 10]))
        # USER-DEFINED==>Theta: rotation angle for each group in S (same length as S).
        Theta = list(config.get("Theta", [np.pi / 4, 3 * np.pi / 4, np.pi / 8]))
        if sum(S) > D or len(S) != len(Theta):
            raise ValueError("The sum of elements in S exceeds GNBG.Dimension, or the size of S and Theta are not equal.")
        for ii in range(o):
            GNBG.ThetaMatrix = np.zeros((D, D))
            all_vars = rng.permutation(D)
            group_start = 0
            for jj in range(len(S)):
                group_end = group_start + S[jj]
                group_vars = all_vars[group_start:group_end]
                for var1 in group_vars:
                    for var2 in group_vars:
                        if var1 < var2:  # only above the diagonal
                            # Can be replaced by a random angle: MinAngle + (MaxAngle-MinAngle)*rng.random_sample()
                            GNBG.ThetaMatrix[var1, var2] = Theta[jj]
                group_start = group_end
            GNBG.RotationMatrix[ii] = rotation(GNBG.ThetaMatrix, D)
    else:
        raise ValueError("Wrong number is chosen for GNBG.Rotation.")

    # ------------------------------------------------------------------ #
    # Parameters used for storing the results
    # ------------------------------------------------------------------ #
    global_optimum_id = int(np.argmin(GNBG.ComponentSigma))
    GNBG.OptimumValue = GNBG.ComponentSigma[global_optimum_id]
    GNBG.OptimumPosition = GNBG.Component_MinimumPosition[global_optimum_id, :]
    GNBG.FEhistory = np.empty(0, dtype=float) if config.get("_parameter_only", False) else np.full(GNBG.MaxEvals, np.inf)
    GNBG.FE = 0
    GNBG.AcceptanceReachPoint = np.inf
    GNBG.BestFoundResult = np.inf
    GNBG.BestAtFirstLine = np.nan
    GNBG.BestAtSecondLine = np.nan
    return GNBG
