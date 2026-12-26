# GNBG-IV API integration (2026-12-26); GNU GPLv3, see root LICENSE and NOTICE.md.
# Lead designer: Rohit Salgotra; prior attribution and archived routines retained.
"""NEW DESIGN: boundary-protected, center-fixing, unit-Jacobian twist extension.

Analytic coordinate maps only; this is not a new optimizer or novelty proof.
"""
from dataclasses import dataclass
import numpy as np


@dataclass
class Twist:
    pair: tuple
    center: np.ndarray
    radius: float
    protected_t: np.ndarray
    strength: float
    normalization: float

    def shape(self,t):
        return t*np.maximum(1.-t,0.)**4 * np.prod(
            (t[...,None]-self.protected_t)**2,axis=-1)

    def apply(self,x,inverse=False):
        y=np.array(x,dtype=float,copy=True)
        if self.strength==0.:return y  # exact numerical identity for the sham control
        z=y[:,self.pair]-self.center
        t=np.sum(z*z,axis=1)/self.radius**2
        # On the active pair disk both pair coordinates lie strictly inside
        # [-4.5,4.5], so their boundary factors are identically one.
        # The other coordinates are fixed by this planar rotation.
        width=.1/x.shape[1]
        v=np.clip((np.abs(y)-(5.-2*width))/width,0.,1.)
        smooth=1.-(10*v**3-15*v**4+6*v**5)
        boundary_factor=np.prod(smooth,axis=1)
        angle=self.strength*self.shape(t)/self.normalization*boundary_factor
        angle=np.where(t<1.,angle,0.)
        if inverse:angle=-angle
        c,s=np.cos(angle),np.sin(angle)
        y[:,self.pair[0]]=np.where(angle!=0.,self.center[0]+c*z[:,0]-s*z[:,1],y[:,self.pair[0]])
        y[:,self.pair[1]]=np.where(angle!=0.,self.center[1]+s*z[:,0]+c*z[:,1],y[:,self.pair[1]])
        return y


class VolumeTwist:
    def __init__(self,centers,bounds=(-5.,5.),strength=1.5,pairs=None):
        centers=np.asarray(centers,dtype=float)
        self.dimension=centers.shape[1]
        self.bounds=bounds
        pairs=pairs or [(i,i+1) for i in range(self.dimension-1)]
        self.twists=[]
        for pair in pairs:
            p=centers[0,list(pair)]
            margin=float(np.min(np.minimum(p-bounds[0],bounds[1]-p)))
            if margin<=0:raise ValueError('global center must be strictly inside box')
            radius=min(1.5,.8*margin)
            t=np.sum((centers[1:,list(pair)]-p)**2,axis=1)/radius**2
            t=t[t<1.]
            twist=Twist(tuple(pair),p.copy(),radius,t,strength,1.)
            # A fixed positive normalization alters amplitude only, not any
            # inverse/Jacobian/volume guarantee. It approximates max shape.
            twist.normalization=float(np.max(twist.shape(np.linspace(0,1,4001))))
            if twist.normalization<=0:raise ValueError('degenerate shape')
            self.twists.append(twist)

    def __call__(self,x,inverse=False):
        a=np.asarray(x,dtype=float);single=a.ndim==1;y=np.atleast_2d(a)
        if y.shape[1]!=self.dimension:raise ValueError('dimension mismatch')
        for twist in reversed(self.twists) if inverse else self.twists:
            y=twist.apply(y,inverse=inverse)
        return y[0] if single else y
