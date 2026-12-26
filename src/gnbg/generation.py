# SPDX-License-Identifier: GPL-3.0-only
# GNBG unified API; see LICENSE and NOTICE.md.
"""Configurable original GNBG generator, using the shared classic evaluator."""
import hashlib,json
import numpy as np
from .engines.generator import benchmark_generator
from .engines.classic import Classic
from .problem import ProblemSpec,Problem,positive_int

CONFIG_KEYS=set('FirstPoint SecondPoint MaxEvals AcceptanceThreshold Dimension o MinCoordinate MaxCoordinate MinRandOptimaPos MaxRandOptimaPos MinExclusiveRange MaxExclusiveRange ComponentPositioningMethod MinSigma MaxSigma SigmaPattern ComponentSigma H_pattern H_value Lb_H Ub_H alpha MinMu MaxMu MinOmega MaxOmega localModalitySymmetry Mu Omega MaxLambda MinLambda LambdaConfigMethod LambdaValue4ALL MinAngle MaxAngle Rotation MinConProb MaxConProb Angle S Theta'.split())

def generate(dimension=30,components=1,seed=1,*,budget=500_000,config=None):
    """Generate a new GNBG instance, not a competition function.

    config uses the original GNBG parameter names; see docs/generator.md.
    Uses MT19937 RandomState. Default D=30,o=1 matches the supplied Python port.
    For multiple components choose independent positions unless explicitly set.
    """
    dimension=positive_int(dimension,'dimension');components=positive_int(components,'components')
    budget=positive_int(budget,'budget')
    cfg=dict(config or {})
    unknown=set(cfg)-CONFIG_KEYS
    if unknown:raise ValueError(f'unknown generator options: {sorted(unknown)}')
    for key,val in (('Dimension',dimension),('o',components),('MaxEvals',budget)):
        if key in cfg and cfg[key]!=val:raise ValueError(f'conflicting {key}; set the corresponding keyword argument')
        cfg[key]=val
    if components>1:cfg.setdefault('ComponentPositioningMethod',2)
    # The generator's original exclusive/inner ranges are independent options.
    if cfg.get('H_pattern',3)==4 and dimension<2:raise ValueError('H_pattern=4 requires dimension>=2')
    if cfg.get('ComponentPositioningMethod',4)==4 and components>1 and cfg.get('SigmaPattern',1)!=2:
        raise ValueError('overlapping components require SigmaPattern=2')
    cfg['_parameter_only']=True
    g=benchmark_generator(np.random.RandomState(seed),cfg)
    lo=np.full(dimension,g.MinCoordinate,float);hi=np.full(dimension,g.MaxCoordinate,float)
    if not np.all(lo<hi):raise ValueError('MinCoordinate must be below MaxCoordinate')
    fields=dict(centers=np.asarray(g.Component_MinimumPosition,float),sigma=np.asarray(g.ComponentSigma,float).reshape(components),
                weights=np.asarray(g.Component_H,float),mu=np.asarray(g.Mu,float),omega=np.asarray(g.Omega,float),
                power=np.asarray(g.lambda_,float),rotations=np.asarray(g.RotationMatrix,float),
                noise=0.,noise_field=False,dynamic_period=0,dynamic_shift=0.,
                shift_lower=lo,shift_upper=hi)
    if not all(np.isfinite(a).all() for a in fields.values()):raise ValueError('non-finite generated parameters')
    if (fields['weights']<=0).any() or (fields['power']<=0).any():raise ValueError('weights and exponents must be positive')
    if (fields['centers']<lo).any() or (fields['centers']>hi).any():raise ValueError('component centers outside domain')
    digest=hashlib.sha256()
    for name,value in sorted(fields.items()):
        arr=np.asarray(value)
        digest.update(name.encode());digest.update(str(arr.shape).encode());digest.update(arr.astype('<f8').tobytes())
    digest.update(lo.astype('<f8').tobytes());digest.update(hi.astype('<f8').tobytes())
    spec=ProblemSpec('GNBG-GENERATED',1,dimension,tuple(lo),tuple(hi),budget,float(g.AcceptanceThreshold),
                     'GNBG-GENERATED/sha256:'+digest.hexdigest(),(float(g.AcceptanceThreshold),),
                     tuple(sorted({int(c) for c in (g.FirstPoint,g.SecondPoint,budget) if 1<=c<=budget})),
                     name='Configurable original GNBG generator')
    engine=Classic(fields,seed)
    return Problem(spec,engine,optimum=g.OptimumValue,seed=seed,optimum_position=g.OptimumPosition)
