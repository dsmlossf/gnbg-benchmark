% SPDX-License-Identifier: GPL-3.0-only
% GNBG unified API; see LICENSE and NOTICE.md.
% Requires a configured MATLAB-compatible Python interpreter with the
% installed gnbg-benchmark package. This smoke test uses a reduced budget.
disp(GNBGProblem.listVersions());
versions = ["GNBG","GNBG-II","GNBG-III","GNBG-IV"];
dims = [30 30 30 20];
for i=1:numel(versions)
    p = GNBGProblem(versions(i),1,dims(i),'Budget',5,'Seed',2);
    X = p.sample(5);
    y = p.evaluate(X);
    assert(numel(y)==5 && all(isfinite(y)) && p.Remaining==0);
    disp(p.summary());
end
