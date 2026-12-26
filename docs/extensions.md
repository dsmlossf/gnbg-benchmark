# Registering future editions

An edition contains an immutable set of `ProblemSpec` records and a factory returning a fresh `Problem` for each run. Extend the registry without editing any older edition. The following is a *toy registration example*, not an official GNBG-V function:

```python
import numpy as np
import gnbg

spec=gnbg.ProblemSpec(
    version="EXAMPLE", function=1, dimension=2,
    lower=(-1.,-1.), upper=(1.,1.), budget=1000,
    acceptance=1e-8, instance_id="example-v1/f1/d2",
    targets=(1e-8,), checkpoints=(1000,)
)

def factory(spec, *, budget=None, seed=0, **kwargs):
    def objective(x, valid, used_before):
        y=np.full(len(x),np.inf)
        y[valid]=np.sum(x[valid]**2,axis=1)
        return y
    return gnbg.Problem(spec,objective,optimum=0,budget=budget,seed=seed)

gnbg.register(gnbg.Edition("EXAMPLE",(spec,),factory,"1.0","Registration demo"))
p=gnbg.load("EXAMPLE",1,2)
assert p([0.,0.])==0.
```

Registration is explicit and lasts for the process; nothing is downloaded or executed from arbitrary files. An independently distributed extension package should expose a register function that calls this interface. For an official edition:

1. Define its scientific objective, fixed instances and protocol before integrating.
2. Store immutable numeric fixtures and SHA-256 manifests with source identities.
3. Implement a dedicated objective engine and edition-specific metrics. If the common tracker is insufficient, derive an appropriate Problem subtype and implement its protocol.
4. Register the new edition with a unique identifier in the built-ins (or register explicitly in an external package).
5. Add independent golden reference checks, seed/shape/budget tests, and protocol documentation.
6. Follow [the common contributor policy](../CONTRIBUTING.md) and update the machine-readable licensing record; use the shared GPLv3 policy rather than a separate license text.
7. Re-run the existing acceptance tests; do not replace an existing version ID with a revised objective. Publish a new edition/release identifier.

The current registry is designed for additive versions. Permanent extension package discovery and official versioned external pack installation are future release features; no arbitrary plugin auto-loading in this candidate.
