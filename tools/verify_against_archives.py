"""Produce golden regression vectors using archival source data/implementations.
Maintainer tool; run only against exact input archives with matching hashes.
"""
import argparse,json,sys,hashlib,importlib
from pathlib import Path
import numpy as np
from scipy.io import loadmat

def literal(x,g):
    # Scalar row-column calculation as in original fitness.m, not API vectorization.
    d,o=int(g['Dimension']),int(g['o'])
    c=np.asarray(g['Component_MinimumPosition'],float).reshape(o,d)
    R=np.asarray(g['RotationMatrix'],float).reshape(d,d,o)
    H=np.asarray(g['Component_H'],float).reshape(o,d)
    sigma=np.asarray(g['ComponentSigma'],float).reshape(o)
    power=np.asarray(g['lambda'],float).reshape(o)
    mu=np.asarray(g['Mu'],float).reshape(o,2);omega=np.asarray(g['Omega'],float).reshape(o,4)
    def T(z,a,b):
        z=np.array(z,float);out=z.copy()
        for sign,index in ((1,0),(-1,1)):
            mask=sign*z>0
            L=np.log(sign*z[mask])
            out[mask]=sign*np.exp(L+a[index]*(np.sin(b[2*index]*L)+np.sin(b[2*index+1]*L)))
        return out
    return np.array([min(sigma[k]+float(T((xx-c[k])@R[:,:,k].T,mu[k],omega[k])@np.diag(H[k])@T(R[:,:,k]@(xx-c[k]),mu[k],omega[k]))**power[k] for k in range(o)) for xx in x])

def main():
    p=argparse.ArgumentParser()
    for name in ('original','ii','iii','iv','out'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();rows=[];seed=1729
    for version,path in [('GNBG',a.original),('GNBG-II',a.ii),('GNBG-III',a.iii)]:
        if version=='GNBG-III':
            sys.path.insert(0,str(path.resolve()))
            fitness=importlib.import_module('fitness').fitness
            loader=importlib.import_module('gnbg_iii_competition_harness').load_gnbg_problem
        for f in range(1,25):
            source=next(path.glob(f'F{f}_*.mat')) if version=='GNBG-III' else path/f'f{f}.mat'
            g=loadmat(source,simplify_cells=True)['GNBG'];d=g['Dimension']
            x=np.vstack([np.asarray(g['OptimumPosition'],float).reshape(1,d),np.zeros((1,d)),
                         np.random.default_rng(100*f).uniform(g['MinCoordinate'],g['MaxCoordinate'],(8,d))])
            if version=='GNBG-III':
                np.random.seed(seed);y,_=fitness(x,loader(source))
            else:y=literal(x,g)
            rows.append(dict(version=version,function=f,dimension=d,seed=seed,x=x.tolist(),y=y.tolist()))
    # Verify the special F24 shift against archived scalar calls around FE=20000.
    source=next(a.iii.glob('F24_*.mat'));g=loader(source);g['FE']=19998
    np.random.seed(seed);np.random.randn(19998)
    x=np.random.default_rng(17).uniform(-100,100,(5,30));ys=[]
    for row in x:
        val,g=fitness(row[None,:],g);ys.append(float(val[0]))
    dynamic=dict(seed=seed,start=19998,x=x.tolist(),y=ys,position=np.asarray(g['OptimumPosition']).tolist())
    sys.path.insert(0,str(a.iv.resolve()))
    old=importlib.import_module('gnbg_iv')
    for d in (10,20,40):
        for f in range(1,25):
            q=old.Problem(f,d,budget=10);inst=q._ev._instance
            x=np.vstack((inst.centers[0],np.zeros(d),np.random.default_rng(100*f+d).uniform(-5,5,(8,d))))
            y=q(x)
            rows.append(dict(version='GNBG-IV',function=f,dimension=d,seed=seed,x=x.tolist(),y=y.tolist(),score=q.summary()['score']))
    a.out.write_text(json.dumps({'source':'archived GNBG/II scalar formula, GNBG-III Python fitness, GNBG-IV participant Problem','cases':rows,'dynamic_boundary':dynamic},separators=(',',':'))+'\n')
    print(f'{len(rows)} reference cases, {sum(len(r["y"]) for r in rows)} objective values')
if __name__=='__main__':main()
