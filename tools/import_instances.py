"""Maintainer-only conversion: no MATLAB needed. Run with paths to extracted archives."""
import argparse, hashlib, json, re, shutil
from pathlib import Path
import numpy as np
from scipy.io import loadmat

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def convert(source, output):
    data=loadmat(source,simplify_cells=True)['GNBG']
    d,o=int(data['Dimension']),int(data['o'])
    corners=lambda x:np.broadcast_to(np.asarray(x,dtype=np.float64),(d,)).copy()
    r=np.asarray(data['RotationMatrix'],dtype=np.float64)
    r=r.reshape(d,d,o).transpose(2,0,1)
    fields=dict(dimension=d,components=o,lower=corners(data['MinCoordinate']),
                upper=corners(data['MaxCoordinate']),budget=int(data['MaxEvals']),
                acceptance=float(data['AcceptanceThreshold']),centers=np.asarray(data['Component_MinimumPosition'],dtype=np.float64).reshape(o,d),
                sigma=np.asarray(data['ComponentSigma'],dtype=np.float64).reshape(o),
                weights=np.asarray(data['Component_H'],dtype=np.float64).reshape(o,d),
                mu=np.asarray(data['Mu'],dtype=np.float64).reshape(o,2),
                omega=np.asarray(data['Omega'],dtype=np.float64).reshape(o,4),
                power=np.asarray(data['lambda'],dtype=np.float64).reshape(o),
                rotations=r,optimum=float(data['OptimumValue']),
                optimum_position=np.asarray(data['OptimumPosition'],dtype=np.float64).reshape(d),
                noise=float(data.get('NoiseLevel',0)),noise_field='NoiseLevel' in data,
                dynamic_shift=float(data.get('DynamicShift',0)),dynamic_period=int(data.get('DynamicPeriod',0)),
                shift_lower=corners(data.get('MinRandOptimaPos',data['MinCoordinate'])),
                shift_upper=corners(data.get('MaxRandOptimaPos',data['MaxCoordinate'])),
                first_point=int(data.get('FirstPoint',0)),second_point=int(data.get('SecondPoint',0)))
    np.savez_compressed(output,**fields)
    return fields

def main():
    p=argparse.ArgumentParser()
    for v in ['original','ii','iii','iv','out']: p.add_argument('--'+v,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    entries=[]
    for version,folder in [('GNBG',a.original),('GNBG-II',a.ii),('GNBG-III',a.iii)]:
        dest=a.out/version;dest.mkdir(exist_ok=True)
        for f in range(1,25):
            matches=sorted(folder.glob(f'F{f}_*.mat')) if version=='GNBG-III' else [folder/f'f{f}.mat']
            if len(matches)!=1: raise ValueError(f'ambiguous source: {version} F{f}: {matches}')
            source=matches[0];path=dest/f'F{f:02}.npz'
            fields=convert(source,path)
            entries.append(dict(version=version,function=f,dimension=fields['dimension'],budget=fields['budget'],
                                lower=fields['lower'].tolist(),upper=fields['upper'].tolist(),
                                acceptance=fields['acceptance'],file=str(path.relative_to(a.out)),sha256=sha(path),
                                source_file=source.name,source_sha256=sha(source),
                                noise=fields['noise'],dynamic_period=fields['dynamic_period']))
    protocol=json.loads((a.iv/'protocol_competition.json').read_text())
    hashes=json.loads((a.iv/'original_manifest.json').read_text())['instance_hashes']
    dest=a.out/'GNBG-IV';dest.mkdir(exist_ok=True)
    for d in protocol['dimensions']:
        for pair in range(1,13):
            src=f'instances/dimension_{d}/pair{pair:02d}.npz';source=a.iv/src
            if sha(source)!=hashes[src]: raise ValueError(f'IV original hash mismatch: {src}')
            path=dest/f'D{d}_pair{pair:02d}.npz';shutil.copyfile(source,path)
            for f in (pair,pair+12):
                entries.append(dict(version='GNBG-IV',function=f,dimension=d,budget=protocol['budget_multiplier']*d,
                                    lower=[-5.]*d,upper=[5.]*d,acceptance=1e-6,file=str(path.relative_to(a.out)),
                                    sha256=sha(path),source_file=src,source_sha256=hashes[src],
                                    noise=0,dynamic_period=0))
    (a.out/'manifest.json').write_text(json.dumps({'schema_version':1,'entries':entries},indent=2)+'\n')
    for name in ['protocol_competition.json','original_manifest.json','protocol_research.json','parameter_matrix.json']:
        shutil.copyfile(a.iv/name,dest/name)
    print(f'{len(entries)} configurations, {len({e["file"] for e in entries})} frozen files')
if __name__=='__main__':main()
