"""r4.1 감사: exp_076 원 평가 JSON에서 점추정을 독립 재계산(집계 스크립트 import 없음)."""
import json, glob
import numpy as np
D = "/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation/paper/data"
S = (6000, 7000, 8000)
def arm(pat, seeds=S):
    e = [np.asarray(json.load(open(pat % s))["episodes"]["release_impact_err"], float)[
         np.asarray(json.load(open(pat % s))["episodes"]["landed"], bool)] for s in seeds]
    return np.concatenate(e)
def dl(pat, seeds=S):
    L = [np.asarray(json.load(open(pat % s))["episodes"]["landed"], bool) for s in seeds]
    return 100 * np.concatenate(L).mean()
def tm(pat, seeds=S):
    out = []
    for s in seeds:
        e = json.load(open(pat % s))["episodes"]; l = np.asarray(e["landed"], bool)
        out.append(np.asarray(e["deliver_time_s"], float)[l])
    return np.concatenate(out).mean()
def wb(pat, seeds=S):
    w = [json.load(open((pat % s).replace(".json", ".windest.json"))) for s in seeds]
    n = sum(x["n"] for x in w)
    return (sum(x["n"] * x["speed_bias_mps"] for x in w) / n, np.sqrt(sum(x["n"] * x["rmse_vec_mps"] ** 2 for x in w) / n),
            [round(x["speed_bias_mps"], 3) for x in w])
rmr = np.concatenate([arm(f"{D}/pair/eval/SY_HAND_{p}_s%d.json") for p in ("s1", "s2", "s4")])
mr = np.median(rmr); print("RMR median", round(mr, 4))
out = {}
for alt in ("5.3", "6.1"):
    for name, pat in (("obs1.0_t4", f"{D}/m1r4/eval/E20o_WCv1.0_k1_t4.0_alt{alt}_s%d.json"),
                      ("obs1.0_t2", f"{D}/e20o/eval/E20o_WCv1.0_k1_t2.0_alt{alt}_s%d.json"),
                      ("true2.5", f"{D}/e20/eval/E20_WCv2.5_k0.5_alt{alt}_s%d.json"),
                      ("mid2.5", f"{D}/m1r4/eval/E20oA_WCv2.5_k0.5_t1.0_alt{alt}_s%d.json"),
                      ("obs2.5", f"{D}/e20o/eval/E20o_WCv2.5_k0.5_t1.0_alt{alt}_s%d.json")):
        m = np.median(arm(pat)); r = {"median": round(m, 4), "vsRMR_%": round(100 * (m / mr - 1), 2), "dl": round(dl(pat), 2), "t": round(tm(pat), 3)}
        try: b, rm, per = wb(pat); r.update(speed_bias=round(b, 3), rmse=round(rm, 3), bias_per_seed=per)
        except FileNotFoundError: pass
        out[f"{alt}/{name}"] = r
    t, a, o = (out[f"{alt}/{k}"]["median"] for k in ("true2.5", "mid2.5", "obs2.5"))
    out[f"{alt}/decomp"] = {"(i)mid-true_%": round(100 * (a / t - 1), 2), "(ii)obs-mid_%": round(100 * (o / a - 1), 2)}
# x1 selection over 15 combos (seed 1000, 5.3 m): rule from exp_073 0.2: base = k0_t1.0, allowed if dl >= base dl - 2, min median
sel = {}
for f in sorted(glob.glob(f"{D}/e20o/eval/K_WCv1.0_*_s1000.json") + glob.glob(f"{D}/m1r4/eval/K_WCv1.0_*_s1000.json")):
    e = json.load(open(f))["episodes"]; l = np.asarray(e["landed"], bool)
    n = f.split("/")[-1].replace("K_", "").replace("_s1000.json", "")
    sel[n] = (round(100 * l.mean(), 2), round(float(np.median(np.asarray(e["release_impact_err"], float)[l])), 4))
base = sel["WCv1.0_k0_t1.0"][0]
cand = {k: v for k, v in sel.items() if "_k0_" not in k and base - v[0] <= 2.0}
out["x1_n"] = len(sel); out["x1_sel"] = min(cand, key=lambda k: cand[k][1]); out["x1_table"] = sel
print(json.dumps(out, indent=1, ensure_ascii=False))
