# Original GNBG configurable generator

The Python port of the original generator is extended with explicit configuration instead of editing source code. It shares the classic objective with GNBG, GNBG-II and GNBG-III. The default single-component instance preserves the original port's options and RandomState draw order; multi-component calls use independent positions unless configured otherwise.

`generate(dimension=30, components=1, seed=1, budget=500000, config=None)`

| Parameter family | Config keys and choices |
|---|---|
| Coordinates | MinCoordinate, MaxCoordinate, MinRandOptimaPos, MaxRandOptimaPos |
| Center positioning | ComponentPositioningMethod: 1 domain, 2 inner range, 3 exclusive middle, 4 overlap; MinExclusiveRange, MaxExclusiveRange |
| Depths | SigmaPattern: 1 individual random, 2 shared random, 3 manual; MinSigma, MaxSigma, ComponentSigma |
| Conditioning | H_pattern: 1 uniform, 2 per-component scale, 3 uniform random diagonal, 4 symmetric beta with extremes, 5 permuted spectrum; H_value, Lb_H, Ub_H, alpha |
| Modality/symmetry | localModalitySymmetry: 1 smooth, 2 symmetric, 3 asymmetric, 4 manual; MinMu, MaxMu, MinOmega, MaxOmega, Mu, Omega |
| Basin growth | LambdaConfigMethod: 1 fixed, 2 random; LambdaValue4ALL, MinLambda, MaxLambda |
| Rotation | Rotation: 1 identity, 2 full random, 3 random interactions, 4 common random angle per component, 5 specified angle, 6 chain, 7 partially separable; MinAngle, MaxAngle, MinConProb, MaxConProb, Angle, S (group sizes), Theta (group angles) |
| Reporting | AcceptanceThreshold, FirstPoint, SecondPoint |

`Dimension`, `o`, and `MaxEvals` are available through the corresponding top-level keywords; conflicting config values are rejected. Manual component sigma must have one value per component; Mu and Omega can be a row or per-component matrices. S and Theta are same-length sequences with total group size at most the dimension. Overlapping multi-component positions require SigmaPattern=2. H pattern 4 requires dimension at least 2.

Example:

```python
import gnbg
p = gnbg.generate(20, 3, seed=17, config={
    "ComponentPositioningMethod": 2,
    "SigmaPattern": 3, "ComponentSigma": [-100,-95,-90],
    "H_pattern": 5, "Lb_H": 1, "Ub_H": 1000,
    "localModalitySymmetry": 1,
    "Rotation": 7, "S": [5,5,5,5], "Theta": [0.4,0.5,0.6,0.7]
})
```

Generation uses NumPy MT19937 and a content-based instance ID. Repeated identical settings reproduce the same Python instance on the tested stack. No guarantee is made of cross-language random generator equality or bitwise equality across all NumPy/BLAS versions. The generator is for continuous box-constrained original GNBG, not the GNBG-IV research geometry generator or future noisy/dynamic generator extensions.
