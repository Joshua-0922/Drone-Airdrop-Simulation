"""exp_071 checks. usage: e20_check.py regr | ksel
regr: episode-level identity of the no-flag regression runs against the paper/data JSONs (all common episode fields
      + summary). ksel: apply the pre-registered gain rule (exp_071 sec. 0.1) to the seed-1000 grid -> k_selected.json"""
import json, os, sys
import numpy as np
R = os.path.expanduser("~/yoonho_ws/isaac_verify_restore/out/e20")
PD = "/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation/paper/data"


def regr():
    out = {}
    for new, old in (("REGR_T2v1.0_s6000", f"{PD}/r1_ext/r1exp/eval/T2v1.0_dr1.0_s6000.json"),
                     ("REGR_SY_T2v1.0_s6000", f"{PD}/pair/eval/SY_T2v1.0_s6000.json")):
        a, b = json.load(open(f"{R}/eval/{new}.json")), json.load(open(old))
        ea, eb = a["episodes"], b["episodes"]
        ks = sorted(set(ea) & set(eb))
        diff = [k for k in ks if ea[k] != eb[k]]
        nan_eq = [k for k in diff if np.array_equal(np.asarray(ea[k], float), np.asarray(eb[k], float), equal_nan=True)]
        diff = [k for k in diff if k not in nan_eq]
        only = sorted(set(ea) ^ set(eb))
        out[new] = {"ref": old.replace(PD + "/", "paper/data/"), "fields_compared": len(ks), "fields_differing": diff,
                    "fields_only_in_one": only, "summary_identical": a["summary"] == b["summary"],
                    "identical": not diff}
        print(new, json.dumps(out[new]))
    json.dump(out, open(f"{R}/regr_check.json", "w"), indent=1)


def q50(f):
    e = json.load(open(f))["episodes"]
    land = np.asarray(e["landed"], bool)
    err = np.asarray(e["release_impact_err"], float)[land]
    return 100.0 * land.mean(), float(np.percentile(err, 50)), float(np.percentile(err, 90)), \
        float(np.nanmean(np.asarray(e["deliver_time_s"], float)[land])), int(land.sum())


def ksel():
    rows, k = {}, {}
    for arm in ("T2", "WC"):
        for v in ("1.0", "2.5"):
            base = q50(f"{R}/eval/K_{arm}v{v}_k0_s1000.json")
            rows[f"{arm}v{v}_k0"] = base
            cand = []
            for kk in ("0.5", "1", "2"):
                r = q50(f"{R}/eval/K_{arm}v{v}_k{kk}_s1000.json")
                rows[f"{arm}v{v}_k{kk}"] = r
                cand.append((kk, r))
            ok = [(kk, r) for kk, r in cand if r[0] >= base[0] - 2.0 - 1e-9]
            if ok:
                sel = min(ok, key=lambda x: (x[1][1], float(x[0])))
                note = "rule"
            else:
                sel = max(cand, key=lambda x: (x[1][0], -x[1][1], -float(x[0])))
                note = "no admissible k: highest delivery"
            k[f"{arm}v{v}"] = sel[0]
            k[f"{arm}v{v}_note"] = note
        k[f"{arm}v1.5"] = k[f"{arm}v1.0"]   # nearest grid speed (pre-registered)
    json.dump({"k": k, "rows": rows, "cols": ["dl %", "cep50", "cep90", "t s", "n delivered"]},
              open(f"{R}/k_selected.json", "w"), indent=1)
    for n, r in rows.items():
        print(f"{n:12s} dl {r[0]:5.1f}  cep50 {r[1]:.3f}  cep90 {r[2]:.3f}  t {r[3]:.2f}")
    print(k)


{"regr": regr, "ksel": ksel}[sys.argv[1]]()
