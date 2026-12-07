"""exp_073 checks. usage: e20o_check.py regr | ksel
regr: episode-level identity of the no-new-flag regression runs against the paper/data JSONs (all common episode fields
      + summary). ksel: apply the pre-registered (k, tau) rule (exp_073 sec. 0.2) to the seed-1000 grid -> kt_selected.json"""
import json, os, sys
import numpy as np
R = os.path.expanduser("~/yoonho_ws/isaac_verify_restore/out/e20o")
PD = "/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation/paper/data"
KS, TS = ("0.5", "1", "2"), ("0.5", "1.0", "2.0")


def regr():
    out = {}
    for new, old in (("REGR_T2v1.0_s6000", f"{PD}/r1_ext/r1exp/eval/T2v1.0_dr1.0_s6000.json"),
                     ("REGR_E20_WCv1.0_k1_alt5.3_s6000", f"{PD}/e20/eval/E20_WCv1.0_k1_alt5.3_s6000.json"),
                     ("REGR_SYOB_WCv1.0_s6000", f"{PD}/pair/eval/SYOB_WCv1.0_s6000.json")):
        a, b = json.load(open(f"{R}/eval/{new}.json")), json.load(open(old))
        ea, eb = a["episodes"], b["episodes"]
        ks = sorted(set(ea) & set(eb))
        diff = [k for k in ks if ea[k] != eb[k]]
        nan_eq = [k for k in diff if np.array_equal(np.asarray(ea[k], float), np.asarray(eb[k], float), equal_nan=True)]
        diff = [k for k in diff if k not in nan_eq]
        only = sorted(set(ea) ^ set(eb))
        out[new] = {"ref": old.replace(PD + "/", "paper/data/"), "fields_compared": len(ks), "fields_differing": diff,
                    "fields_only_in_one": only, "summary_identical": a["summary"] == b["summary"],
                    "meta_identical": a["meta"] == b["meta"], "identical": not diff}
        print(new, json.dumps(out[new]))
    json.dump(out, open(f"{R}/regr_check.json", "w"), indent=1)


def q50(f):
    e = json.load(open(f))["episodes"]
    land = np.asarray(e["landed"], bool)
    err = np.asarray(e["release_impact_err"], float)[land]
    return 100.0 * land.mean(), float(np.percentile(err, 50)), float(np.percentile(err, 90)), \
        float(np.nanmean(np.asarray(e["deliver_time_s"], float)[land])), int(land.sum())


def ksel():
    rows, sel = {}, {}
    for v in ("1.0", "2.5"):
        base = q50(f"{R}/eval/K_WCv{v}_k0_t1.0_s1000.json")
        rows[f"WCv{v}_k0_t1.0"] = base
        cand = []
        for k in KS:
            for t in TS:
                r = q50(f"{R}/eval/K_WCv{v}_k{k}_t{t}_s1000.json")
                rows[f"WCv{v}_k{k}_t{t}"] = r
                cand.append((k, t, r))
        ok = [c for c in cand if c[2][0] >= base[0] - 2.0 - 1e-9]
        if ok:   # min CEP50; ties: smaller k, tau closer to 1.0, smaller tau
            s = min(ok, key=lambda c: (c[2][1], float(c[0]), abs(float(c[1]) - 1.0), float(c[1])))
            note = "rule"
        else:    # highest delivery; ties: smaller median, smaller k
            s = max(cand, key=lambda c: (c[2][0], -c[2][1], -float(c[0])))
            note = "no admissible (k, tau): highest delivery"
        sel[f"WCv{v}"] = {"k": s[0], "tau": s[1], "note": note, "admissible": [f"k{c[0]}_t{c[1]}" for c in ok]}
    json.dump({"sel": sel, "rows": rows, "cols": ["dl %", "cep50", "cep90", "t s", "n delivered"],
               "rule": "exp_073 sec. 0.2: admissible if dl >= base(k=0, tau=1.0) - 2.0; min CEP50; ties smaller k, "
                       "tau closer to 1.0, smaller tau; none admissible -> highest dl"},
              open(f"{R}/kt_selected.json", "w"), indent=1)
    for n, r in rows.items():
        print(f"{n:16s} dl {r[0]:5.1f}  cep50 {r[1]:.3f}  cep90 {r[2]:.3f}  t {r[3]:.2f}  n {r[4]}")
    print(json.dumps(sel))


{"regr": regr, "ksel": ksel}[sys.argv[1]]()
