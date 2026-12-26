# SPDX-License-Identifier: GPL-3.0-only
# GNBG unified API; see LICENSE and NOTICE.md.
"""Independent runs and portable CSV/JSON results."""
import csv, hashlib, json
from pathlib import Path
import numpy as np
from .registry import normalize_version,normalize_function,DATA

def run_seed(version,algorithm,dimension,function,repeat):
    version=normalize_version(version);function=normalize_function(function)
    if version=='GNBG-III':return 100000+1000*function+repeat
    if version=='GNBG-IV':
        master=json.loads((DATA/'GNBG-IV'/'protocol_competition.json').read_text())['master_seed']
        payload=[master,dimension,(function-1)%12+1,algorithm,repeat]
    else:payload=['GNBG-API-v1',version,dimension,function,algorithm,repeat]
    payload=json.dumps(payload,sort_keys=True,separators=(',',':'),allow_nan=False)
    return 1+int.from_bytes(hashlib.sha256(payload.encode()).digest()[:8],'little')%(2**31-2)

from .algorithms import random_search
from .optimizer_registry import resolve_algorithm

class _Objective:
    """Public optimizer-facing interface; no access to benchmark metadata by design."""
    def __init__(self,problem):self._problem=problem
    @property
    def remaining(self):return self._problem.remaining
    @property
    def used(self):return self._problem.used
    def __call__(self,x):return self._problem(x)

def run_experiment(algorithm,*,version,dimensions=None,functions=None,runs=None,algorithm_name=None,
                   out,budget=None,traces=False,dynamic_mode='call_boundary'):
    import gnbg
    from .problem import positive_int
    version=normalize_version(version)
    legacy_callable = callable(algorithm)
    optimizer = resolve_algorithm(algorithm)
    algorithm = optimizer.function
    # Preserve legacy callable names (and therefore run seeds).
    algorithm_name=algorithm_name or (getattr(algorithm,'__name__','optimizer') if legacy_callable else optimizer.name)
    if not isinstance(algorithm_name,str) or not algorithm_name:raise ValueError('algorithm_name required')
    if runs is None:
        if version!='GNBG-IV':raise ValueError('specify runs for historical editions; no new official count imposed')
        runs=30
    runs=positive_int(runs,'runs')
    dimensions=tuple(gnbg.list_dimensions(version) if dimensions is None else dimensions)
    functions=tuple(gnbg.list_functions(version) if functions is None else map(normalize_function,functions))
    if not dimensions or not functions or len(set(dimensions))!=len(dimensions) or len(set(functions))!=len(functions):
        raise ValueError('select unique nonempty functions and dimensions')
    for d in dimensions:
        for f in functions:
            if d not in gnbg.list_dimensions(version,f):raise ValueError(f'unsupported configuration F{f:02} D{d}')
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    if traces:(out/'traces').mkdir()
    settings=dict(api_version=gnbg.__version__,numpy_version=np.__version__,version=version,algorithm=algorithm_name,
                  dimensions=dimensions,functions=functions,runs=runs,budget_override=budget,dynamic_mode=dynamic_mode,
                  optimizer=optimizer.provenance())
    (out/'settings.json').write_text(json.dumps(settings,indent=2)+'\n')
    columns=['algorithm','repeat','seed','version','function_id','dimension','instance_id','budget','evaluations','invalid',
             'complete','best_value','best_error','success','acceptance_fe','score','pair','mode','dynamic_mode','standard_budget',
             'target_hits','checkpoint_errors','status','error']
    with (out/'results.csv').open('w',newline='',encoding='utf-8') as file:
        writer=csv.DictWriter(file,fieldnames=columns);writer.writeheader()
        for d in dimensions:
            for f in functions:
                for r in range(1,runs+1):
                    seed=run_seed(version,algorithm_name,d,f,r)
                    p=gnbg.load(version,f,d,budget=budget,seed=seed,dynamic_mode=dynamic_mode)
                    status='ok';error=''
                    try:algorithm(_Objective(p),d,p.bounds,p.budget,seed)
                    except Exception as exc:status='failed';error=f'{type(exc).__name__}: {exc}'
                    if status=='ok' and p.remaining:status='incomplete'
                    row=p.summary();row.update(algorithm=algorithm_name,repeat=r,status=status,error=error)
                    for k in ('target_hits','checkpoint_errors'):row[k]=json.dumps(row[k],allow_nan=False)
                    writer.writerow(row);file.flush()
                    if traces:p.save_trace(out/'traces'/f'D{d}_{p.function_id}_R{r:03}.npz')
    return out/'results.csv'

def expected_running_time(hits,budgets):
    """Sum actual hit costs or full failed budgets / count of hits."""
    hits=list(hits);budgets=list(budgets)
    if len(hits)!=len(budgets) or not hits:raise ValueError('matching nonempty inputs required')
    success=sum(h is not None for h in hits)
    return sum(b if h is None else h for h,b in zip(hits,budgets))/success if success else float('inf')
