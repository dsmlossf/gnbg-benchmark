# GNBG-IV API integration (2026-12-26); GNU GPLv3, see root LICENSE and NOTICE.md.
# Lead designer: Rohit Salgotra; prior attribution and archived routines retained.
"""NEW GNBG-IV paired-12 DESIGN prototype, not the frozen quadratic suite.
Smooth-core power/transform are explicit GNBG extensions, not original equations.
No optimizer implementations or optimization experiments are included.
"""
from dataclasses import dataclass
from pathlib import Path
import hashlib,json,sys
import numpy as np
ROOT=Path(__file__).resolve().parent
from .geometry_map import VolumeTwist

TRANSFORMS={
 'N': {'mu':[0.,0.], 'omega':[0.,0.,0.,0.]},
 'S1':{'mu':[.01,.01],'omega':[3.,7.,3.,7.]},
 'S2':{'mu':[.025,.025],'omega':[4.,8.,4.,8.]},
 'A1':{'mu':[.03,.005],'omega':[4.,8.,4.,8.]},
 'A2':{'mu':[.015,.025],'omega':[6.,12.,3.,9.]},
}
# Every row specifies a different parameter configuration, not just another seed.
# q_k = T(R(x-c))^T H T(R(x-c)); all H have arithmetic-mean diagonal one.
def cycle(a,m):return [a[k%len(a)] for k in range(m)]
def row(i,group,m,kappa,lam,R,T,s,depth,layout,seed):
 return dict(id=f'F{i:02d}',warped_id=f'F{i+12:02d}',group=group,components=m,kappa=cycle(kappa,m),lambda_=cycle(lam,m),rotation=cycle(R,m),transform=cycle(T,m),scales=cycle(s,m),offsets=depth,layout=layout,seed=seed,core_tau=.01,transform_delta=.1,warp_strength=1.5)
ROWS=[
 row(1,'single-component',1,[1e2],[1],['I'],['N'],[1],[0],'spread',741001),
 row(2,'single-component',1,[1e4],[.75],['B'],['S1'],[1],[0],'spread',741002),
 row(3,'single-component',1,[1e6],[1.5],['Q'],['A1'],[1],[0],'spread',741003),
 row(4,'component-competition',3,[1e2],[1],['Q'],['N'],[1],[0,.5,1],'spread',741004),
 row(5,'component-competition',5,[1e2,1e4],[.5,1.5],['C','B'],['S1','S2'],[1],[0,.25,.5,.75,1],'spread',741005),
 row(6,'component-competition',10,[1e2,1e4,1e6],[.35,1,2],['Q'],['S2','A2'],[1,.5,2],[0]+[.1*k for k in range(1,10)],'spread',741006),
 row(7,'asymmetric-growth',1,[1e3],[.35],['C'],['A2'],[1],[0],'spread',741007),
 row(8,'asymmetric-growth',3,[1e2,1e4,1e6],[.35,1,2],['I','B','Q'],['N','S1','A1'],[1],[0,.5,1],'spread',741008),
 row(9,'asymmetric-growth',5,[1e4,1e3,1e2,1e3,1e2],[.5,.75,1,1.5,2],['Q','B','C','I','Q'],['A2','S1','S2','A1','N'],[2,.5,.5,.5,.5],[0,.001,.002,.003,.004],'cluster',741009),
 row(10,'near-optimal-decoys',5,[1e4,1e2,1e2,1e2,1e2],[1],['Q'],['N'],[4,.25,.25,.25,.25],[0,.001,.002,.003,.004],'separated',741010),
 row(11,'near-optimal-decoys',10,[1e2,1e4,1e6],[.35,.75,1,1.5,2],['Q'],['S2','A1'],[4]+[.5]*9,[0]+[.002*k for k in range(1,10)],'separated',741011),
 row(12,'near-optimal-decoys',10,[1,1e2,1e4,1e6],[.35,.75,1.25,2],['I','C','B','Q'],['N','S1','A1','A2'],[.5,1,2,4],[0]+[.01*k for k in range(1,10)],'spread',741012),
]

def rng_for(seed,d,stream):return np.random.default_rng(np.random.SeedSequence([seed,d,stream]))
def rotation(mode,d,seed,k):
 if mode=='I':return np.eye(d)
 if mode=='Q':
  q,r=np.linalg.qr(rng_for(seed,d,1000+k).normal(size=(d,d)));return q*np.where(np.diag(r)>=0,1.,-1.)[None,:]
 R=np.eye(d);angle=np.pi/12 if mode=='C' else np.pi/6
 pairs=[(i,i+1) for i in range(d-1)] if mode=='C' else [(i,j) for start in range(0,d,5) for i in range(start,min(start+5,d)) for j in range(i+1,min(start+5,d))]
 for i,j in pairs:
  old=R[[i,j]].copy();R[i]=np.cos(angle)*old[0]-np.sin(angle)*old[1];R[j]=np.sin(angle)*old[0]+np.cos(angle)*old[1]
 return R

def transform(z,profile,delta=.1):
 p=TRANSFORMS[profile];mu=np.where(z>=0,p['mu'][0],p['mu'][1]);w1=np.where(z>=0,p['omega'][0],p['omega'][2]);w2=np.where(z>=0,p['omega'][1],p['omega'][3])
 u=.5*np.log1p((z/delta)**2);E=mu*(np.sin(w1*u)+np.sin(w2*u));return z*np.exp(E)
def transform_derivative(z,profile,delta=.1):
 p=TRANSFORMS[profile];mu=np.where(z>=0,p['mu'][0],p['mu'][1]);w1=np.where(z>=0,p['omega'][0],p['omega'][2]);w2=np.where(z>=0,p['omega'][1],p['omega'][3]);u=.5*np.log1p((z/delta)**2)
 E=mu*(np.sin(w1*u)+np.sin(w2*u));ze=mu*(w1*np.cos(w1*u)+w2*np.cos(w2*u))*z*z/(delta*delta+z*z)
 return np.exp(E)*(1+ze)
def power(q,lam,tau=.01):return tau/lam*np.expm1(lam*np.log1p(q/tau))

@dataclass
class Instance:
 spec:dict
 d:int
 centers:np.ndarray
 rotations:np.ndarray
 weights:np.ndarray
 normalizer:float
 phi:VolumeTwist
 def raw(self,x):
  x=np.atleast_2d(x);out=[]
  for k in range(self.spec['components']):
   z=(x-self.centers[k])@self.rotations[k].T;t=transform(z,self.spec['transform'][k]);q=np.sum(t*t*self.weights[k],axis=1)
   out.append(self.spec['scales'][k]*power(q,self.spec['lambda_'][k]))
  return np.stack(out,axis=1)
 def components(self,x):return np.array(self.spec['offsets'])+self.raw(x)/self.normalizer
 def __call__(self,x,warped=False):
  x=np.atleast_2d(x)
  if np.any(~np.isfinite(x)) or np.any(abs(x)>5):raise ValueError('outside canonical domain')
  return self.components(self.phi(x) if warped else x).min(axis=1)
 def hessian(self,k):return 2*self.spec['scales'][k]/self.normalizer*(self.rotations[k].T@np.diag(self.weights[k])@self.rotations[k])

def make(spec,d):
 if d<2:raise ValueError('D>=2')
 m=spec['components'];rng=rng_for(spec['seed'],d,0)
 if spec['layout']=='spread':centers=rng.uniform(-2,2,(m,d))
 elif spec['layout']=='cluster':
  c0=rng.uniform(-1,1,d);centers=c0+rng.uniform(-.5,.5,(m,d));centers[0]=c0
 else:
  c0=rng.choice([-2.5,2.5],d);centers=-c0+rng.uniform(-.5,.5,(m,d));centers[0]=c0
 # Only degeneracy rejection, with finite attempts. No optimizer-based seed selection.
 for attempt in range(1000):
  dist=np.linalg.norm(centers[:,None]-centers[None,:],axis=-1)+np.eye(m)*1e9
  if m==1 or dist.min()>=.05*np.sqrt(d):break
  if spec['layout']=='spread':centers=rng.uniform(-2,2,(m,d))
  elif spec['layout']=='cluster':centers=c0+rng.uniform(-.5,.5,(m,d));centers[0]=c0
  else:centers=-c0+rng.uniform(-.5,.5,(m,d));centers[0]=c0
 else:raise ValueError('center generation failed after 1000 attempts')
 Rs=np.stack([rotation(mode,d,spec['seed'],k) for k,mode in enumerate(spec['rotation'])]);hs=[]
 for kap in spec['kappa']:
  h=np.geomspace(1,kap,d);hs.append(h/h.mean())
 inst=Instance(spec,d,centers,Rs,np.array(hs),1.,VolumeTwist(centers,strength=1.5))
 if m>1:
  cross=inst.raw(centers);np.fill_diagonal(cross,np.inf);inst.normalizer=float(cross.min()/4)
  if not np.isfinite(inst.normalizer) or inst.normalizer<=0:raise ValueError('invalid cross-component normalizer')
 return inst

if __name__=='__main__':
 (ROOT/'parameter_matrix.json').write_text(json.dumps({'status':'paired12_new_design_draft_not_frozen_not_old_campaign','power':'smooth-core extension','transform':'smooth-core monotone extension','profiles':TRANSFORMS,'rows':ROWS},indent=2))
 print('12 configurations specified; 24 evaluator functions via base/warped pairing.')
