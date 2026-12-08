"""학습 팔(Esel, s>=2)의 GPU 간 에피소드 차이: L4(base9·hand9/eval) 대 RTX 5070 Ti(localrepro/sel/...)."""
import json, numpy as np
D="/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation/paper/data"
def ep(f): return json.load(open(f))["episodes"]
def key(e): return list(zip(np.round(e["payload_bc_scale"],7), np.round(e["release_delay"],7)))
for dr in ("2.0","2.5"):
  for arm,sub in (("L0","base9"),("HAND","hand9")):
    flips=[];gt=[];n=[]
    for p in ("s1","s2","s4"):
      fl=0;g=0;nn=0;both=0
      for s in (3000,4000,5000):
        a=ep(f"{D}/{sub}/eval/{arm}_{p}_dr{dr}_s{s}.json"); b=ep(f"{D}/localrepro/sel/{sub}/eval/{arm}_{p}_dr{dr}_s{s}.json")
        ka,kb=key(a),key(b); ib={k:i for i,k in enumerate(kb)}
        for i,k in enumerate(ka):
          j=ib[k]; la,lb=bool(a["landed"][i]),bool(b["landed"][j]); nn+=1
          if la!=lb: fl+=1
          elif la:
            both+=1; g+= abs(a["release_impact_err"][i]-b["release_impact_err"][j])>1e-3
      flips.append(fl); gt.append(round(100*g/both,1)); n.append(nn)
    print(dr,arm,"n",n,"flips",flips,"gt1mm% of both",gt)
