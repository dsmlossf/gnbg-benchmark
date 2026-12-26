# SPDX-License-Identifier: GPL-3.0-only
# GNBG unified API; see LICENSE and NOTICE.md.
import argparse,importlib,json,sys
from pathlib import Path
import gnbg
from .runner import run_experiment,random_search

def main(argv=None):
    p=argparse.ArgumentParser(description='GNBG unified benchmark API')
    sub=p.add_subparsers(dest='command',required=True)
    sub.add_parser('list')
    d=sub.add_parser('describe');d.add_argument('version')
    sub.add_parser('verify')
    l=sub.add_parser('license');l.add_argument('edition',nargs='?');l.add_argument('--text',action='store_true',help='show standard GPLv3 text')
    s=sub.add_parser('smoke');s.add_argument('version');s.add_argument('--function',default='1');s.add_argument('--dimension',type=int);s.add_argument('--budget',type=int,default=100)
    r=sub.add_parser('run');r.add_argument('version');r.add_argument('--algorithm',required=True,help='module:callable');r.add_argument('--name',required=True)
    r.add_argument('--dimensions',nargs='+',type=int);r.add_argument('--functions',nargs='+');r.add_argument('--runs',type=int);r.add_argument('--budget',type=int);r.add_argument('--out',required=True);r.add_argument('--traces',action='store_true');r.add_argument('--dynamic-mode',choices=['evaluation','call_boundary'],default='call_boundary')
    a=p.parse_args(argv)
    if a.command=='list':print('\n'.join(gnbg.list_versions()))
    elif a.command=='describe':print(json.dumps(gnbg.describe(a.version),indent=2))
    elif a.command=='license':
        if a.text and a.edition:p.error('--text applies to the common license, not a single edition')
        print(gnbg.license_text() if a.text else json.dumps(gnbg.license_info(a.edition),indent=2))
    elif a.command=='verify':print(f'{gnbg.verify_instances()} frozen files verified')
    elif a.command=='smoke':
        problem=gnbg.load(a.version,a.function,a.dimension,budget=a.budget)
        random_search(problem,problem.dimension,problem.bounds,problem.budget,0)
        print(json.dumps(problem.summary(),indent=2))
    elif a.command=='run':
        module,sep,name=a.algorithm.partition(':')
        if not sep:p.error('--algorithm must be module:callable')
        sys.path.insert(0,str(Path.cwd()))  # explicit user-supplied optimizer module
        fn=getattr(importlib.import_module(module),name)
        print(run_experiment(fn,version=a.version,algorithm_name=a.name,dimensions=a.dimensions,functions=a.functions,
                             runs=a.runs,budget=a.budget,out=a.out,traces=a.traces,dynamic_mode=a.dynamic_mode))
if __name__=='__main__':main()
