"""exp_076 checks (E20o-x1). usage: m1r4_check.py regr | ksel
regr: the new code copy (git archive 3cc090b) reproduces paper/data/e20o/eval/K_WCv1.0_k1_t2.0_s1000.json
      episode-for-episode (all common episode fields; scn_obs0 was dropped in the paper copy).
ksel: pre-registered rule E20o-x1 (35_advisor_decision_r4.md sec. 11.2 = exp_073 sec. 0.2 on the extended grid):
      15 candidates (9 existing tau in {0.5, 1, 2} + 6 new tau in {4, 8}) x k in {0.5, 1, 2}, base K_WCv1.0_k0_t1.0;
      admissible if dl >= base - 2.0; min CEP50; ties smaller k, tau closer to 1.0, smaller tau; none admissible ->
      highest dl (out of branch, advisor). Extension is done once only. -> kt_selected_x1.json"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
PD = "/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation/paper/data"
OLD = os.environ.get("E20O_EVAL", f"{PD}/e20o/eval")          # existing 9 + base (exp_073)
NEW = os.environ.get("M1R4_EVAL", f"{HERE}/eval")             # 6 new (this experiment)
KS, TS_OLD, TS_NEW = ("0.5", "1", "2"), ("0.5", "1.0", "2.0"), ("4.0", "8.0")
PREV = ("1", "2.0", 0.26391667127609253)                       # exp_073 selection and its seed-1000 CEP50


def regr():
    a = json.load(open(f"{NEW}/REGR_K_WCv1.0_k1_t2.0_s1000.json"))
    b = json.load(open(f"{OLD}/K_WCv1.0_k1_t2.0_s1000.json"))
    ea, eb = a["episodes"], b["episodes"]
    ks = sorted(set(ea) & set(eb))
    diff = [k for k in ks if ea[k] != eb[k]
            and not np.array_equal(np.asarray(ea[k], float), np.asarray(eb[k], float), equal_nan=True)]
    out = {"new": "REGR_K_WCv1.0_k1_t2.0_s1000", "ref": "paper/data/e20o/eval/K_WCv1.0_k1_t2.0_s1000.json",
           "fields_compared": len(ks), "fields_differing": diff, "fields_only_in_one": sorted(set(ea) ^ set(eb)),
           "summary_identical": a["summary"] == b["summary"], "meta_identical": a["meta"] == b["meta"],
           "identical": not diff}
    print(json.dumps(out))
    json.dump(out, open(f"{HERE}/regr_check.json", "w"), indent=1)


def q50(f):
    e = json.load(open(f))["episodes"]
    land = np.asarray(e["landed"], bool)
    err = np.asarray(e["release_impact_err"], float)[land]
    return 100.0 * land.mean(), float(np.percentile(err, 50)), float(np.percentile(err, 90)), \
        float(np.nanmean(np.asarray(e["deliver_time_s"], float)[land])), int(land.sum())


def ksel():
    base = q50(f"{OLD}/K_WCv1.0_k0_t1.0_s1000.json")
    rows, cand = {"WCv1.0_k0_t1.0": base}, []
    for k in KS:
        for t in TS_OLD + TS_NEW:
            r = q50(f"{(OLD if t in TS_OLD else NEW)}/K_WCv1.0_k{k}_t{t}_s1000.json")
            rows[f"WCv1.0_k{k}_t{t}"] = r
            cand.append((k, t, r))
    assert abs(rows["WCv1.0_k1_t2.0"][1] - PREV[2]) < 1e-12, "existing grid value changed"
    ok = [c for c in cand if c[2][0] >= base[0] - 2.0 - 1e-9]
    out_of_branch = []
    if ok:
        s = min(ok, key=lambda c: (c[2][1], float(c[0]), abs(float(c[1]) - 1.0), float(c[1])))
        note = "rule"
    else:
        s = max(cand, key=lambda c: (c[2][0], -c[2][1], -float(c[0])))
        note = "no admissible (k, tau): highest delivery"
        out_of_branch.append("all candidates violate the admissibility condition")
    if s[2][1] > PREV[2] + 1e-12:
        out_of_branch.append("new selection worse than 0.264 m at seed 1000 (implementation error suspected)")
    changed = (s[0], s[1]) != PREV[:2]
    tau_pos = "grid end (8 s)" if s[1] == "8.0" else ("2 s (now interior)" if s[1] == "2.0" else "interior")
    sel = {"WCv1.0": {"k": s[0], "tau": s[1], "note": note, "admissible": [f"k{c[0]}_t{c[1]}" for c in ok]}}
    json.dump({"sel": sel, "changed": changed, "previous": {"k": PREV[0], "tau": PREV[1], "cep50": PREV[2]},
               "tau_position": tau_pos, "out_of_branch": out_of_branch, "rows": rows,
               "cols": ["dl %", "cep50", "cep90", "t s", "n delivered"],
               "rule": "35_advisor_decision_r4 sec. 11.2 E20o-x1 = exp_073 sec. 0.2 on k {0.5,1,2} x tau {0.5,1,2,4,8}: "
                       "admissible if dl >= base(k=0, tau=1.0) - 2.0; min CEP50; ties smaller k, tau closer to 1.0, "
                       "smaller tau; none admissible -> highest dl"},
              open(f"{HERE}/kt_selected_x1.json", "w"), indent=1)
    for n, r in rows.items():
        print(f"{n:16s} dl {r[0]:5.1f}  cep50 {r[1]:.3f}  cep90 {r[2]:.3f}  t {r[3]:.2f}  n {r[4]}")
    print(json.dumps(sel), "changed", changed, tau_pos, out_of_branch)


{"regr": regr, "ksel": ksel}[sys.argv[1]]()
