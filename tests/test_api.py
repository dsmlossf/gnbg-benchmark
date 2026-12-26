import json,tempfile,unittest
from pathlib import Path
import numpy as np
import gnbg
from gnbg import Problem,ProblemSpec,Edition,Registry,BudgetExhausted
from gnbg.runner import run_experiment,random_search,run_seed,expected_running_time
from gnbg.matlab_bridge import create,create_generated
VECTORS=json.loads((Path(__file__).parent/'reference_vectors.json').read_text())

class TestAPI(unittest.TestCase):
    def test_licensing(self):
        policy=gnbg.license_info()
        self.assertEqual(tuple(policy["editions"]),gnbg.list_versions())
        self.assertIn("GPLv3",policy["common_license_policy"])
        self.assertEqual(gnbg.license_info("GNBG-I")["edition"],"GNBG")
        self.assertIn("release authority confirmed",gnbg.license_info("GNBG-IV")["status"])
        self.assertEqual(policy["license_expression"],"GPL-3.0-only")
        self.assertEqual(gnbg.license_info("GNBG-III")["license_expression"],"GPL-3.0-only")
        self.assertIn("GNU GENERAL PUBLIC LICENSE",gnbg.license_text())
        with self.assertRaises(KeyError):gnbg.license_info("EXAMPLE")
    def test_catalog(self):
        self.assertEqual(gnbg.list_versions(),('GNBG','GNBG-II','GNBG-III','GNBG-IV'))
        self.assertEqual(gnbg.verify_instances(),108)
        self.assertEqual(sum(gnbg.describe(v)['configurations'] for v in gnbg.list_versions()),144)
        for v in gnbg.list_versions():self.assertEqual(gnbg.list_functions(v),tuple(range(1,25)))
        self.assertEqual(gnbg.list_dimensions('GNBG-IV'),(10,20,40))
        for v in ('GNBG','GNBG-II','GNBG-III'):self.assertEqual(gnbg.list_dimensions(v),(30,))
        for d in (5,30,80):
            with self.assertRaises(ValueError):gnbg.load('GNBG-IV',1,d)
        with self.assertRaises(ValueError):gnbg.load('GNBG-IV')
        self.assertEqual(gnbg.load('GNBG-I','F01').version,'GNBG')
    def test_reference_regression_all(self):
        max_abs=0.;max_relative=0.
        for case in VECTORS['cases']:
            with self.subTest(version=case['version'],f=case['function'],d=case['dimension']):
                p=gnbg.load(case['version'],case['function'],case['dimension'],budget=len(case['y']),seed=case['seed'])
                y=p(case['x']);ref=np.array(case['y'])
                np.testing.assert_allclose(y,ref,rtol=5e-12,atol=1e-9)
                self.assertEqual(p.used,len(ref));self.assertEqual(p.remaining,0)
                if p.version=='GNBG-IV':self.assertAlmostEqual(p.summary()['score'],case['score'],places=13)
                max_abs=max(max_abs,float(np.max(abs(y-ref))))
                max_relative=max(max_relative,float(np.max(abs(y-ref)/np.maximum(1.,abs(ref)))))
        print(f'All reference vectors: max abs discrepancy {max_abs:.3g}, scaled relative {max_relative:.3g}')
    def test_budget_shape_and_invalid(self):
        for v in gnbg.list_versions():
            d=gnbg.list_dimensions(v)[0];p=gnbg.load(v,1,d,budget=3)
            for invalid in (np.zeros((4,d)),np.zeros(d+1),np.zeros((2,2,d)),np.zeros((0,d))):
                with self.assertRaises(ValueError):p(invalid)
                self.assertEqual(p.used,0)
            self.assertTrue(np.isinf(p(np.full(d,np.nan))))
            self.assertTrue(np.isinf(p(p.upper_bounds+1)))
            self.assertIsInstance(p(p.sample()),float);self.assertEqual(p.summary()['invalid'],2)
            self.assertEqual(p.remaining,0)
            with self.assertRaises(BudgetExhausted):p(np.zeros(d))
    def test_known_optima(self):
        for case in VECTORS['cases']:
            if case['version']=='GNBG-III' and case['function']==23:continue
            p=gnbg.load(case['version'],case['function'],case['dimension'],budget=1)
            ref=p.reference()
            self.assertAlmostEqual(p(ref['position']),ref['optimum_value'],delta=1e-8)
    def test_population_equivalence(self):
        for v,f,d in [('GNBG',12,30),('GNBG-II',23,30),('GNBG-III',23,30),('GNBG-IV',24,40)]:
            a=gnbg.load(v,f,d,budget=30,seed=19);b=gnbg.load(v,f,d,budget=30,seed=19)
            x=a.sample(30);np.testing.assert_allclose(a(x),[b(r) for r in x],rtol=5e-12,atol=1e-9)
    def test_dynamic_boundary(self):
        c=VECTORS['dynamic_boundary'];s=c['start'];x=np.array(c['x']);ref=c['y']
        a=gnbg.load('GNBG-III',24,30,budget=s+len(x),seed=c['seed'],dynamic_mode='evaluation')
        b=gnbg.load('GNBG-III',24,30,budget=s+len(x),seed=c['seed'])
        for p in (a,b):p(np.full((s,30),np.nan))
        np.testing.assert_allclose(a(x),ref,rtol=5e-12,atol=1e-9)
        np.testing.assert_allclose([b(row) for row in x],ref,rtol=5e-12,atol=1e-9)
        np.testing.assert_allclose(a.reference()['position'],c['position'])
        legacy=gnbg.load('GNBG-III',24,30,budget=s+len(x),seed=c['seed'])
        self.assertEqual(legacy.summary()['dynamic_mode'],'call_boundary')
        legacy(np.full((s,30),np.nan));np.testing.assert_allclose(legacy(x[:2]),ref[:2]);np.testing.assert_allclose(legacy(x[2:]),ref[2:])
    def test_generator(self):
        a=gnbg.generate(10,3,seed=7,budget=8);b=gnbg.generate(10,3,seed=7,budget=8)
        self.assertEqual(a.spec.instance_id,b.spec.instance_id)
        x=a.sample(7);np.testing.assert_array_equal(a(x),b(x))
        self.assertAlmostEqual(a(a.reference()['position']),a.reference()['optimum_value'])
        for rot in range(1,8):
            cfg={'Rotation':rot,'H_pattern':5,'localModalitySymmetry':2}
            if rot==7:cfg.update(S=[2,3],Theta=[0.2,0.4])
            a=gnbg.generate(6,2,seed=9,budget=1,config=cfg)
            self.assertTrue(np.isfinite(a(a.sample())))
        with self.assertRaises(ValueError):gnbg.generate(config={'bad':42})
    def test_extension(self):
        r=Registry();s=ProblemSpec('GNBG-V',1,2,(-1.,-1.),(1.,1.),10,1e-8,'example',(1e-8,),(10,))
        def factory(spec,**kwargs):
            return Problem(spec,lambda x,valid,used:np.sum(x*x,axis=1),optimum=0,**kwargs)
        edition=Edition('GNBG-V',(s,),factory,'test')
        r.register(edition);self.assertEqual(r.load('GNBG-V',1)([0,0]),0)
        with self.assertRaises(ValueError):r.register(edition)
    def test_matlab_bridge_python_side(self):
        for v in gnbg.list_versions():
            h=create(v,1,gnbg.list_dimensions(v)[0],5,3)
            x=h.sample(5);self.assertEqual(len(h.evaluate(x)),5)
            self.assertEqual(h.remaining(),0);self.assertTrue(json.loads(h.summary_json())['complete'])
        h=create_generated(4,2,3,7);self.assertEqual(len(h.evaluate(h.sample(3))),3)
    def test_runner(self):
        with tempfile.TemporaryDirectory() as t:
            f=run_experiment(random_search,version='GNBG-IV',functions=[1,13],dimensions=[10],runs=1,
                             algorithm_name='test',out=Path(t)/'run',budget=30,traces=True)
            import csv
            with f.open() as file:r=list(csv.DictReader(file))
            self.assertEqual(len(r),2);self.assertTrue(all(x['complete']=='True' for x in r))
            self.assertEqual(r[0]['seed'],r[1]['seed'])
            self.assertEqual(len(list((f.parent/'traces').glob('*.npz'))),2)
        self.assertEqual(run_seed('GNBG-III','algo',30,24,2),124002)
        self.assertEqual(expected_running_time([10,None],[100,100]),110)
if __name__=='__main__':unittest.main()
