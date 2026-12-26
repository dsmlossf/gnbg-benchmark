# SPDX-License-Identifier: GPL-3.0-only
# GNBG unified API; see LICENSE and NOTICE.md.
"""Shared, budget-aware interface for all registered benchmark editions."""
from dataclasses import dataclass
from typing import Callable
import operator
import numpy as np

class BudgetExhausted(ValueError):
    """Request would exceed the evaluation budget; nothing is consumed."""

def positive_int(value, name):
    if isinstance(value,(bool,np.bool_)):
        raise ValueError(f'{name} must be a positive integer')
    try: value=operator.index(value)
    except TypeError: raise ValueError(f'{name} must be a positive integer') from None
    if value < 1: raise ValueError(f'{name} must be a positive integer')
    return value

@dataclass(frozen=True)
class ProblemSpec:
    version: str
    function: int
    dimension: int
    lower: tuple
    upper: tuple
    budget: int
    acceptance: float
    instance_id: str
    targets: tuple = ()
    checkpoints: tuple = ()
    mode: str = 'static'
    name: str = ''
    def __post_init__(self):
        positive_int(self.dimension,'dimension');positive_int(self.budget,'budget')
        lo=np.asarray(self.lower,float);hi=np.asarray(self.upper,float)
        if lo.shape!=(self.dimension,) or hi.shape!=lo.shape or not (np.isfinite(lo).all() and np.isfinite(hi).all() and (lo<hi).all()):
            raise ValueError('invalid bounds')
        if not np.isfinite(self.acceptance) or self.acceptance<=0 or any(not np.isfinite(t) or t<=0 for t in self.targets):
            raise ValueError('invalid targets')
        if len(set(self.targets))!=len(self.targets): raise ValueError('duplicate targets')
    @property
    def function_id(self): return f'F{self.function:02d}'

class Problem:
    """A fresh run. objective(X, valid_mask, used_before) returns one value per row.

    Only evaluate/__call__ consume function evaluations. Instances are public research
    fixtures, not a security boundary. Do not access evaluator internals during search.
    """
    def __init__(self, spec: ProblemSpec, objective: Callable, *, optimum: float,
                 budget=None, seed=0, ranked_targets=(), pair=None, dynamics=None,
                 optimum_position=None):
        self.spec=spec;self._objective=objective
        self._optimum=float(optimum)
        if not np.isfinite(self._optimum):raise ValueError('invalid optimum')
        self._optimum_position=optimum_position
        self._budget=spec.budget if budget is None else positive_int(budget,'budget')
        self._sample_rng=np.random.default_rng(seed)
        self._seed=int(seed);self._ranked_targets=tuple(ranked_targets);self.pair=pair
        self.dynamics=dynamics;self._used=0;self._invalid=0
        self._best=float('inf');self._best_x=None
        self._raw=np.empty(self._budget,float);self._incumbent=np.empty(self._budget,float)
        self._hits={float(t):None for t in spec.targets}
        self._acceptance=None;self._strict_acceptance=None
    @property
    def version(self):return self.spec.version
    @property
    def function_id(self):return self.spec.function_id
    @property
    def dimension(self):return self.spec.dimension
    @property
    def budget(self):return self._budget
    @property
    def used(self):return self._used
    @property
    def evaluations(self):return self._used
    @property
    def remaining(self):return self.budget-self.used
    @property
    def lower_bounds(self):return np.array(self.spec.lower)
    @property
    def upper_bounds(self):return np.array(self.spec.upper)
    @property
    def bounds(self):return np.column_stack((self.lower_bounds,self.upper_bounds))
    @property
    def best_value(self):return self._best
    @property
    def best_position(self):return None if self._best_x is None else self._best_x.copy()
    @property
    def best_error(self):return abs(self._best-self._optimum)
    @property
    def history(self):return self._raw[:self.used].copy()
    @property
    def convergence(self):return self._incumbent[:self.used].copy()
    @property
    def error_history(self):return abs(self.convergence-self._optimum)
    def sample(self,n=None,*,rng=None):
        """Uniform points, without consuming evaluation budget."""
        rng=self._sample_rng if rng is None else rng
        shape=(self.dimension,) if n is None else (positive_int(n,'n'),self.dimension)
        return rng.uniform(self.lower_bounds,self.upper_bounds,size=shape)
    def evaluate(self,x):
        raw=np.asarray(x)
        if np.iscomplexobj(raw):raise ValueError('complex candidates are not supported')
        a=np.asarray(raw,float);single=a.ndim==1
        if single:a=a[None,:]
        if a.ndim!=2 or a.shape[1]!=self.dimension or len(a)==0:
            raise ValueError(f'expected shape ({self.dimension},) or (N,{self.dimension}) with N>0')
        if len(a)>self.remaining:raise BudgetExhausted(f'{len(a)} requested, {self.remaining} remaining')
        valid=np.isfinite(a).all(axis=1)&(a>=self.lower_bounds).all(axis=1)&(a<=self.upper_bounds).all(axis=1)
        y=np.asarray(self._objective(a,valid,self.used),float)
        if y.shape!=(len(a),) or not np.isfinite(y[valid]).all():
            raise FloatingPointError('benchmark returned an invalid result for a valid candidate')
        y=y.copy();y[~valid]=np.inf
        start=self.used;end=start+len(a)
        self._raw[start:end]=y
        incumbents=np.minimum.accumulate(np.minimum(y,self._best))
        self._incumbent[start:end]=incumbents
        j=int(np.argmin(y))
        if y[j]<self._best:self._best=float(y[j]);self._best_x=a[j].copy()
        error=np.abs(incumbents-self._optimum)
        for t,hit in self._hits.items():
            if hit is None:
                ii=np.flatnonzero(error<=t)
                if ii.size:self._hits[t]=start+int(ii[0])+1
        if self._acceptance is None:
            ii=np.flatnonzero(error<=self.spec.acceptance)
            if ii.size:self._acceptance=start+int(ii[0])+1
        if self._strict_acceptance is None:
            ii=np.flatnonzero(np.abs(y-self._optimum)<self.spec.acceptance)
            if ii.size:self._strict_acceptance=start+int(ii[0])+1
        self._used=end;self._invalid+=int((~valid).sum())
        return float(y[0]) if single else y
    __call__=evaluate
    def reference(self):
        """For validation/analysis ONLY, not for optimizer decisions."""
        pos=self._optimum_position
        return {'optimum_value':self._optimum,'position':None if pos is None else np.asarray(pos() if callable(pos) else pos).copy()}
    def summary(self):
        points=(tuple(sorted({max(1,round(self.budget*f)) for f in (.01,.03,.06,.1,.2,.5,1)}))
                if self.version=="GNBG-IV" else self.spec.checkpoints)
        checkpoints={str(c): (float(abs(self._incumbent[c-1]-self._optimum)) if c<=self.used and np.isfinite(self._incumbent[c-1]) else None)
                     for c in points if c<=self.budget}
        result=dict(version=self.version,function_id=self.function_id,dimension=self.dimension,instance_id=self.spec.instance_id,
                    budget=self.budget,evaluations=self.used,invalid=self._invalid,complete=self.remaining==0,
                    best_value=self._best if np.isfinite(self._best) else None,
                    best_error=self.best_error if np.isfinite(self.best_error) else None,
                    success=self._acceptance is not None if self.version in ('GNBG-III','GNBG-IV') else self._strict_acceptance is not None,
                    acceptance_fe=self._acceptance if self.version in ('GNBG-III','GNBG-IV') else self._strict_acceptance,
                    target_hits={str(t):h for t,h in self._hits.items()},
                    checkpoint_errors=checkpoints,seed=self._seed,mode=self.spec.mode,dynamic_mode=self.dynamics,
                    standard_budget=self.budget==self.spec.budget)
        if self.pair is not None:result['pair']=self.pair
        if self._ranked_targets:
            result['score']=float(np.mean([0 if self._hits[t] is None else np.clip(np.log(self.budget/max(self._hits[t],self.budget/100))/np.log(100),0,1) for t in self._ranked_targets]))
        return result
    def save_trace(self,path):
        # Standard portable run state; no padding for incomplete runs.
        np.savez_compressed(path,objective=self.history,incumbent=self.convergence,error=self.error_history,
                            best_position=self.best_position if self.best_position is not None else np.full(self.dimension,np.nan))
