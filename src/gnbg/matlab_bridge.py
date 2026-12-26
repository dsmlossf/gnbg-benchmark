# SPDX-License-Identifier: GPL-3.0-only
# GNBG unified API; see LICENSE and NOTICE.md.
"""Very small Python bridge with only Python built-in types across the boundary."""
import json
import numpy as np
from . import load,list_versions,list_functions,list_dimensions,describe,generate

class Handle:
    def __init__(self,problem):self._problem=problem
    def evaluate(self,rows):
        a=np.asarray(rows,dtype=float)
        return np.atleast_1d(self._problem.evaluate(a)).tolist()
    def sample(self,n):return self._problem.sample(int(n)).tolist()
    def bounds(self):return self._problem.bounds.tolist()
    def used(self):return self._problem.used
    def remaining(self):return self._problem.remaining
    def budget(self):return self._problem.budget
    def dimension(self):return self._problem.dimension
    def summary_json(self):return json.dumps(self._problem.summary(),allow_nan=False)
    def trace(self,path):self._problem.save_trace(path)

def create(version,function,dimension,budget=None,seed=0,dynamic_mode='call_boundary'):
    return Handle(load(str(version),int(function),int(dimension),budget=None if budget is None else int(budget),
                       seed=int(seed),dynamic_mode=str(dynamic_mode)))

def create_generated(dimension,components,budget,seed):
    return Handle(generate(int(dimension),int(components),int(seed),budget=int(budget)))

def list_versions_json():return json.dumps(list_versions())
def describe_json(version):return json.dumps(describe(str(version)))
