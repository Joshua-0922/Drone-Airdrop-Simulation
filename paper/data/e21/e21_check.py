"""exp_078 (E21) checks. usage: e21_check.py regr | dry | sel
regr: episode-level identity of the no-new-flag regression runs against the paper/data JSONs (all common episode fields
      + summary + meta) -> regr_check.json
dry:  one line per dry-run JSON (meta flags, delivered / 20) -- operation check only, not used for any decision
sel:  apply the pre-registered rule (exp_078 sec. 0.4) to the seed-1000 grid -> sel.json (selection + extension requests)"""
import json
import math
import os
import sys

import numpy as np

R = os.path.expanduser("~/yoonho_ws/isaac_verify_restore/out/e21")
PD = "/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation/paper/data"
TAUS = ["0.5", "1.0", "2.0", "4.0", "8.0"]
TAU_EXT = {"0.5": "0.25", "8.0": "16.0"}
CS = ["0.125", "0.25", "0.5", "1", "2"]
C_EXT = {"2": "4", "0.125": "0.0625"}
HW_RV = [("0.3", "0.1"), ("0.3", "0.2"), ("0.3", "0.3"), ("0.5", "0.1"), ("0.5", "0.2"), ("0.5", "0.3")]
NM_W = [("4", "0.1"), ("4", "1"), ("8", "0.1"), ("8", "1")]


def regr():
    out = {}
    for new, old in (("REGR_SY_NMPCv1.0_s6000", f"{PD}/pair/eval/SY_NMPCv1.0_s6000.json"),
                     ("REGR_SY_NMPCv2.5_s6000", f"{PD}/pair/eval/SY_NMPCv2.5_s6000.json"),
                     ("REGR_SY_NMPCv1.0_alt6.1_s6000", f"{PD}/e20/eval/SY_NMPCv1.0_alt6.1_s6000.json"),
                     ("REGR_SYOB_T2v1.0_s6000", f"{PD}/pair/eval/SYOB_T2v1.0_s6000.json"),
                     ("REGR_K_WCv2.5_k0.5_t1.0_s1000", f"{PD}/e20o/eval/K_WCv2.5_k0.5_t1.0_s1000.json")):
        a, b = json.load(open(f"{R}/eval/{new}.json")), json.load(open(old))
        ea, eb = a["episodes"], b["episodes"]
        ks = sorted(set(ea) & set(eb))
        diff = [k for k in ks if ea[k] != eb[k]]
        diff = [k for k in diff if not np.array_equal(np.asarray(ea[k], float), np.asarray(eb[k], float), equal_nan=True)]
        out[new] = {"ref": old.replace(PD + "/", "paper/data/"), "fields_compared": len(ks), "fields_differing": diff,
                    "fields_only_in_one": sorted(set(ea) ^ set(eb)), "summary_identical": a["summary"] == b["summary"],
                    "meta_identical": a["meta"] == b["meta"], "identical": not diff}
        print(new, json.dumps(out[new]))
    json.dump(out, open(f"{R}/regr_check.json", "w"), indent=1)


def row(f):
    r = json.load(open(f))
    e = r["episodes"]
    land = np.asarray(e["landed"], bool)
    err = np.asarray(e["release_impact_err"], float)[land]
    v = np.asarray(e["release_speed_xy"], float)[land] if "release_speed_xy" in e else np.array([np.nan])
    return {"dl": 100.0 * land.mean(), "cep50": float(np.percentile(err, 50)) if err.size else math.inf,
            "cep90": float(np.percentile(err, 90)) if err.size else math.inf,
            "t": float(np.nanmean(np.asarray(e["deliver_time_s"], float)[land])) if land.any() else math.nan,
            "n": int(land.sum()), "v_rel_med": float(np.nanmedian(v)) if v.size else math.nan, "meta": r["meta"]}


def dry():
    for f in sorted(os.listdir(f"{R}/eval")):
        if f.startswith("DRY_") and f.endswith(".json") and not f.endswith(".windest.json"):
            x = row(f"{R}/eval/{f}")
            m = x["meta"]
            print(f, {k: m.get(k) for k in ("state_source", "wind_est_state", "wind_lpf_tau", "pass_speed", "hover_radius",
                                            "hover_speed", "release_alt")},
                  {k: m["nmpc"][k] for k in ("q_p_xy", "q_p_z", "q_u", "dob_c")} if "nmpc" in m else "", f"delivered {x['n']}/20")


def lg(x, ref):
    return abs(math.log2(float(x) / ref))


def choose(cands, ref_dl, strict):
    """cands: [(key, row, tiebreak tuple)]; admissible: dl >= ref - 2 (strict: drop < 2)."""
    ok = [c for c in cands if ((ref_dl - c[1]["dl"] < 2.0 - 1e-9) if strict else (c[1]["dl"] >= ref_dl - 2.0 - 1e-9))]
    if ok:
        best = min(c[1]["cep50"] for c in ok)
        tied = [c for c in ok if c[1]["cep50"] <= best + 1e-9]
        return min(tied, key=lambda c: c[2])[0], "rule", [c[0] for c in ok]
    s = max(cands, key=lambda c: (c[1]["dl"], -c[1]["cep50"]))
    return s[0], "no admissible: highest delivery", []


def sel():
    E = f"{R}/eval"
    have = lambda f: os.path.exists(f"{E}/{f}.json")  # noqa: E731
    res, rows, extend = {}, {}, {}
    # --- tau-only methods
    for m, pref in [(f"WCv{v}", f"G_WCv{v}") for v in ("1.0", "1.5", "2.5")] + [("BDv1.0", "G_BDv1.0")]:
        taus = TAUS + [t for t in TAU_EXT.values() if have(f"{pref}_t{t}")]
        R_ = {t: row(f"{E}/{pref}_t{t}.json") for t in taus}
        rows[m] = {t: {k: v for k, v in x.items() if k != "meta"} for t, x in R_.items()}
        cands = [(t, R_[t], (lg(t, 1.0), float(t))) for t in taus]
        out = {}
        for strict in (False, True):
            out[strict] = choose(cands, R_["1.0"]["dl"], strict)
        t, note, adm = out[False]
        res[m] = {"tau": t, "note": note, "admissible": adm, "ref": "tau 1.0", "ref_dl": R_["1.0"]["dl"],
                  "alt_reading_strict": out[True][0]}
        ends = (min(taus, key=float), max(taus, key=float))
        if t in ends:
            nxt = TAU_EXT.get(t)
            if nxt and not have(f"{pref}_t{nxt}"):
                extend[m] = [nxt]
            res[m]["at_grid_end"] = True
    # --- hover-then-drop
    ref = row(f"{E}/G_HWref_r0.8_v0.6_t1.0.json")
    taus = TAUS + [t for t in TAU_EXT.values() if all(have(f"G_HW_r{r}_v{s}_t{t}") for r, s in HW_RV)]
    cands = []
    rows["HW"] = {"ref_r0.8_v0.6_t1.0": {k: v for k, v in ref.items() if k != "meta"}}
    for r, s in HW_RV:
        for t in taus:
            x = row(f"{E}/G_HW_r{r}_v{s}_t{t}.json")
            rows["HW"][f"r{r}_v{s}_t{t}"] = {k: v for k, v in x.items() if k != "meta"}
            cands.append(((r, s, t), x, (lg(t, 1.0), float(t), -float(r), float(s))))
    out = {strict: choose(cands, ref["dl"], strict) for strict in (True, False)}
    (r, s, t), note, adm = out[True]
    res["HW"] = {"r": r, "v": s, "tau": t, "note": note, "admissible": [f"r{a}_v{b}_t{c}" for a, b, c in adm],
                 "ref": "r0.8 v0.6 tau1.0", "ref_dl": ref["dl"], "alt_reading_inclusive": "r%s_v%s_t%s" % out[False][0],
                 "v_rel_med": rows["HW"][f"r{r}_v{s}_t{t}"]["v_rel_med"],
                 "rv_at_grid_end": {"r": r in ("0.3", "0.5"), "v": s in ("0.1", "0.3")}}
    if t in (min(taus, key=float), max(taus, key=float)):
        res["HW"]["at_grid_end"] = True
        nxt = TAU_EXT.get(t)
        if nxt and not all(have(f"G_HW_r{a}_v{b}_t{nxt}") for a, b in HW_RV):
            extend["HW"] = [nxt]
    # --- NMPC
    for v in ("1.0", "2.5"):
        m = f"NMv{v}"
        cs = CS + [c for c in C_EXT.values() if all(have(f"G_NMv{v}_qp{qp}_qu{qu}_c{c}") for qp, qu in NM_W)]
        cands, rows[m] = [], {}
        for qp, qu in NM_W:
            for c in cs:
                x = row(f"{E}/G_NMv{v}_qp{qp}_qu{qu}_c{c}.json")
                nk = x["meta"]["nmpc"]
                assert (nk["q_p_xy"], nk["q_p_z"], nk["q_u"], nk["dob_c"]) == (float(qp), float(qp), float(qu), float(c))
                rows[m][f"qp{qp}_qu{qu}_c{c}"] = {k: vv for k, vv in x.items() if k != "meta"}
                ndiff = (qp != "8") + (qu != "1") + (c != "0.5")
                cands.append(((qp, qu, c), x, (ndiff, lg(c, 0.5), float(c))))
        ref_dl = rows[m]["qp8_qu1_c0.5"]["dl"]
        out = {strict: choose(cands, ref_dl, strict) for strict in (False, True)}
        (qp, qu, c), note, adm = out[False]
        res[m] = {"qp": qp, "qu": qu, "c": c, "note": note, "admissible": [f"qp{a}_qu{b}_c{d}" for a, b, d in adm],
                  "ref": "qp8 qu1 c0.5 (frozen)", "ref_dl": ref_dl, "alt_reading_strict": "qp%s_qu%s_c%s" % out[True][0],
                  "weights_at_grid_end": {"qp": True, "qu": True}}
        if c in (min(cs, key=float), max(cs, key=float)):
            res[m]["at_grid_end"] = True
            nxt = C_EXT.get(c)
            if nxt and not all(have(f"G_NMv{v}_qp{a}_qu{b}_c{nxt}") for a, b in NM_W):
                extend[m] = [nxt]
    json.dump({"sel": res, "extend": extend, "rows": rows,
               "rule": "exp_078 sec. 0.4: tau-only and NMPC admissible if dl >= ref - 2.0 (inclusive), hover drop < 2.0 "
                       "(strict); min CEP50; ties nearer the reference setting; none admissible -> highest dl; one "
                       "extension of the tau / c axis when the choice sits at a grid end"},
              open(f"{R}/sel.json", "w"), indent=1, default=float)
    for m, x in res.items():
        print(m, json.dumps({k: v for k, v in x.items() if k != "admissible"}))
    print("extend:", json.dumps(extend))


{"regr": regr, "dry": dry, "sel": sel}[sys.argv[1]]()
