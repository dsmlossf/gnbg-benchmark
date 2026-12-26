# GNBG-IV API integration (2026-12-26); GNU GPLv3, see root LICENSE and NOTICE.md.
# Lead designer: Rohit Salgotra; prior attribution and archived routines retained.
"""Frozen GNBG-IV evaluator. Exact archived objective and geometry routines."""
import json
import numpy as np
from .iv_generator import Instance
from .geometry_map import VolumeTwist,Twist

def load_instance(path):
    with np.load(path,allow_pickle=False) as z:
        m=json.loads(str(z['metadata']))
        phi=VolumeTwist.__new__(VolumeTwist);phi.dimension=m['dimension'];phi.bounds=(-5.,5.)
        phi.twists=[Twist(tuple(t['pair']),np.array(t['center']),t['radius'],np.array(t['protected_t']),t['strength'],t['normalization']) for t in m['twists']]
        return Instance(m['spec'],m['dimension'],z['centers'].copy(),z['rotations'].copy(),z['weights'].copy(),m['normalizer'],phi)

class IV:
    def __init__(self,path,warped):
        self.instance=load_instance(path);self.warped=warped
    def __call__(self,x,valid,used):
        y=np.full(len(x),np.inf)
        if valid.any():y[valid]=self.instance(x[valid],self.warped)
        return y
