import types,sys; t=types.ModuleType("torch"); t.float32=None; t.Tensor=object; t.__getattr__=lambda n: None; sys.modules["torch"]=t  # host has no torch; only numpy paths are used
# r6.1 (2026-12-10): 98.3% interval of R - L0 on the E-A sample (same rng 20261128, B = 10,000, same resampling as ed_agg.py). Requested by advisor r6.0 review B (05:42).
import sys, importlib.util, numpy as np
sys.argv=["x"]
p="/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation/paper/data/ed/ed_agg.py"
sys.path.insert(0,"/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation/paper/data/ed")
spec=importlib.util.spec_from_file_location("ed_agg",p); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
src={k:m.N_SRC[k] for k in ("L0","R")}
d={}; ref=None
for a,(dd,name) in src.items():
    cells=[]
    for pp in m.POL:
        m.A3.EVS=(6000,7000,8000)
        x,ids=m.A3.load(dd,name,pp); ref=ids if ref is None else ref; assert ids==ref
        cells.append(x)
    d[a]={k:np.stack([c[k] for c in cells]) for k in m.SB.FIELDS}
IDX=np.random.default_rng(20261128).integers(0,600,(m.B,600))
pt={a:m.SB.stats(v) for a,v in d.items()}; bs={a:m.SB.stats(v,IDX) for a,v in d.items()}
print("95", m.ci(m.r50(pt["R"],pt["L0"])[0], m.r50(bs["R"],bs["L0"])))
print("98.3", m.ci(m.r50(pt["R"],pt["L0"])[0], m.r50(bs["R"],bs["L0"]),0.85,99.15))
