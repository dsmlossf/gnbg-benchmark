"""Replace the optimizer with your own implementation."""
from gnbg.runner import run_experiment,random_search
if __name__=='__main__':
    run_experiment(random_search,version='GNBG-IV',functions=[1,13],dimensions=[10],runs=1,
                   budget=100,algorithm_name='SmokeRandom',out='smoke_results')
