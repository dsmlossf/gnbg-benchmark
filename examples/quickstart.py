import gnbg

print(gnbg.list_versions())
for version in gnbg.list_versions():
    d=gnbg.list_dimensions(version)[0]
    problem=gnbg.load(version,1,d,budget=100,seed=42)
    print(version,problem(problem.sample(4)),problem.remaining)
print("Generated problem:",gnbg.generate(20,5,seed=42).dimension)
