"""r3.4 (16번 11.3, 32번 N1 ③): 기반 정책 / 횡 조향 바람 인지 2.5 m/s(5.3 m) 중앙값 비. e20_agg.py의 Arm·IDX(rng 20261207, B 10,000)를 그대로 써서 쌍 구간을 낸다. e20_agg.py와 그 출력은 바꾸지 않는다."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e20_agg as E, numpy as np
L0 = E.Arm("L0", [f"{E.PAIR}/SY_L0_{l}_s%d.json" for l in E.L0S], "L0")
k = E.KSEL["WCv2.5"]
for alt in ("5.3",):
    R = E.rule("r", f"{E.EV}/E20_WCv2.5_k{k}_alt{alt}_s%d.json", "r")
    d = E.SB.diff(L0.pt, L0.bs, R.pt, R.bs)
    ratio = (L0.pt["cep50"]/R.pt["cep50"])[0] if np.ndim(L0.pt["cep50"]) else L0.pt["cep50"]/R.pt["cep50"]
    br = L0.bs["cep50"]/R.bs["cep50"]
    print(alt, "L0 cep50", L0.pt["cep50"], "rule", R.pt["cep50"], "t", L0.pt["t"], R.pt["t"])
    print("ratio", ratio, np.percentile(br, [2.5, 97.5]))
    print("r50 (L0-rule)%", d["r50"], "dt", d["dt"], "ddl", d["ddl"])
