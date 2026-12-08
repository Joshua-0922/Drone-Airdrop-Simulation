"""r4 수치 감사: 원 평가 JSON에서 점추정을 독립적으로 다시 계산(집계 스크립트를 쓰지 않음)."""
import json, glob, os, sys
import numpy as np
P = "/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation/paper/data"
LR = f"{P}/localrepro"
OUT = {}

def ep(f):
    return json.load(open(f))["episodes"]

def key(e):
    return list(zip(np.round(e["payload_bc_scale"], 7), np.round(e["release_delay"], 7)))

def pool(files, align=True):
    """files: list of JSON -> dict of arrays (concatenated, each file sorted by scenario id)."""
    cols = {}
    for f in files:
        e = ep(f)
        o = sorted(range(len(e["landed"])), key=key(e).__getitem__) if align else range(len(e["landed"]))
        for k in ("landed", "release_impact_err", "deliver_time_s", "release_vz", "wind_speed"):
            if k in e:
                cols.setdefault(k, []).append(np.asarray(e[k], float)[list(o)])
    d = {k: np.concatenate(v) for k, v in cols.items()}
    d["landed"] = d["landed"].astype(bool)
    return d

def med(d, mask=None, q=50):
    m = d["landed"] if mask is None else d["landed"] & mask
    return float(np.percentile(d["release_impact_err"][m], q))

def dl(d):
    return 100 * d["landed"].mean()

def pct(a, b):
    return 100 * (a / b - 1)

S3 = (3000, 4000, 5000); S6 = (6000, 7000, 8000); POL = ("s1", "s2", "s4")

# ---------- T8: cross (Econf) ----------
C = f"{LR}/conf"
L0 = {p: pool([f"{C}/grus8/pool/L0_{p}_dr1.0_s{s}.json" for s in S6]) for p in POL}
OWN = {p: pool([f"{C}/hand9/eval/HAND_{p}_dr1.0_s{s}.json" for s in S6]) for p in POL}
cross = {}
for fp in POL:
    row = {"L0": round(med(L0[fp]), 4)}
    for rp in POL:
        d = OWN[fp] if rp == fp else pool([f"{C}/a9x/eval/RMR_P{fp}_R{rp}_s{s}.json" for s in S6])
        row[rp] = (round(med(d), 4), round(pct(med(d), med(L0[fp])), 2))
    cross[fp] = row
OUT["cross_conf"] = cross
rec = {}
for arm in ("POOL", "LOO"):
    for p in POL:
        d = pool([f"{C}/xfer/eval/{arm}_{p}_s{s}.json" for s in S6])
        rec[f"{arm}_{p}"] = (round(med(d), 4), round(pct(med(d), med(L0[p])), 2), round(pct(med(d), med(OWN[p])), 2))
for name, dd in (("OWN", OWN), ("POOL", None), ("LOO", None)):
    if dd is None:
        dd = {p: pool([f"{C}/xfer/eval/{name}_{p}_s{s}.json" for s in S6]) for p in POL}
    allx = {k: np.concatenate([dd[p][k] for p in POL]) for k in ("landed", "release_impact_err")}
    allL = {k: np.concatenate([L0[p][k] for p in POL]) for k in ("landed", "release_impact_err")}
    allO = {k: np.concatenate([OWN[p][k] for p in POL]) for k in ("landed", "release_impact_err")}
    rec[f"{name}_all"] = (round(med(allx), 4), round(pct(med(allx), med(allL)), 2), round(pct(med(allx), med(allO)), 2))
ft = {}
for fp, rp in (("s1", "s2"), ("s1", "s4"), ("s2", "s1"), ("s4", "s1")):
    d = pool([f"{C}/xfer/eval/CAL_P{fp}_R{rp}_ft100_s{s}.json" for s in S6])
    ft[f"P{fp}<-R{rp}"] = round(pct(med(d), med(L0[fp])), 2)
rec["FT_vsL0"] = ft
rec["OWN_vsL0"] = {p: round(pct(med(OWN[p]), med(L0[p])), 2) for p in POL}
OUT["records_conf"] = rec

# ---------- T8: variants (Econf) ----------
var = {}
for v in ("C0_s1", "C05_s2", "C15_s1", "B1_s1", "B2_s1", "B3_s1", "B4a_s1", "B4b_s1"):
    n, p = v.split("_")
    a = pool([f"{C}/var10/{v}/eval/L0_{n}_{p}_dr1.0_s{s}.json" for s in S6])
    b = pool([f"{C}/var10/{v}/eval/RMR_{n}_{p}_dr1.0_s{s}.json" for s in S6])
    var[v] = (round(med(a), 4), round(med(b), 4), round(dl(a), 2), round(pct(med(b), med(a)), 2))
var["ref_s1"] = (round(med(L0["s1"]), 4), round(med(OWN["s1"]), 4), round(dl(L0["s1"]), 2), round(pct(med(OWN["s1"]), med(L0["s1"])), 2))
OUT["variants_conf"] = var

# ---------- Esel (RTX 5070 Ti) ----------
S = f"{LR}/sel"
def lr(arm, p, cond, seeds=S3):
    if arm == "L0":
        sub = "wind9/eval" if cond in ("steady", "realA", "realB", "tau10", "tau3", "tau1", "tau0.3") else ("base9/eval" if cond in ("dr2.0", "dr2.5") else "grus8/pool")
        return [f"{S}/{sub}/L0_{p}_{cond}_s{s}.json" for s in seeds]
    if arm == "RMR":
        return [f"{S}/hand9/eval/HAND_{p}_{cond}_s{s}.json" for s in seeds]
    if arm == "GRU":
        return [f"{S}/gru10/eval/GRU_{p}_{cond}_s{s}.json" for s in seeds]
esel = {}
def red(cond, align=True):
    a = pool(sum((lr("L0", p, cond) for p in POL), []), align)
    b = pool(sum((lr("RMR", p, cond) for p in POL), []), align)
    return round(pct(med(b), med(a)), 2)
for cond in ("dr1.0", "R26-30_dr1.0", "dr0", "dr1.5", "dr2.5", "tau1", "tau0.3"):
    esel[cond] = red(cond, cond != "dr0")
# A1 vz
vz = {}
for p in POL:
    d = pool(lr("L0", p, "dr1.0"))
    m = d["landed"]
    vz[p] = (round(float(np.mean(d["release_vz"][m])), 3), round(100 * float(np.mean(np.abs(d["release_vz"][m]) > 0.45)), 1))
esel["A1_vz_mean_share"] = vz
# wind bins (dr1.0): bin variable = mean of 9 terminal samples (3 learned arms x 3 policies)
arms = {a: [pool(lr(a, p, "dr1.0")) for p in POL] for a in ("L0", "GRU", "RMR")}
w9 = np.mean(np.stack([c["wind_speed"] for a in ("L0", "GRU", "RMR") for c in arms[a]]), 0)
bins = {}
for name, lo, hi in (("<2", 0, 2), ("2-4", 2, 4), (">=4", 4, 99)):
    m = (w9 >= lo) & (w9 < hi)
    cat = lambda a: {k: np.concatenate([c[k] for c in arms[a]]) for k in ("landed", "release_impact_err")}
    mm = np.tile(m, 3)
    bins[name] = (int(m.sum()), round(pct(med(cat("RMR"), mm), med(cat("L0"), mm)), 2))
esel["wind_bins"] = bins
# ablation (Esel)
A = f"{S}/abl10/eval"
L0all = pool(sum((lr("L0", p, "dr1.0") for p in POL), []))
RMRall = pool(sum((lr("RMR", p, "dr1.0") for p in POL), []))
def abl(name):
    return pool([f"{A}/{name}_{p}_s{s}.json" for p in POL for s in S3])
n100 = [pool([f"{A}/N100_k{k}_{p}_s{s}.json" for p in POL for s in S3]) for k in range(3)]
n100c = {k: np.concatenate([x[k] for x in n100]) for k in ("landed", "release_impact_err")}
L0x3 = {k: np.concatenate([L0all[k]] * 3) for k in ("landed", "release_impact_err")}
esel["N100_vsL0"] = round(pct(med(n100c), med(L0x3)), 2)
esel["OBSPATH_vsRMR"] = round(pct(med(abl("OBSPATH")), med(RMRall)), 2)
esel["DRIFT_g1_P90_vsL0"] = round(pct(med(abl("DRIFT_g1"), q=90), med(L0all, q=90)), 2)
esel["GRU_minus_RMR(=RMR vs GRU)"] = round(pct(med(RMRall), med(pool(sum((lr("GRU", p, "dr1.0") for p in POL), [])))), 2)
OUT["esel"] = esel

# ---------- frames (B2) ----------
OUT["b1_heldout"] = json.load(open(f"{LR}/agg/b1_heldout_r2.json"))

# ---------- GPU difference, rule arms (base9 server vs local) ----------
srv, loc = f"{P}/base9/eval", f"{S}/base9/eval"
res = {"le1": [0, 0, 0, 0.0], "ge15": [0, 0, 0, 0.0]}
for f in sorted(glob.glob(f"{loc}/*.json")):
    b = os.path.basename(f)
    g = f"{srv}/{b}"
    if not os.path.exists(g):
        continue
    import re
    mdr = re.search(r"_dr([\d.]+)_s\d+\.json$", b)
    if not mdr or float(mdr.group(1)) == 0:
        continue
    s = float(mdr.group(1))
    el, es = ep(f), ep(g)
    kl, ks = key(el), key(es)
    il = {k: i for i, k in enumerate(kl)}
    grp = "le1" if s <= 1.0 else "ge15"
    for j, k in enumerate(ks):
        if k not in il:
            continue
        i = il[k]
        res[grp][0] += 1
        ll, ls = bool(el["landed"][i]), bool(es["landed"][j])
        if ll != ls:
            res[grp][1] += 1
            continue
        if ll:
            dd = abs(el["release_impact_err"][i] - es["release_impact_err"][j])
            if dd > 1e-3:
                res[grp][2] += 1
            res[grp][3] = max(res[grp][3], dd)
OUT["gpu_rule"] = {g: {"episodes": v[0], "landed_flip": v[1], "gt1mm": v[2], "gt1mm_%": round(100 * v[2] / max(v[0], 1), 2), "max_m": round(v[3], 3)} for g, v in res.items()}

# ---------- GPU difference, learned arms (m4_fresh old seeds local vs server grus8/hand9, s=1) ----------
lrn = {}
for arm, sub_s, pre in (("L0", "grus8/pool", "L0"), ("RMR", "hand9/eval", "HAND")):
    diffs, meds = [], []
    for p in POL:
        fl = [f"{P}/m4_fresh/eval/{pre}_{p}_dr1.0_s{s}.json" for s in S3]
        fs = [f"{P}/{sub_s}/{pre}_{p}_dr1.0_s{s}.json" for s in S3]
        if not all(os.path.exists(x) for x in fl + fs):
            lrn[arm] = "missing files"; break
        a, b = pool(fl), pool(fs)
        m = a["landed"] & b["landed"]
        diffs.append(np.abs(a["release_impact_err"][m] - b["release_impact_err"][m]))
        meds.append((med(a), med(b)))
    else:
        dfl = np.concatenate(diffs)
        lrn[arm] = {"diff_median_m": round(float(np.median(dfl)), 4), "arm_median_local_server": [(round(x, 4), round(y, 4)) for x, y in meds],
                    "max_arm_median_diff": round(max(abs(x - y) for x, y in meds), 4)}
OUT["gpu_learned_m4fresh"] = lrn

# ---------- E20o ----------
PE = f"{P}/pair/eval"; EO = f"{P}/e20o/eval"; E2 = f"{P}/e20/eval"
def sync(files):
    cols = {}
    for f in files:
        r = json.load(open(f)); e = r["episodes"]
        o = np.argsort(e["slot"], kind="stable")
        for k in ("landed", "release_impact_err", "deliver_time_s"):
            cols.setdefault(k, []).append(np.asarray(e[k], float)[o])
    d = {k: np.concatenate(v) for k, v in cols.items()}; d["landed"] = d["landed"].astype(bool); return d
HAND = sync([f"{PE}/SY_HAND_{p}_s{s}.json" for p in POL for s in S6])
L0s = sync([f"{PE}/SY_L0_{p}_s{s}.json" for p in POL for s in S6])
def rmse(files):
    n, ss = 0, 0.0
    for f in files:
        w = json.load(open(os.path.splitext(f)[0] + ".windest.json"))
        est, tru = np.asarray(w["est_xy"]), np.asarray(w["true_xy"])
        ss += float(((est - tru) ** 2).sum(1).sum()); n += len(est)
    return round(float(np.sqrt(ss / n)), 3)
e20o = {"residual_median": round(med(HAND), 4), "L0_median": round(med(L0s), 4),
        "residual_time": round(float(HAND["deliver_time_s"][HAND["landed"]].mean()), 3)}
KT = {"1.0": ("1", "2.0"), "2.5": ("0.5", "1.0")}; KTRUE = {"1.0": "1", "2.5": "0.5"}
for v in ("1.0", "2.5"):
    for alt in ("5.3", "6.1"):
        k, t = KT[v]
        fo = [f"{EO}/E20o_WCv{v}_k{k}_t{t}_alt{alt}_s{s}.json" for s in S6]
        d = sync(fo)
        ft_ = sorted(glob.glob(f"{E2}/E20_WCv{v}_k{KTRUE[v]}_alt{alt}_s6000.json"))
        ftrue = [f.replace("_s6000", f"_s{s}") for f in ft_ for s in S6]
        r = {"median": round(med(d), 4), "dmed_%": round(pct(med(d), med(HAND)), 2),
             "dP90_%": round(pct(med(d, q=90), med(HAND, q=90)), 2),
             "dtime_s": round(float(d["deliver_time_s"][d["landed"]].mean() - HAND["deliver_time_s"][HAND["landed"]].mean()), 3),
             "dl": round(dl(d), 2), "rmse_obs": rmse(fo)}
        try:
            r["rmse_true"] = rmse(ftrue)
        except Exception as ex:
            r["rmse_true"] = f"n/a ({type(ex).__name__}: {ftrue[:1]})"
        e20o[f"{v}@{alt}"] = r
# k, tau selection rule (seed 1000): admissible = delivery drop vs k=0 <= 2 %p, min median
kt = json.load(open(f"{P}/e20o/kt_selected.json"))["rows"]
sel = {}
for v in ("1.0", "2.5"):
    base = [r for n_, r in kt.items() if n_.startswith(f"WCv{v}_k0_")][0]
    cand = {n_: r for n_, r in kt.items() if n_.startswith(f"WCv{v}_") and "_k0_" not in n_ and base[0] - r[0] <= 2.0}
    sel[v] = min(cand, key=lambda n_: cand[n_][1])
e20o["kt_sel_recomputed"] = sel
OUT["e20o"] = e20o
json.dump(OUT, open(sys.argv[1], "w"), indent=1, ensure_ascii=False, default=str)
print(json.dumps(OUT, indent=1, ensure_ascii=False, default=str)[:12000])
