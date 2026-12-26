# GNBG unified API integration (2026-12-26); distributed under GNU GPLv3.
# Adapted from upstream GNBG sources; original notices and prior license grants retained.
"""Original GNBG transformation and component objective (GNBG, II, III).

Based on the GPL GNBG generator Python port, Danial Yazdani (2023).
Canonical equation: min_k sigma_k + [sum_j H_kj T(R_k(x-c_k))_j^2]^lambda_k.
"""
import numpy as np

def transform(x,alpha,beta):
    y=np.array(x,float,copy=True)
    pos=x>0;neg=x<0
    z=np.log(x[pos]);y[pos]=np.exp(z+alpha[0]*(np.sin(beta[0]*z)+np.sin(beta[1]*z)))
    z=np.log(-x[neg]);y[neg]=-np.exp(z+alpha[1]*(np.sin(beta[2]*z)+np.sin(beta[3]*z)))
    return y

class Classic:
    def __init__(self, fields, seed=0, dynamic_mode='call_boundary'):
        self.f=fields
        self.centers=fields['centers'].copy()
        self.rng=np.random.RandomState(seed)
        self.period=int(fields['dynamic_period'])
        self.shift=float(fields['dynamic_shift'])
        self.noise=float(fields['noise'])
        self.noise_field=bool(fields['noise_field'])
        if dynamic_mode not in ('evaluation','call_boundary'):raise ValueError('unknown dynamic mode')
        self.mode=dynamic_mode
        self.changes=0
    def raw(self,x):
        f=self.f;out=[]
        for k in range(len(self.centers)):
            z=(x-self.centers[k])@f['rotations'][k].T
            t=transform(z,f['mu'][k],f['omega'][k])
            out.append(f['sigma'][k]+np.sum(f['weights'][k]*t*t,axis=1)**f['power'][k])
        return np.min(np.stack(out,axis=1),axis=1)
    def shift_centers(self):
        self.centers=np.clip(self.centers+self.shift*self.rng.randn(*self.centers.shape),self.f['shift_lower'],self.f['shift_upper'])
        self.changes+=1
    def optimum_position(self):
        return self.centers[int(np.argmin(self.f['sigma']))]
    def __call__(self,x,valid,used):
        y=np.full(len(x),np.inf)
        j=0
        while j<len(x):
            fe=used+j
            if self.period and fe>0 and fe%self.period==0 and (self.mode=='evaluation' or j==0):
                self.shift_centers()
            size=len(x)-j
            if self.period and self.mode=='evaluation':
                size=min(size,self.period-fe%self.period)
            sl=slice(j,j+size);good=valid[sl]
            v=np.full(size,np.inf)
            if good.any():v[good]=self.raw(x[sl][good])
            # Preserve reference draw order even for zero noise on GNBG-III.
            if self.noise_field:
                v[good]+=self.noise*self.rng.randn(size)[good]
            y[sl]=v;j+=size
        return y
