"""exp_090 helper. usage: e90_check.py regr | diag | sel1 | extlist | sel2 | flags METHOD [stage1|true]
regr   episode-level identity of the runs with the new flags off against the stored files -> regr_check.json
diag   how the release instant was decided (D_*.diag.jsonl) -> diag.md
sel1   rule of exp_090 sec. 0.4 on grid1 (+ one extension) -> sel1.json;  extlist  prints the requested extension
sel2   rule on request lead x decoding at the sel1 setting -> sel.json (final)
flags  command-line flags of a method's setting (stage1: without lead / decoding; true: true-state run)"""
import glob
import json
import math
import os
import sys

import numpy as np

R = os.path.expanduser("~/yoonho_ws/isaac_verify_restore/out/e90")
HERE = os.path.dirname(os.path.abspath(__file__))
PD = os.path.dirname(HERE)
EV = os.environ.get("E90_EVAL", f"{R}/eval")
TAUS, TAU_EXT = ["0.5", "1.0", "2.0", "4.0", "8.0"], {"0.5": "0.25", "8.0": "16.0"}
CS, C_EXT = ["0.0625", "0.125", "0.25", "0.5", "1", "2"], {"2": "4", "0.0625": "0.03125"}
HW_RV = [(r, v) for r in ("0.2", "0.3", "0.5") for v in ("0.1", "0.2", "0.3")]
NM_W = [(p, u) for p in ("2", "4", "8") for u in ("1", "4")]
V3 = ("1.0", "1.5", "2.5")


def regr():
    out = {}
    for f in sorted(glob.glob(f"{EV}/REGR_*.json")):
        n = os.path.basename(f)[5:-5]
        if n.endswith(".windest"):
            continue
        old = f"{PD}/e21/eval/{n}.json" if n.startswith("E21") else f"{PD}/pair/eval/{n}.json"
        a, b = json.load(open(f)), json.load(open(old))
        ea, eb = a["episodes"], b["episodes"]
        ks = sorted(set(ea) & set(eb))
        diff = [k for k in ks if not np.array_equal(np.asarray(ea[k], float), np.asarray(eb[k], float), equal_nan=True)]
        out[n] = {"ref": old.replace(PD + "/", "paper/data/"), "fields_compared": len(ks), "fields_differing": diff,
                  "fields_only_in_one": sorted(set(ea) ^ set(eb)), "summary_identical": a["summary"] == b["summary"],
                  "meta_identical": a["meta"] == b["meta"], "identical": not diff}
        print(n, json.dumps(out[n]))
    json.dump(out, open(f"{HERE}/regr_check.json", "w"), indent=1)


def diag():
    print("| 실행 (seed 1000, 200회) | 낙하 | 요청이 켜져 있던 시간, 중앙값 [ms] | 100 Hz 판정이 시점을 정한 비율 % | 요청이 늦게 켜진 비율 % | 낙하 때 진행 방향 판정 오차 중앙값 / 절댓값 중앙값 [m] | 검출 전 낙하 |")
    print("|---|---|---|---|---|---|---|")
    for f in sorted(glob.glob(f"{EV}/D_*.diag.jsonl")):
        d = [json.loads(x) for x in open(f)]
        e = json.load(open(f.replace(".diag.jsonl", ".json")))["episodes"]
        g = np.array([np.nan if x is None else x for x in e["pred_gate_along"]], float)
        g = g[np.isfinite(g)]
        h, gen, det = (np.array([x[k] for x in d]) for k in ("held", "genuine", "det"))
        late = (gen == 0) & (h <= 1)
        print(f"| {os.path.basename(f)[2:-11]} | {len(d)} | {10 * np.median(h):.0f} | {100 * gen.mean():.0f} | {100 * late.mean():.0f} | "
              f"{np.median(g):+.3f} / {np.median(abs(g)):.3f} | {int((det == 0).sum())} |")


def row(f):
    r = json.load(open(f"{EV}/{f}.json"))
    e = r["episodes"]
    land = np.asarray(e["landed"], bool)
    err = np.asarray(e["release_impact_err"], float)[land]
    return {"dl": 100.0 * land.mean(), "cep50": float(np.percentile(err, 50)) if err.size else math.inf,
            "cep90": float(np.percentile(err, 90)) if err.size else math.inf,
            "t": float(np.asarray(e["deliver_time_s"], float)[land].mean()) if land.any() else math.nan,
            "v_rel_med": float(np.median(np.asarray(e["release_speed_xy"], float)[land])) if land.any() else math.nan}


def lg(x, ref):
    return abs(math.log2(float(x) / ref))


def choose(cands, ref_dl):
    """cands [(key, row, tiebreak)]; admissible: delivery >= reference - 2.0 points; smallest median."""
    ok = [c for c in cands if c[1]["dl"] >= ref_dl - 2.0 - 1e-9]
    if not ok:
        return max(cands, key=lambda c: (c[1]["dl"], -c[1]["cep50"]))[0], "no admissible: highest delivery"
    best = min(c[1]["cep50"] for c in ok)
    return min((c for c in ok if c[1]["cep50"] <= best + 1e-9), key=lambda c: c[2])[0], "rule"


def sel1():
    have = lambda f: os.path.exists(f"{EV}/{f}.json")  # noqa: E731
    res, rows, ext = {}, {}, {}

    def axis(m, pt, base, extmap, ok):
        ends = (min(base, key=float), max(base, key=float))
        if pt in ends:
            res[m]["at_grid_end"] = True
            if pt in extmap and not ok(extmap[pt]):
                ext[m] = [extmap[pt]]
    for v in V3:
        m = f"WCv{v}"
        ts = TAUS + [t for t in TAU_EXT.values() if have(f"G_{m}_t{t}")]
        rows[m] = {t: row(f"G_{m}_t{t}") for t in ts}
        t, note = choose([(t, rows[m][t], (lg(t, 1.0), float(t))) for t in ts], rows[m]["1.0"]["dl"])
        res[m] = {"tau": t, "note": note, "ref": "tau 1.0"}
        axis(m, t, ts, TAU_EXT, lambda p, m=m: have(f"G_{m}_t{p}"))
    ts = TAUS + [t for t in TAU_EXT.values() if all(have(f"G_HW_r{r}_v{s}_t{t}") for r, s in HW_RV)]
    ref = row("G_HWref_r0.8_v0.6_t1.0")
    rows["HW"] = {f"r{r}_v{s}_t{t}": row(f"G_HW_r{r}_v{s}_t{t}") for r, s in HW_RV for t in ts} | {"ref": ref}
    (r, s, t), note = choose([((r, s, t), rows["HW"][f"r{r}_v{s}_t{t}"], (lg(t, 1.0), float(t), -float(r), float(s)))
                              for r, s in HW_RV for t in ts], ref["dl"])
    res["HW"] = {"r": r, "v": s, "tau": t, "note": note, "ref": "r 0.8, v 0.6, tau 1.0", "v_rel_med": rows["HW"][f"r{r}_v{s}_t{t}"]["v_rel_med"]}
    axis("HW", t, ts, TAU_EXT, lambda p: all(have(f"G_HW_r{a}_v{b}_t{p}") for a, b in HW_RV))
    for v in V3:
        m = f"NMv{v}"
        cs = CS + [c for c in C_EXT.values() if all(have(f"G_{m}_qp{a}_qu{b}_c{c}") for a, b in NM_W)]
        rows[m] = {f"qp{a}_qu{b}_c{c}": row(f"G_{m}_qp{a}_qu{b}_c{c}") for a, b in NM_W for c in cs}
        (a, b, c), note = choose([((a, b, c), rows[m][f"qp{a}_qu{b}_c{c}"],
                                   ((a != "8") + (b != "1") + (c != "0.5"), lg(c, 0.5), float(c))) for a, b in NM_W for c in cs],
                                 rows[m]["qp8_qu1_c0.5"]["dl"])
        res[m] = {"qp": a, "qu": b, "c": c, "note": note, "ref": "qp 8, qu 1, c 0.5", "weight_at_grid_end": {"qp": a != "4", "qu": b == "4"}}
        axis(m, c, cs, C_EXT, lambda p, m=m: all(have(f"G_{m}_qp{x}_qu{y}_c{p}") for x, y in NM_W))
    for v in V3:
        res[f"CCv{v}"] = {}
    json.dump({"sel": res, "extend": ext, "rows": rows}, open(f"{HERE}/sel1.json", "w"), indent=1)
    for m, x in res.items():
        print(m, json.dumps(x))
    print("extend", json.dumps(ext))


def sel2():
    s1 = json.load(open(f"{HERE}/sel1.json"))["sel"]
    res, rows = {}, {}
    for m in s1:
        ks = ("0",) if m == "HW" else ("0", "1", "2")
        rows[m] = {f"K{k}_{d}": row(f"H_{m}_K{k}_{d}") for k in ks for d in ("direct", "fused")}
        (k, d), note = choose([((k, d), rows[m][f"K{k}_{d}"], (int(k), d == "fused")) for k in ks for d in ("direct", "fused")],
                              rows[m]["K0_direct"]["dl"])
        res[m] = s1[m] | {"lead": k, "decode": d, "note2": note}
        print(m, json.dumps(res[m]), json.dumps({x: (round(y["dl"], 1), round(y["cep50"], 3)) for x, y in rows[m].items()}))
    json.dump({"sel": res, "rows": rows}, open(f"{HERE}/sel.json", "w"), indent=1)


def flags(m, mode=None):
    s = json.load(open(f"{HERE}/{'sel1' if mode == 'stage1' else 'sel'}.json"))["sel"][m]
    o = " --state_source observed" if mode != "true" else ""
    w = o + (" --wind_est_state observed" if mode != "true" else "")
    if m.startswith("CC"):
        f = f"--arm argmin --pass_speed {m[3:]}{o}"
    elif m.startswith("WC"):
        f = f"--arm windccip --pass_speed {m[3:]}{w} --wind_lpf_tau {s['tau']}"
    elif m == "HW":
        f = f"--arm hoverwind --hover_radius {s['r']} --hover_speed {s['v']}{w} --wind_lpf_tau {s['tau']}"
    else:
        f = f"--arm nmpc --pass_speed {m[3:]}{w} --nmpc_cfg q_p_xy={s['qp']},q_p_z={s['qp']},q_u={s['qu']},dob_c={s['c']}"
    if mode != "stage1":
        f += f" --request_lead {s['lead']}" if s["lead"] != "0" else ""
        f += f" --obs_decode {s['decode']}" if mode != "true" and s["decode"] != "direct" else ""
    print(f)


def extlist():
    for m, x in json.load(open(f"{HERE}/sel1.json"))["extend"].items():
        for p in x:
            print(m, p)


if __name__ == "__main__":
    {"regr": regr, "diag": diag, "sel1": sel1, "sel2": sel2, "flags": flags, "extlist": extlist}[sys.argv[1]](*sys.argv[2:])
