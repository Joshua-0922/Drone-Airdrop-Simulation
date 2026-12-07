"""r1 extra experiments, CPU aggregation of everything under paper/data/r1_ext (+ m4_fresh, stat10, base9, hand9, grus8).

  ~/yoonho_ws/env_isaaclab/bin/python paper/data/r1_ext/agg_r1_ext.py > paper/data/r1_ext/agg_r1_ext.md
  (writes paper/data/r1_ext/r1_ext_stats.json; about 3-5 min, numpy only)

Parts
  A  exp_066, fresh eval seeds {6000,7000,8000}, local: Table III rows (+ L0 / RMR / GRU from m4_fresh), TRUEW reference,
     rule baselines and the hover-rule fix, constant-bias row at s=1 and s=0, hover threshold grid on validation seed 1000.
  B  M1 (other session), for each eval-seed set {3000,4000,5000} / {6000,7000,8000} that is on disk, local. Arms, gains,
     conditions and seeds are discovered from the folder listing of final/ and e2e/eval/ (nothing hard-coded), so the
     script can simply be re-run after the copy of the other session's chain is refreshed: WIND / TRUEW on the frozen policy (paired with local L0 / RMR
     from m4_fresh), rule arms with onboard wind estimate (windccip = WC, bottledrop = BD, hoverwind = HW, + true-wind
     variants), NMPC, end-to-end policies (E2E 1a / 1b, policy seed 1), condition sweep of the rule arms.
  C  bookkeeping: shared scenario counts between every group, regression checks, missing conditions of the rule chain.

Metrics = _stat10_boot.stats (error / time / release statistics over delivered episodes; rates over all episodes).
Pairing: rows re-ordered by the scenario id (eval seed, round(payload_bc_scale,7), round(release_delay,7)). Arms whose id
lists are identical share one resample index (paired). Arms with no common id are resampled independently (unpaired).
Partial overlap is reported and treated as unpaired. Bootstrap: percentile 95%, B = 10,000 resamples of the 600 scenarios
(cluster: one scenario carries all policy seeds), rng 20261207 (same as abl_ci/ablation_ci.py). Policy seeds fixed, except
the two-level bootstrap (policy seed -> scenario, 2,000 resamples).
"""
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(DATA))
sys.path.insert(0, f"{REPO}/isaac_lab")
import _stat10_boot as SB  # noqa: E402  (stats / ci / summarise / diff only; its B and paths are not used)

B, RNG = 10000, 20261207
NEW, OLD = (6000, 7000, 8000), (3000, 4000, 5000)
L0S = ("s1", "s2", "s4")
FIELDS = SB.FIELDS + ("cause",)
E66, M4, FIN, E2E = f"{HERE}/r1exp/eval", f"{DATA}/m4_fresh/eval", f"{HERE}/final", f"{HERE}/e2e/eval"
CAUSES = ['success', 'crash', 'overspeed', 'bad_attitude', 'out_of_range', 'max_altitude', 'overshoot', 'stagnation',
          'timeout', 'delivered_miss/other']
rng = np.random.default_rng(RNG)
_IDX = {}


def idx_for(ids, k=None):
    """one resample index per distinct scenario-id list (identical lists -> paired). k: force an independent index."""
    key = (tuple(ids), k)
    if key not in _IDX:
        _IDX[key] = rng.integers(0, len(ids), (B, len(ids)))
    return _IDX[key]


def load1(f, align=True):
    r = json.load(open(f))
    e = r["episodes"]
    key = list(zip(np.round(e["payload_bc_scale"], 7), np.round(e["release_delay"], 7)))
    n = len(key)
    if align and len(set(key)) != n:
        align = False
    o = sorted(range(n), key=key.__getitem__) if align else list(range(n))
    s = r["meta"]["seed"]
    return {k: np.asarray(e[k], float)[o] for k in FIELDS}, [(s,) + key[i] for i in o], align


def load(pat, seeds, l0=None, align=True):
    """pattern with %s (l0) and %d (seed) or only %d -> ({field: (n,)}, ids, aligned)"""
    cols, ids, al = {k: [] for k in FIELDS}, [], True
    for s in seeds:
        f = pat % ((l0, s) if l0 else s)
        d, i, a = load1(f, align)
        al &= a
        ids += i
        for k in FIELDS:
            cols[k].append(d[k])
    d = {k: np.concatenate(v) for k, v in cols.items()}
    d["landed"] = d["landed"].astype(bool)
    return d, ids, al


class Arm:
    """an arm = K policy cells over the same scenario list; d: {field: (K, n)}"""

    def __init__(self, name, cells, unpaired_key=None):
        self.name = name
        ids = cells[0][1]
        assert all(c[1] == ids for c in cells), f"{name}: policy cells not aligned"
        self.ids, self.aligned = ids, all(c[2] for c in cells)
        self.d = {k: np.stack([c[0][k] for c in cells]) for k in FIELDS}
        self.d["landed"] = self.d["landed"].astype(bool)
        self.idx = idx_for(ids, unpaired_key if (unpaired_key or not self.aligned) else None)
        self.pt = SB.stats(self.d)
        self.bs = SB.stats(self.d, self.idx)
        self.summary = SB.summarise(self.pt, self.bs) | self.extra()

    def extra(self):
        land = self.d["landed"].ravel()
        c = self.d["cause"].ravel().astype(int)
        return dict(v_med=float(np.median(self.d["release_speed_xy"].ravel()[land])),
                    alt_med=float(np.median(self.d["release_alt"].ravel()[land])),
                    t_med=float(np.median(self.d["deliver_time_s"].ravel()[land])),
                    causes={CAUSES[i]: int((c == i).sum()) for i in range(len(CAUSES)) if (c == i).sum()},
                    n_undelivered=int((~land).sum()), n_total=int(land.size), K=int(self.d["landed"].shape[0]))

    def sub(self, k):
        """one policy cell as an Arm-like object (same index)"""
        o = object.__new__(Arm)
        o.name, o.ids, o.aligned, o.idx = f"{self.name}[{k}]", self.ids, self.aligned, self.idx
        o.d = {f: v[k:k + 1] for f, v in self.d.items()}
        o.pt, o.bs = SB.stats(o.d), SB.stats(o.d, o.idx)
        o.summary = SB.summarise(o.pt, o.bs) | o.extra()
        return o


def shared(a, b):
    return len(set(a.ids) & set(b.ids))


def dif(a, b):
    """a minus b, paired iff same scenario list (same index)"""
    p = a.ids == b.ids and a.idx is b.idx
    return SB.diff(a.pt, a.bs, b.pt, b.bs) | {"paired": bool(p), "shared": shared(a, b)}


def learned(name, pat, seeds, l0s=L0S, align=True):
    return Arm(name, [load(pat, seeds, l, align) for l in l0s])


def single(name, pat, seeds, align=True, ukey=None):
    return Arm(name, [load(pat, seeds, None, align)], unpaired_key=ukey)


def ok(*pats):
    return all(os.path.exists(p) for p in pats)


def two_level(arms, pairs, reps=2000):
    """policy seed -> scenario resample; relative CEP50 change % of each pair"""
    r2 = np.random.default_rng(RNG + 1)
    K, n = arms[pairs[0][0]].d["landed"].shape
    out = {f"{a}-{b}": [] for a, b in pairs}
    for _ in range(reps):
        ks = r2.integers(0, K, K)
        ix = r2.integers(0, n, (1, n))
        st = {a: SB.stats({f: v[ks] for f, v in arms[a].d.items()}, ix) for a in {x for p in pairs for x in p}}
        for a, b in pairs:
            out[f"{a}-{b}"].append(100 * (st[a]["cep50"][0] / st[b]["cep50"][0] - 1))
    return {k: SB.ci(100 * (arms[k.split("-")[0]].pt["cep50"][0] / arms[k.split("-", 1)[1]].pt["cep50"][0] - 1), np.array(v))
            for k, v in out.items()}


def verdict(ci):
    """M1 (11 sec. 6.3): RMR - WIND. upper < 0 -> 갑, lower > 0 -> 병, else 을"""
    return "갑" if ci[2] < 0 else ("병" if ci[1] > 0 else "을")


# =====================================================================================================================
def part_a():
    res = {}
    # ---------- learned arms, s = 1 ----------
    P = {"L0": f"{M4}/L0_%s_dr1.0_s%d.json", "RMR": f"{M4}/HAND_%s_dr1.0_s%d.json", "GRU": f"{M4}/GRU_%s_dr1.0_s%d.json",
         "CONST": f"{E66}/CONST_%s_dr1.0_s%d.json", "DRIFT_g1": f"{E66}/DRIFT_g1_%s_dr1.0_s%d.json",
         "DRIFT_g0.5": f"{E66}/DRIFT_g0.5_%s_dr1.0_s%d.json", "TRUEW": f"{E66}/TRUEW_%s_dr1.0_s%d.json",
         "OBSPATH": f"{E66}/OBSPATH_%s_dr1.0_s%d.json", "GATE": f"{E66}/GATE_%s_dr1.0_s%d.json",
         "OBS": f"{E66}/OBS_%s_dr1.0_s%d.json", "N300": f"{E66}/N300_%s_dr1.0_s%d.json",
         "N1000": f"{E66}/N1000_%s_dr1.0_s%d.json"}
    A = {a: learned(a, p, NEW) for a, p in P.items()}
    ref = A["L0"]
    assert all(A[a].ids == ref.ids for a in A), "learned arms (new seeds) not aligned"
    pairs = [(a, b) for a in A for b in ("L0", "RMR") if a != b]
    xp = [("DRIFT_g0.5", "DRIFT_g1"), ("N1000", "N300"), ("OBSPATH", "GRU"), ("TRUEW", "DRIFT_g0.5"), ("CONST", "L0")]
    r = {"shared_learned": len(ref.ids), "arm": {a: A[a].summary for a in A},
         "diff": {f"{a}-{b}": dif(A[a], A[b]) for a, b in pairs + xp}}
    g = lambda a, s: s["L0"]["cep50"] - s[a]["cep50"]
    pt = {a: A[a].pt for a in A}; bs = {a: A[a].bs for a in A}
    r["gain_share"] = {f"{a}/RMR gain %": SB.ci(100 * (g(a, pt) / g("RMR", pt))[0], 100 * g(a, bs) / g("RMR", bs))
                       for a in ("OBSPATH", "GATE", "DRIFT_g0.5", "OBS", "GRU", "CONST", "TRUEW", "N300", "N1000")}
    r["gain_share"]["interaction m (RMR - OBSPATH - GATE gains)"] = SB.ci(
        (g("RMR", pt) - g("OBSPATH", pt) - g("GATE", pt))[0], g("RMR", bs) - g("OBSPATH", bs) - g("GATE", bs))
    r["per_l0"] = {}
    for k, l in enumerate(L0S):
        S = {a: A[a].sub(k) for a in A}
        r["per_l0"][l] = {a: S[a].summary for a in S} | {f"{a}-{b}": dif(S[a], S[b]) for a, b in pairs + [("CONST", "L0")]}
    r["two_level_r50"] = two_level(A, pairs)
    # order check of the Table III groups (point CEP50, smaller first) against the old-seed server table
    old = json.load(open(f"{DATA}/abl_ci/ablation_ci.json"))["arm"]
    grp = {"학습 목표": ["RMR", "DRIFT_g0.5", "DRIFT_g1"], "주입 경로": ["RMR", "OBSPATH", "GATE"],
           "추정기": ["RMR", "GRU", "OBS"], "학습 기록 수": ["RMR", "N1000", "N300"]}
    oc = lambda a: (old[a]["cep50"][0] if isinstance(old[a]["cep50"], list) else old[a]["cep50"])
    r["order"] = {k: {"new": sorted(v, key=lambda a: A[a].pt["cep50"][0]), "old_server": sorted(v, key=oc)} for k, v in grp.items()}
    r["old_server_cep50"] = {a: oc(a) for a in old if a in A or a in ("L0", "RMR")}
    res["s1"] = r
    A1 = A

    # ---------- s = 0 (scenario id constant -> unpaired, one independent index per arm) ----------
    P0 = {"L0": f"{E66}/L0_%s_dr0_s%d.json", "RMR": f"{E66}/HAND_%s_dr0_s%d.json", "CONST": f"{E66}/CONST_%s_dr0_s%d.json"}
    A0 = {a: Arm(a, [load(p, NEW, l, align=False) for l in L0S], unpaired_key=f"s0_{a}") for a, p in P0.items()}
    pr0 = [("RMR", "L0"), ("CONST", "L0"), ("RMR", "CONST")]
    r0 = {"arm": {a: A0[a].summary for a in A0}, "diff": {f"{a}-{b}": dif(A0[a], A0[b]) for a, b in pr0}, "per_l0": {}}
    for k, l in enumerate(L0S):
        S = {a: A0[a].sub(k) for a in A0}
        r0["per_l0"][l] = {a: S[a].summary for a in S} | {f"{a}-{b}": dif(S[a], S[b]) for a, b in pr0}
    res["s0"] = r0

    # ---------- rule baselines, s = 1, new seeds ----------
    names = ["T0", "T2v1.0", "T2v1.5", "T2v2.5", "HW"] + sorted(
        {f.rsplit("_dr1.0", 1)[0] for f in os.listdir(E66) if f.startswith(("T0fix", "HWfix")) and f.endswith(".json")})
    BB = {b: single(b, f"{E66}/{b}_dr1.0_s%d.json", NEW) for b in names if ok(*[f"{E66}/{b}_dr1.0_s{s}.json" for s in NEW])}
    bref = BB["T0"]
    rb = {"arm": {b: BB[b].summary for b in BB}, "aligned_among": all(BB[b].ids == bref.ids for b in BB),
          "shared_with_learned": shared(bref, ref), "diff": {}}
    for b in BB:
        for a in ("L0", "RMR"):
            rb["diff"][f"{b}-{a}"] = dif(BB[b], A1[a])
    for b in BB:
        for y in ("T0", "HW"):
            if b.startswith(y + "fix"):
                rb["diff"][f"{b}-{y}"] = dif(BB[b], BB[y])
    rb["diff"]["T0fix_r0.5_v0.1-T0fix_r0.3_v0.3"] = dif(BB["T0fix_r0.5_v0.1"], BB["T0fix_r0.3_v0.3"])
    rb["diff"]["HWfix_r0.5_v0.1-T0fix_r0.5_v0.1"] = dif(BB["HWfix_r0.5_v0.1"], BB["T0fix_r0.5_v0.1"])
    res["base_new"] = rb

    # ---------- hover threshold grid, validation seed 1000 (pre-registered rule, 11 sec. 4.2) ----------
    hv = {}
    for arm in ("hover", "hoverwind"):
        rows = {}
        for f in sorted(os.listdir(E66)):
            if f.startswith(f"VAL_{arm}_r") and f.endswith("_s1000.json"):
                tag = f[len(f"VAL_{arm}_"):-len("_s1000.json")]
                x = single(f"VAL_{arm}_{tag}", f"{E66}/{f[:-len('_s1000.json')]}_s%d.json", (1000,), ukey=f"val_{arm}_{tag}")
                rows[tag] = {m: x.summary[m][0] for m in ("dl", "cep50", "cep90", "t")} | {
                    "v_med": x.summary["v_med"], "timeout": x.summary["causes"].get("timeout", 0),
                    "bad_attitude": x.summary["causes"].get("bad_attitude", 0), "n_undelivered": x.summary["n_undelivered"]}
        cur = rows.pop("r0.8_v0.6")
        sel = {}
        for name, allow in (("strict (<2.0 pp)", lambda d: d < 2.0 - 1e-9), ("lenient (<=2.0 pp)", lambda d: d <= 2.0 + 1e-9)):
            ok_ = {k: v for k, v in rows.items() if allow(cur["dl"] - v["dl"])}
            best = min(ok_, key=lambda k: ok_[k]["cep50"]) if ok_ else None
            sel[name] = {"chosen": best, "passing": sorted(ok_),
                         "name": None if best is None else ("정지 낙하" if rows[best]["v_med"] <= 0.15 else "근접 저속 낙하")}
        hv[arm] = {"current": cur, "grid": rows, "selection": sel}
    res["hover_val"] = hv
    return res, A1, BB


# =====================================================================================================================
def inventory():
    """scan final/ and e2e/eval/ -> {'pol': {(fam, g): {l0: {cond: {seeds}}}}, 'rule': {arm: {cond: {seeds}}}, 'e2e': {...}}.
    Nothing is hard-coded: re-running after the folder is refreshed picks up new arms, gains, conditions and seeds."""
    import re
    COND = r"(dr[0-9.]+|R26-30_dr[0-9.]+|steady|realA|realB|tau[0-9.]+)"
    rp = re.compile(rf"^(WIND|TRUEW)_g([0-9.]+)_(s[0-9])_{COND}_s([0-9]{{4}})$")
    rr = re.compile(rf"^(.+?)_{COND}_s([0-9]{{4}})$")
    re2 = re.compile(rf"^(E2E_[^_]+_s[0-9]_i[0-9]+)_{COND}_s([0-9]{{4}})$")
    inv = {"pol": {}, "rule": {}, "e2e": {}}
    for f in sorted(os.listdir(FIN)):
        if not f.endswith(".json") or f.endswith(".windest.json") or f.startswith(("REGR", "RENAME", "DRY", "VAL")):
            continue
        stem = f[:-5]
        m = rp.match(stem)
        if m:
            fam, g, l0, c, s = m.groups()
            inv["pol"].setdefault((fam, g), {}).setdefault(l0, {}).setdefault(c, set()).add(int(s)); continue
        m = rr.match(stem)
        if m:
            a, c, s = m.groups()
            inv["rule"].setdefault(a, {}).setdefault(c, set()).add(int(s))
    if os.path.isdir(E2E):
        for f in sorted(os.listdir(E2E)):
            m = re2.match(f[:-5]) if f.endswith(".json") else None
            if m:
                a, c, s = m.groups()
                inv["e2e"].setdefault(a, {}).setdefault(c, set()).add(int(s))
    return inv


# policy-specific gain chosen on validation seed 1000 (paper/data/r1_ext/windreg/val_tables.md, min CEP50 per policy)
SEL = {"WIND": {"s1": "0.5", "s2": "0.75", "s4": "0.5"}, "TRUEW": {"s1": "0.5", "s2": "0.5", "s4": "0.75"}}


def part_b(A1):
    res = {"inventory": None}
    inv = inventory()
    res["inventory"] = {"pol": {f"{k[0]}_g{k[1]}": {l: {c: sorted(s) for c, s in v.items()} for l, v in d.items()} for k, d in inv["pol"].items()},
                        "rule": {a: {c: sorted(s) for c, s in d.items()} for a, d in inv["rule"].items()},
                        "e2e": {a: {c: sorted(s) for c, s in d.items()} for a, d in inv["e2e"].items()}}
    full = lambda seedset, seeds: set(seedset) <= set(seeds)
    S = {"L0": learned("L0srv", f"{DATA}/grus8/pool/L0_%s_dr1.0_s%d.json", OLD),
         "RMR": learned("RMRsrv", f"{DATA}/hand9/eval/HAND_%s_dr1.0_s%d.json", OLD)}
    res["learned"], res["rule"], res["e2e"] = {}, {}, {}
    out_A, out_R = {}, {}
    for tag, SS in (("old", OLD), ("new", NEW)):
        # ---------- arms on the frozen policy (paired with local L0 / RMR of the same seed set) ----------
        A = {"L0": learned("L0", f"{M4}/L0_%s_dr1.0_s%d.json", SS), "RMR": learned("RMR", f"{M4}/HAND_%s_dr1.0_s%d.json", SS),
             "GRU": learned("GRU", f"{M4}/GRU_%s_dr1.0_s%d.json", SS)}
        for (fam, g), d in sorted(inv["pol"].items()):
            if all(l in d and full(SS, d[l].get("dr1.0", ())) for l in L0S):
                A[f"{fam}_g{g}"] = learned(f"{fam}_g{g}", f"{FIN}/{fam}_g{g}_%s_dr1.0_s%d.json", SS)
        sel_missing = {}
        for fam, gs in SEL.items():   # policy-specific gain row, built from the per-policy files
            miss = [f"{fam}_g{gs[l]}_{l}" for l in L0S if not full(SS, inv["pol"].get((fam, gs[l]), {}).get(l, {}).get("dr1.0", ()))]
            sel_missing[fam] = miss
            if not miss:
                A[f"{fam}_sel"] = Arm(f"{fam}_sel", [load(f"{FIN}/{fam}_g{gs[l]}_{l}_dr1.0_s%d.json", SS) for l in L0S])
        if len(A) == 3 and tag == "new":
            res["learned"][tag] = {"note": "no WIND / TRUEW file on the fresh seeds", "sel_missing": sel_missing}
        else:
            ref = A["L0"]
            assert all(A[a].ids == ref.ids for a in A), f"{tag}: arms on the frozen policy not aligned"
            pairs = [(a, b) for a in A for b in ("L0", "RMR") if a != b]
            pairs += [("RMR", a) for a in A if a.startswith("WIND")] + [(a, "WIND_g0.5") for a in A if a.startswith("TRUEW") and "WIND_g0.5" in A]
            pairs = list(dict.fromkeys(pairs))
            r = {"arm": {a: A[a].summary for a in A}, "diff": {f"{a}-{b}": dif(A[a], A[b]) for a, b in pairs},
                 "per_l0": {}, "sel_missing": sel_missing}
            for k, l in enumerate(L0S):
                Sx = {a: A[a].sub(k) for a in A}
                r["per_l0"][l] = {a: Sx[a].summary for a in Sx} | {f"{a}-{b}": dif(Sx[a], Sx[b]) for a, b in pairs}
            wl = [a for a in ("WIND_sel", "WIND_g0.5") if a in A]
            r["two_level_r50"] = two_level(A, [("RMR", w) for w in wl] + [("RMR", "L0")])
            # M1 verdict (11 sec. 6.3): policy-specific gain if available (the pre-registered rule), else the common 0.5
            r["M1_verdict"] = {}
            for w in wl:
                d = r["diff"][f"RMR-{w}"]
                r["M1_verdict"][w] = {"r50": d["r50"], "d50": d["d50"], "paired": d["paired"], "verdict": verdict(d["r50"]),
                                      "rule_conform": w == "WIND_sel",
                                      "per_l0": {l: (r["per_l0"][l][f"RMR-{w}"]["r50"], verdict(r["per_l0"][l][f"RMR-{w}"]["r50"])) for l in L0S},
                                      "two_level": r["two_level_r50"][f"RMR-{w}"]}
            res["learned"][tag] = r
            out_A[tag] = A
        # ---------- end-to-end policies (policy seed 1) ----------
        EE = {}
        for a, d in inv["e2e"].items():
            if full(SS, d.get("dr1.0", ())):
                EE[a] = single(a, f"{E2E}/{a}_dr1.0_s%d.json", SS)
        if EE:
            s1 = {a: A[a].sub(0) for a in ("L0", "RMR")}
            re_ = {"arm": {e: EE[e].summary for e in EE}, "diff": {}, "shared_with_learned": {e: shared(EE[e], A["L0"]) for e in EE}}
            for e in EE:
                for a in ("L0", "RMR"):
                    re_["diff"][f"{e}-{a}_s1"] = dif(EE[e], s1[a])
                    re_["diff"][f"{e}-{a}_pooled"] = dif(EE[e], A[a])
            res["e2e"][tag] = re_
        # ---------- rule arms (+ NMPC), s = 1 ----------
        R = {}
        for a, d in sorted(inv["rule"].items()):
            if full(SS, d.get("dr1.0", ())):
                R[a] = single(a, f"{FIN}/{a}_dr1.0_s%d.json", SS)
        if tag == "old":   # scripted baselines from base9 (bit-identical server vs local, session 12-07 sec. 2)
            for b in ("T0", "T2v1.0", "T2v1.5", "T2v2.5"):
                if b not in R and ok(*[f"{DATA}/base9/eval/{b}_dr1.0_s{s}.json" for s in SS]):
                    R[b] = single(b, f"{DATA}/base9/eval/{b}_dr1.0_s%d.json", SS)
        else:              # exp_066 baselines on the fresh seeds (same rule script, same scenario list)
            for f in sorted(os.listdir(E66)):
                m = f[:-len("_dr1.0_s6000.json")] if f.endswith("_dr1.0_s6000.json") else None
                if m and m not in R and not m.startswith(("REGR", "DRY", "L0", "HAND", "CONST", "DRIFT", "GATE", "OBS", "N300", "N1000", "TRUEW")) \
                        and ok(*[f"{E66}/{m}_dr1.0_s{s}.json" for s in SS]):
                    R[m] = single(m, f"{E66}/{m}_dr1.0_s%d.json", SS)
        if not R:
            continue
        r0 = next(iter(R.values()))
        rres = {"arm": {b: R[b].summary for b in R}, "aligned": {b: R[b].ids == r0.ids for b in R},
                "shared_with_learned": {b: shared(R[b], A["L0"]) for b in R}, "diff": {}}
        for b in R:
            for a in ("L0", "RMR"):
                rres["diff"][f"{b}-{a}_local"] = dif(R[b], A[a])
            if tag == "old":
                rres["diff"][f"{b}-RMR_server"] = dif(R[b], S["RMR"])
        import re as _re
        for b in R:   # wind-estimating arm vs its no-wind counterpart at the same speed, true-wind vs estimate, NMPC vs T2
            m = _re.match(r"^(WC|BD|NMPC|WCTRUE)v([0-9.]+)$", b)
            if m:
                fam, v = m.groups()
                for y in ([f"T2v{v}"] + ([f"WCv{v}"] if fam in ("BD", "WCTRUE", "NMPC") else [])):
                    if y in R:
                        rres["diff"][f"{b}-{y}"] = dif(R[b], R[y])
            for x, y in (("HW", "T0"), ("HWTRUE", "HW")):
                if b == x and y in R:
                    rres["diff"][f"{x}-{y}"] = dif(R[x], R[y])
        we = {}
        for b in R:
            est, tru, trm = [], [], []
            for s in SS:
                for d_ in (FIN, E66):
                    f = f"{d_}/{b}_dr1.0_s{s}.windest.json"
                    if os.path.exists(f):
                        w = json.load(open(f)); est += w["est_xy"]; tru += w["true_xy"]; trm += w["true_mean_xy"]; break
            if est:
                e = np.linalg.norm(np.array(est) - np.array(tru), axis=1); em = np.linalg.norm(np.array(est) - np.array(trm), axis=1)
                we[b] = dict(n=len(e), rmse=float(np.sqrt((e ** 2).mean())), p50=float(np.median(e)), p90=float(np.percentile(e, 90)),
                             rmse_vs_mean=float(np.sqrt((em ** 2).mean())), bias=list(np.mean(np.array(est) - np.array(tru), 0)))
        rres["wind_estimate"] = we
        res["rule"][tag] = rres
        out_R[tag] = R
    res["server_old"] = {"arm": {a: S[a].summary for a in S}, "shared_with_local": shared(S["L0"], out_A["old"]["L0"])}

    # ---------- condition sweep (rule arms, old seeds) + learned server values from stat10; conditions read from disk ----------
    st = json.load(open(f"{DATA}/stat10/stats.json"))["arm"]
    base9 = {}
    for f in os.listdir(f"{DATA}/base9/eval"):
        stem, s = f[:-5].rsplit("_s", 1)
        a, c = stem.split("_", 1)
        if a.startswith(("T0", "T2")):
            base9.setdefault(a, {}).setdefault(c, set()).add(int(s))
    arms = sorted({a for a, d in inv["rule"].items() if len(d) > 1} | set(base9))
    conds = list(dict.fromkeys(list(st) + sorted({c for d in list(inv["rule"].values()) + list(base9.values()) for c in d})))
    sw, partial = {}, []
    for c in conds:
        sw[c] = {}
        for b in arms:
            got = None
            for src, d in (("final", inv["rule"].get(b, {})), ("base9", base9.get(b, {}))):
                seeds = tuple(s for s in OLD if s in d.get(c, ()))
                if seeds:
                    got = (f"{FIN}/{b}_{c}_s%d.json" if src == "final" else f"{DATA}/base9/eval/{b}_{c}_s%d.json", seeds, src); break
            if got is None:
                continue
            p, seeds, src = got
            if len(seeds) < 3:
                partial.append((b, c, [s for s in OLD if s not in seeds]))
            x = single(f"{b}_{c}", p, seeds, align=(c != "dr0"), ukey=f"sw_{b}_{c}")
            sw[c][b] = {m: x.summary[m] for m in ("cep50", "cep90", "dl", "t")} | {"seeds": list(seeds), "src": src}
        for a in ("L0", "RMR", "GRU"):
            if c in st and a in st[c]:
                sw[c][f"{a}_server"] = {m: st[c][a][m] for m in ("cep50", "cep90", "dl", "t")}
    res["sweep"] = {"cond": sw, "partial_seed_cells": partial,
                    "empty_cells": [(b, c) for c in conds for b in arms if b not in sw[c]]}
    return res, out_A["old"], out_R["old"]


# =====================================================================================================================
def part_c(A1, BB, AO, R):
    out = {}
    # regression: exp_066 REGR vs m4_fresh (new seed 6000), other-session REGR / RENAME_REGR vs m4_fresh / base9 (seed 3000)
    def eq(f1, f2, align=True):
        a, ia, _ = load1(f1, align); b, ib, _ = load1(f2, align)
        if ia != ib:
            return {"same_ids": False, "shared": len(set(ia) & set(ib))}
        la, lb = a["landed"].astype(bool), b["landed"].astype(bool)
        m = la & lb
        dd = np.abs(a["release_impact_err"][m] - b["release_impact_err"][m])
        return {"same_ids": True, "landed_equal": bool((la == lb).all()), "max_abs_err_diff": float(dd.max()) if dd.size else None}
    chk = {}
    pairs = [(f"{E66}/REGR_L0_s1_dr1.0_s6000.json", f"{M4}/L0_s1_dr1.0_s6000.json"),
             (f"{E66}/REGR_HAND_s1_dr1.0_s6000.json", f"{M4}/HAND_s1_dr1.0_s6000.json"),
             (f"{FIN}/REGR_L0_s1_dr1.0_s3000.json", f"{M4}/L0_s1_dr1.0_s3000.json"),
             (f"{FIN}/REGR_HAND_s1_dr1.0_s3000.json", f"{M4}/HAND_s1_dr1.0_s3000.json"),
             (f"{FIN}/RENAME_REGR_L0_s1_s3000.json", f"{M4}/L0_s1_dr1.0_s3000.json"),
             (f"{FIN}/RENAME_REGR_HAND_s1_s3000.json", f"{M4}/HAND_s1_dr1.0_s3000.json"),
             (f"{FIN}/REGR_T0_dr1.0_s3000.json", f"{DATA}/base9/eval/T0_dr1.0_s3000.json"),
             (f"{FIN}/REGR_T2v1.0_dr1.0_s3000.json", f"{DATA}/base9/eval/T2v1.0_dr1.0_s3000.json"),
             (f"{FIN}/RENAME_REGR_T2v1.0_s3000.json", f"{DATA}/base9/eval/T2v1.0_dr1.0_s3000.json")]
    for f1, f2 in pairs:
        if ok(f1, f2):
            chk[f"{os.path.basename(f1)} vs {os.path.relpath(f2, DATA)}"] = eq(f1, f2)
    out["regression"] = chk
    # shared scenario counts
    out["shared"] = {
        "learned_new vs base_new (exp_066)": shared(A1["L0"], BB["T0"]),
        "learned_old_local vs rule_old (WCv1.0)": shared(AO["L0"], R["WCv1.0"]) if "WCv1.0" in R else None,
        "learned_old_local vs base9 T0": shared(AO["L0"], R["T0"]),
        "rule_old WCv1.0 vs base9 T0": shared(R["WCv1.0"], R["T0"]) if "WCv1.0" in R else None,
        "rule_old WCv1.0 vs NMPCv1.0": shared(R["WCv1.0"], R["NMPCv1.0"]) if {"WCv1.0", "NMPCv1.0"} <= set(R) else None,
        "learned_new vs learned_old": shared(A1["L0"], AO["L0"]),
    }
    # rule-chain bookkeeping: stage 1 (s=1), 2 (s sweep + 26-30 m), 3 (wind structure) for the arms seen on disk
    files = [f for f in os.listdir(FIN) if f.endswith(".json") and not f.endswith(".windest.json")]
    have = {}
    for f in files:
        stem, s = f[:-5].rsplit("_s", 1)
        have.setdefault(stem, []).append(int(s))
    incomplete = {k: sorted(v) for k, v in have.items() if len(v) < 3 and not k.startswith(("REGR", "RENAME"))}
    out["rule_chain_incomplete_conditions"] = incomplete
    return out


# =====================================================================================================================
def f3(v, p=3, sign=False):
    s = f"{{:{'+' if sign else ''}.{p}f}}"
    return f"{s.format(v[0])} [{s.format(v[1])}, {s.format(v[2])}]"


def sig(d, m):
    return "\\*" if d["sig"][m] else ""


def md(res):
    p = print
    a = res["A"]
    p("# agg_r1_ext — r1 추가 실험 집계 (CPU)\n")
    p(f"부트스트랩 {B}회(시나리오 600개 재표집, 정책 seed 묶음), 난수 seed {RNG}, 백분위 95% 구간. \\* = 구간이 0을 포함하지 않음. "
      "비쌍 비교는 독립 재표집. 2단계(정책 seed → 시나리오) 2,000회.\n")
    # ---- A s1
    r = a["s1"]
    p("## A1. 표 III 행, $s=1$, 새 seed {6000, 7000, 8000}, 로컬, 정책 seed 1·2·4 합산 1800 에피소드 (쌍)\n")
    p(f"학습 팔 공유 시나리오: {r['shared_learned']} / 600 (모든 팔 동일 목록 확인)\n")
    p("| 행 | 배달률 % | 배달 시간 s | CEP50 m | CEP90 m | ≤0.5 m % | 낙하 속도 중앙값 | ΔCEP50 % 대 L0 | ΔCEP90 % 대 L0 | ΔCEP50 % 대 RMR | ΔCEP50 m 대 RMR | Δ배달률 pp 대 L0 | 2단계 ΔCEP50 % 대 L0 | 구 seed 서버 CEP50 |")
    p("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for k, x in r["arm"].items():
        dl, dr, tl = r["diff"].get(f"{k}-L0"), r["diff"].get(f"{k}-RMR"), r["two_level_r50"].get(f"{k}-L0")
        c = lambda dd, m, q=1: (f3(dd[m], q, 1) + sig(dd, m)) if dd else "—"
        old = r["old_server_cep50"].get(k)
        old = f"{old:.3f}" if old else "—"
        p(f"| `{k}` | {x['dl'][0]:.1f} | {x['t'][0]:.2f} | {f3(x['cep50'])} | {f3(x['cep90'])} | {x['s05'][0]:.1f} | {x['v_med']:.2f} | "
          f"{c(dl, 'r50')} | {c(dl, 'r90')} | {c(dr, 'r50')} | {c(dr, 'd50', 3)} | {c(dl, 'ddl')} | {f3(tl, 1, 1) if tl else '—'} | "
          f"{old} |")
    p("\n추가 비교:\n")
    for k in ("DRIFT_g0.5-DRIFT_g1", "N1000-N300", "OBSPATH-GRU", "TRUEW-DRIFT_g0.5", "CONST-L0"):
        v = r["diff"][k]
        p(f"- {k}: ΔCEP50 {f3(v['r50'], 1, 1)}{sig(v, 'r50')} %, {f3(v['d50'], 3, 1)}{sig(v, 'd50')} m; ΔCEP90 {f3(v['r90'], 1, 1)}{sig(v, 'r90')} %")
    for k, v in r["gain_share"].items():
        p(f"- {k}: {f3(v, 1 if '%' in k else 3, 1)}")
    p("\n묶음 안 순서(CEP50 작은 순): " + "; ".join(f"{k}: 새 {' < '.join(v['new'])} / 구 서버 {' < '.join(v['old_server'])}"
                                       + (" (같음)" if v['new'] == v['old_server'] else " (**바뀜**)") for k, v in r["order"].items()))
    p("\n### 정책 seed별 CEP50 m / ΔCEP50 % 대 L0 / 대 RMR (600 시나리오, 쌍)\n")
    p("| 행 | seed 1 | seed 2 | seed 4 |\n|---|---|---|---|")
    for k in r["arm"]:
        cells = []
        for l in L0S:
            q = r["per_l0"][l]
            s_ = f"{q[k]['cep50'][0]:.3f}"
            for b in ("L0", "RMR"):
                kk = f"{k}-{b}"
                s_ += f" / {f3(q[kk]['r50'], 1, 1)}{sig(q[kk], 'r50')}" if kk in q else " / —"
            cells.append(s_)
        p(f"| `{k}` | " + " | ".join(cells) + " |")
    # ---- A s0
    r = a["s0"]
    p("\n## A2. 상수 편향 행, $s=0$ (시나리오 식별값이 상수라 비쌍)\n")
    p("| 팔 | 배달률 % | CEP50 m | CEP90 m | ≤0.5 m % |\n|---|---|---|---|---|")
    for k, x in r["arm"].items():
        p(f"| `{k}` | {x['dl'][0]:.1f} | {f3(x['cep50'])} | {f3(x['cep90'])} | {x['s05'][0]:.1f} |")
    for k, v in r["diff"].items():
        p(f"- {k}: ΔCEP50 {f3(v['r50'], 1, 1)}{sig(v, 'r50')} %, ΔCEP90 {f3(v['r90'], 1, 1)}{sig(v, 'r90')} %")
    p("\n정책 seed별 CEP50 (L0 / RMR / CONST) 와 CONST − L0 ΔCEP50 %:\n")
    for l in L0S:
        q = r["per_l0"][l]
        p(f"- {l}: {q['L0']['cep50'][0]:.3f} / {q['RMR']['cep50'][0]:.3f} / {q['CONST']['cep50'][0]:.3f}; CONST−L0 {f3(q['CONST-L0']['r50'], 1, 1)}{sig(q['CONST-L0'], 'r50')}; RMR−L0 {f3(q['RMR-L0']['r50'], 1, 1)}{sig(q['RMR-L0'], 'r50')}")
    # ---- A base
    r = a["base_new"]
    p(f"\n## A3. 규칙 기준선, $s=1$, 새 seed, 로컬 (기준선끼리 시나리오 일치: {r['aligned_among']}, 학습 팔과 공유 시나리오: {r['shared_with_learned']} / 600)\n")
    p("| 팔 | 배달률 % | 배달 시간 s (평균) | CEP50 m | CEP90 m | ≤0.5 m % | 낙하 속도 중앙값 m/s | 시간 초과 | 자세 종료 | ΔCEP50 % 대 L0 (비쌍) | ΔCEP50 % 대 RMR (비쌍) |")
    p("|---|---|---|---|---|---|---|---|---|---|---|")
    for b, x in r["arm"].items():
        dl, dr = r["diff"][f"{b}-L0"], r["diff"][f"{b}-RMR"]
        p(f"| `{b}` | {x['dl'][0]:.1f} | {x['t'][0]:.2f} | {f3(x['cep50'])} | {f3(x['cep90'])} | {x['s05'][0]:.1f} | {x['v_med']:.2f} | "
          f"{x['causes'].get('timeout', 0)} | {x['causes'].get('bad_attitude', 0)} | {f3(dl['r50'], 1, 1)}{sig(dl, 'r50')} | {f3(dr['r50'], 1, 1)}{sig(dr, 'r50')} |")
    for k, v in r["diff"].items():
        if not k.endswith(("-L0", "-RMR")):
            p(f"- {k} (쌍 {v['paired']}): ΔCEP50 {f3(v['r50'], 1, 1)}{sig(v, 'r50')} %, ΔCEP90 {f3(v['r90'], 1, 1)}{sig(v, 'r90')} %, "
              f"Δ배달률 {f3(v['ddl'], 1, 1)}{sig(v, 'ddl')} pp, Δ배달 시간 {f3(v['dt'], 2, 1)}{sig(v, 'dt')} s")
    # ---- hover val
    p("\n## A4. 정지 낙하 판정 문턱, 검증 seed 1000 (200 에피소드), 사전 규칙 적용\n")
    for arm, h in a["hover_val"].items():
        c = h["current"]
        p(f"**{arm}** — 현재(0.8 m, 0.6 m/s): 배달률 {c['dl']:.1f}%, CEP50 {c['cep50']:.3f}, 낙하 속도 {c['v_med']:.2f}, 시간 {c['t']:.2f} s, 시간 초과 {c['timeout']}\n")
        p("| 설정 | 배달률 % | 하락 pp | CEP50 | CEP90 | 낙하 속도 중앙값 | 배달 시간 평균 s | 시간 초과 | 자세 종료 |\n|---|---|---|---|---|---|---|---|---|")
        for k, x in h["grid"].items():
            p(f"| {k} | {x['dl']:.1f} | {c['dl'] - x['dl']:.1f} | {x['cep50']:.3f} | {x['cep90']:.3f} | {x['v_med']:.2f} | {x['t']:.2f} | {x['timeout']} | {x['bad_attitude']} |")
        for k, v in h["selection"].items():
            p(f"- 규칙 {k}: 통과 {v['passing']} → 선택 **{v['chosen']}**, 이름 {v['name']}")
        p("")
    # ---- B
    b = res["B"]
    c_ = lambda dd, m, q=1: (f3(dd[m], q, 1) + sig(dd, m)) if dd else "—"
    SEEDS = {"old": "구 seed {3000, 4000, 5000}", "new": "새 seed {6000, 7000, 8000}"}
    for tag, r in b["learned"].items():
        p(f"## B1-{tag}. M1 쌍 묶음: 기반 정책 위의 추정 바람·참 바람 보정, {SEEDS[tag]}, 로컬, 1800 에피소드\n")
        if "arm" not in r:
            p(f"{r['note']}. 정책별 이득 파일 부족: {r['sel_missing']}\n"); continue
        p(f"정책별 이득 행(`*_sel`, 검증 seed 1000에서 고른 {SEL})에 빠진 파일: {r['sel_missing']}\n")
        p("| 팔 | 배달률 % | 배달 시간 s | CEP50 m | CEP90 m | ≤0.5 m % | 낙하 속도 중앙값 | ΔCEP50 % 대 L0 | ΔCEP90 % 대 L0 | ΔCEP50 % 대 RMR | ΔCEP50 m 대 RMR |")
        p("|---|---|---|---|---|---|---|---|---|---|---|")
        for k, x in r["arm"].items():
            dl, dr = r["diff"].get(f"{k}-L0"), r["diff"].get(f"{k}-RMR")
            p(f"| `{k}` | {x['dl'][0]:.1f} | {x['t'][0]:.2f} | {f3(x['cep50'])} | {f3(x['cep90'])} | {x['s05'][0]:.1f} | {x['v_med']:.2f} | "
              f"{c_(dl, 'r50')} | {c_(dl, 'r90')} | {c_(dr, 'r50')} | {c_(dr, 'd50', 3)} |")
        for w, v in r["M1_verdict"].items():
            p(f"\n**M1 판정 (11번 6.3, RMR − {w}, 쌍 {v['paired']}, 사전 규칙의 정책별 이득 {'예' if v['rule_conform'] else '아니오(공통 이득)'})**: "
              f"ΔCEP50 {f3(v['r50'], 1, 1)} %, {f3(v['d50'], 3, 1)} m → **({v['verdict']})**. 2단계 {f3(v['two_level'], 1, 1)} %. "
              "정책 seed별: " + "; ".join(f"{l} {f3(x[0], 1, 1)} ({x[1]})" for l, x in v["per_l0"].items()))
        p("")
        for k, d in r["diff"].items():
            if not k.endswith(("-L0", "-RMR")) and not k.startswith("RMR-L0"):
                p(f"- {k}: ΔCEP50 {f3(d['r50'], 1, 1)}{sig(d, 'r50')} %, ΔCEP90 {f3(d['r90'], 1, 1)}{sig(d, 'r90')} %")
        p("\n정책 seed별 CEP50 / ΔCEP50 % 대 RMR:\n")
        p("| 팔 | seed 1 | seed 2 | seed 4 |\n|---|---|---|---|")
        for k in r["arm"]:
            p(f"| `{k}` | " + " | ".join(f"{r['per_l0'][l][k]['cep50'][0]:.3f}" + (
                f" / {f3(r['per_l0'][l][k + '-RMR']['r50'], 1, 1)}{sig(r['per_l0'][l][k + '-RMR'], 'r50')}" if f"{k}-RMR" in r["per_l0"][l] else "")
                for l in L0S) + " |")
        p("")
    so = b["server_old"]
    p(f"서버 구 seed(논문 원자료): L0 {f3(so['arm']['L0']['cep50'])}, RMR {f3(so['arm']['RMR']['cep50'])}; 로컬과 공유 시나리오 {so['shared_with_local']} / 600\n")
    for tag, r in b["e2e"].items():
        p(f"## B2-{tag}. end-to-end 정책, $s=1$, {SEEDS[tag]}\n")
        p("| 팔 | 배달률 % | 배달 시간 s | CEP50 m | CEP90 m | ≤0.5 m % | 낙하 속도 중앙값 | 낙하 고도 중앙값 | 미배달 사유 | 학습 팔과 공유 시나리오 |\n|---|---|---|---|---|---|---|---|---|---|")
        for e, x in r["arm"].items():
            cs = {k: v for k, v in x["causes"].items() if k not in ("success", "delivered_miss/other")}
            p(f"| `{e}` | {x['dl'][0]:.1f} | {x['t'][0]:.2f} | {f3(x['cep50'])} | {f3(x['cep90'])} | {x['s05'][0]:.1f} | {x['v_med']:.2f} | {x['alt_med']:.2f} | {cs} | {r['shared_with_learned'][e]} |")
        for k, d in r["diff"].items():
            p(f"- {k} (쌍 {d['paired']}): ΔCEP50 {f3(d['r50'], 1, 1)}{sig(d, 'r50')} %, Δ배달률 {f3(d['ddl'], 1, 1)}{sig(d, 'ddl')} pp, Δ배달 시간 {f3(d['dt'], 2, 1)}{sig(d, 'dt')} s")
        p("")
    for tag, r in b["rule"].items():
        p(f"## B3-{tag}. 규칙 팔(바람 추정 포함)·NMPC, $s=1$, {SEEDS[tag]} (규칙 팔끼리 쌍)\n")
        p(f"규칙 팔끼리 시나리오 목록 일치: {r['aligned']}\n\n학습 팔(로컬 L0)과 공유 시나리오: {r['shared_with_learned']}\n")
        p("| 팔 | 배달률 % | 배달 시간 s | CEP50 m | CEP90 m | ≤0.5 m % | 낙하 속도 중앙값 | 낙하 고도 중앙값 | 시간 초과 | ΔCEP50 % 대 RMR 로컬 (비쌍) | 대 RMR 서버 (비쌍) |")
        p("|---|---|---|---|---|---|---|---|---|---|---|")
        for k, x in r["arm"].items():
            d1, d2 = r["diff"][f"{k}-RMR_local"], r["diff"].get(f"{k}-RMR_server")
            p(f"| `{k}` | {x['dl'][0]:.1f} | {x['t'][0]:.2f} | {f3(x['cep50'])} | {f3(x['cep90'])} | {x['s05'][0]:.1f} | {x['v_med']:.2f} | {x['alt_med']:.2f} | "
              f"{x['causes'].get('timeout', 0)} | {c_(d1, 'r50')} | {c_(d2, 'r50')} |")
        p("")
        for k, d in r["diff"].items():
            if "RMR" not in k and "L0" not in k:
                p(f"- {k} (쌍 {d['paired']}): ΔCEP50 {f3(d['r50'], 1, 1)}{sig(d, 'r50')} %, ΔCEP90 {f3(d['r90'], 1, 1)}{sig(d, 'r90')} %, Δ배달 시간 {f3(d['dt'], 2, 1)}{sig(d, 'dt')} s")
        if r["wind_estimate"]:
            p("\n온보드 바람 추정 오차(낙하 순간, seed 합산, m/s): " + "; ".join(
                f"{k} n={w['n']} RMSE {w['rmse']:.3f}, 중앙값 {w['p50']:.3f}, 90 백분위 {w['p90']:.3f}, 평균풍 대비 RMSE {w['rmse_vs_mean']:.3f}"
                for k, w in r["wind_estimate"].items()))
        p("")
    r = b["sweep"]
    p("## B4. 조건 스윕, CEP50 m (구 seed; 규칙 팔 final/ 로컬 또는 base9 서버(규칙 팔은 기계 간 사실상 동일), 학습 팔은 서버 stat10)\n")
    allc = sorted({k for c in r["cond"].values() for k in c}, key=lambda k: (k.endswith("_server"), k))
    p("| 조건 | " + " | ".join(allc) + " |\n|---|" + "---|" * len(allc))
    for c, row in r["cond"].items():
        cells = []
        for k in allc:
            if k in row:
                x = row[k]; n = len(x.get("seeds", OLD))
                cells.append(f"{x['cep50'][0]:.3f}" + (f" ({n} seed)" if n < 3 else ""))
            else:
                cells.append("—")
        p(f"| {c} | " + " | ".join(cells) + " |")
    p(f"\nseed가 3개 미만인 칸: {r['partial_seed_cells']}\n\n빈 칸(팔, 조건): {r['empty_cells']}\n")
    b_inv = b["inventory"]
    p("### 사본 파일 목록(final/, e2e/eval/) — 팔별 조건과 seed\n")
    for k, d in b_inv["pol"].items():
        p(f"- `{k}`: " + "; ".join(f"{l} {c}{s}" for l, v in d.items() for c, s in v.items()))
    for k, d in b_inv["rule"].items():
        p(f"- `{k}`: " + "; ".join(f"{c} {s}" for c, s in d.items()))
    for k, d in b_inv["e2e"].items():
        p(f"- `{k}`: " + "; ".join(f"{c} {s}" for c, s in d.items()))
    p("")
    # C
    c = res["C"]
    p("## C. 점검\n")
    for k, v in c["regression"].items():
        p(f"- 회귀 {k}: {v}")
    for k, v in c["shared"].items():
        p(f"- 공유 시나리오 {k}: {v}")
    p(f"- 다른 세션 체인(final/)의 seed가 3개 미만인 조건: {c['rule_chain_incomplete_conditions']}")


def main():
    A, A1, BB = part_a()
    Bres, AO, R = part_b(A1)
    C = part_c(A1, BB, AO, R)
    res = {"meta": dict(B=B, rng=RNG, new=NEW, old=OLD, doc=__doc__.strip().splitlines()[0]), "A": A, "B": Bres, "C": C}
    json.dump(res, open(f"{HERE}/r1_ext_stats.json", "w"), indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
    md(res)


if __name__ == "__main__":
    main()
