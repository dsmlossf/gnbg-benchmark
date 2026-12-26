# SPDX-License-Identifier: GPL-3.0-only
# GNBG unified API; see LICENSE and NOTICE.md.
"""Edition registry: exact IDs, no silent replacement, explicit plugin registration."""
from dataclasses import dataclass
from collections.abc import Callable
from pathlib import Path
import hashlib,json,re,operator
from .problem import Problem,ProblemSpec,positive_int

DATA=Path(__file__).parent/'data'
def normalize_version(value):
    if not isinstance(value,str) or not value.strip():raise ValueError('version must be a non-empty string')
    n=value.strip().upper().replace('_','-')
    return 'GNBG' if n in ('GNBG-I','GNBG-1') else n

def normalize_function(value):
    if isinstance(value,str):
        if not re.fullmatch(r'F?\d+',value.upper()):raise ValueError('function must be an integer or Fnn')
        value=int(value.upper().removeprefix('F'))
    return positive_int(value,'function')

@dataclass(frozen=True)
class Edition:
    version:str
    specs:tuple[ProblemSpec,...]
    factory:Callable[...,Problem]
    release:str
    description:str=''
    def __post_init__(self):
        if normalize_version(self.version)!=self.version or not self.release:raise ValueError('invalid edition ID or release')
        if not self.specs or any(s.version!=self.version for s in self.specs):raise ValueError('spec version mismatch')
        keys={(s.function,s.dimension) for s in self.specs}
        if len(keys)!=len(self.specs):raise ValueError('duplicate edition configurations')

class Registry:
    def __init__(self):self._editions={}
    def register(self,edition):
        if not isinstance(edition,Edition):raise TypeError('expected Edition')
        if edition.version in self._editions:raise ValueError(f'edition {edition.version} already registered')
        self._editions[edition.version]=edition
    def get(self,version):
        key=normalize_version(version)
        try:return self._editions[key]
        except KeyError:raise KeyError(f'unknown edition {version!r}; available: {self.list_versions()}') from None
    def list_versions(self):return tuple(self._editions)
    def list_functions(self,version,dimension=None):
        if dimension is not None:dimension=positive_int(dimension,'dimension')
        return tuple(sorted({s.function for s in self.get(version).specs if dimension is None or s.dimension==dimension}))
    def list_dimensions(self,version,function=None):
        if function is not None:function=normalize_function(function)
        return tuple(sorted({s.dimension for s in self.get(version).specs if function is None or s.function==function}))
    def describe(self,version):
        e=self.get(version)
        return dict(version=e.version,release=e.release,description=e.description,functions=self.list_functions(version),
                    dimensions=self.list_dimensions(version),configurations=len(e.specs),budgets=sorted({s.budget for s in e.specs}))
    def load(self,version,function=1,dimension=None,**kwargs):
        e=self.get(version);f=normalize_function(function)
        ds=self.list_dimensions(version,f)
        if not ds:raise ValueError(f'{e.version} has no F{f:02}')
        if dimension is None:
            if len(ds)!=1:raise ValueError(f'dimension required; choose from {ds}')
            dimension=ds[0]
        dimension=positive_int(dimension,'dimension')
        if dimension not in ds:raise ValueError(f'{e.version} F{f:02} supports dimensions {ds}')
        spec=next(s for s in e.specs if s.function==f and s.dimension==dimension)
        p=e.factory(spec,**kwargs)
        if not isinstance(p,Problem) or p.spec!=spec:raise TypeError('factory must return Problem matching its registered spec')
        return p

def verify_file(path,expected):
    h=hashlib.sha256(path.read_bytes()).hexdigest()
    if h!=expected:raise RuntimeError(f'frozen instance hash mismatch: {path.name}')
    return h

def manifest():
    return json.loads((DATA/'manifest.json').read_text())['entries']

def verify_instances():
    files={e['file']:e['sha256'] for e in manifest()}
    for rel,digest in files.items():verify_file(DATA/rel,digest)
    return len(files)

def builtins():
    from .engines.classic import Classic
    from .engines.iv import IV
    import numpy as np
    reg=Registry();entries=manifest()
    ivproto=json.loads((DATA/'GNBG-IV'/'protocol_competition.json').read_text())
    descriptions={'GNBG':'2024 original 24-instance suite','GNBG-II':'2025 edition, frozen harder instances',
                  'GNBG-III':'2026 edition; F23 noisy, F24 dynamic','GNBG-IV':'2027 paired geometry competition; frozen smooth-core instances'}
    for v in descriptions:
        lookup={};specs=[]
        for e in entries:
            if e['version']!=v:continue
            f,d,b=e['function'],e['dimension'],e['budget']
            points=tuple(round(b*t) for t in (.01,.03,.06,.1,.2,.5,1)) if v=='GNBG-IV' else (
                (10000,50000,100000,150000,200000,250000,300000,350000,400000,450000,500000) if v=='GNBG-III' else (b,))
            targets=tuple(ivproto['targets']) if v=='GNBG-IV' else ((1e-1,1e-3,1e-5,1e-8) if v=='GNBG-III' else (e['acceptance'],))
            mode='dynamic' if e['dynamic_period'] else ('noisy' if e['noise'] else 'static')
            spec=ProblemSpec(v,f,d,tuple(e['lower']),tuple(e['upper']),b,e['acceptance'],
                             f'{v}/F{f:02}/D{d}/sha256:{e["sha256"]}',targets,points,mode,e['source_file'])
            specs.append(spec);lookup[(f,d)]=e
        def factory(spec,*,budget=None,seed=0,dynamic_mode='call_boundary',_lookup=lookup):
            try:seed=operator.index(seed)
            except TypeError:raise ValueError('seed must be an integer') from None
            if not 0<=seed<2**32:raise ValueError('seed must be in [0, 2**32-1]')
            e=_lookup[(spec.function,spec.dimension)];path=DATA/e['file'];verify_file(path,e['sha256'])
            if spec.version=='GNBG-IV':
                engine=IV(path,spec.function>12)
                # Reduced-budget IV checkpoints scale with the experimental budget.
                p=Problem(spec,engine,optimum=0,budget=budget,seed=seed,ranked_targets=ivproto['ranked_targets'],
                          pair=(spec.function-1)%12+1,optimum_position=engine.instance.centers[0])
                return p
            with np.load(path,allow_pickle=False) as z:fields={k:z[k].copy() for k in z.files}
            engine=Classic(fields,seed=seed,dynamic_mode=dynamic_mode)
            return Problem(spec,engine,optimum=float(fields['optimum']),budget=budget,seed=seed,
                           dynamics=dynamic_mode if spec.mode=='dynamic' else None,
                           optimum_position=engine.optimum_position if spec.mode=='dynamic' else fields['optimum_position'])
        reg.register(Edition(v,tuple(specs),factory,'competition-v1' if v=='GNBG-IV' else 'archive-v1',descriptions[v]))
    return reg
