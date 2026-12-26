# Experimental MATLAB adapter

MATLAB runtime validation is deferred; this adapter is not a requirement for the Python API v1.0 release. This folder contains no benchmark equations. `GNBGProblem.m` delegates every evaluation, counter and summary to `gnbg.matlab_bridge` in the installed Python package.

1. Use a Python version supported by your MATLAB release. Check `pyenv` before configuring; Python must be available to MATLAB.
2. In that interpreter/environment, install the Python package from the repository root using `python -m pip install .`.
3. Find the installed adapter path using `python -c "import gnbg; print(gnbg.matlab_path())"`.
4. In MATLAB, configure `pyenv` with that interpreter's absolute path if necessary (before any Python call).
5. Add the installed adapter directory to your MATLAB path and run `smoke_test`.

```matlab
addpath('src/gnbg/matlab');  % or use the installed adapter path
p=GNBGProblem('GNBG-II',2,30,'Budget',50,'Seed',42);
X=p.sample(10);
f=p.evaluate(X);
disp(p.summary());
```

`X` has candidates as rows, D coordinates per row (single row or D-vector supported). `f` is an N-by-1 MATLAB vector. Use `p.Bounds(:,1)` / `p.Bounds(:,2)` for per-coordinate bounds. A new object is required for each run. Over-budget evaluations raise a Python exception surfaced by MATLAB. `p.saveTrace('trace.npz')` saves native Python trace data. A simple original generator is available via `GNBGProblem('GNBG-GENERATED',1,D,'Components',K,'Seed',42)`; advanced generator configuration currently uses the native Python API.

This adapter uses built-in Python lists to avoid relying on release-specific NumPy-array conversion syntax. It incurs cross-language conversion overhead, so use population batches when practical. The Python bridge was tested here; a MATLAB executable was not available, so actual MATLAB smoke tests, release compatibility and overhead measurements are outstanding. Do not claim certified MATLAB interoperability until these tests pass.
