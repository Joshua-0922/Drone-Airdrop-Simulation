"""exp_081 post-hoc, advisor instruction (49, A3 section, instruction 1(b)) -- added after the results on the advisor's request.
Is the part of the policy-left landing offset that is NOT a constant multiple of the predictable predictor error
predictable from the residual's inputs (history)?  On the exp_079 dumps (collection seeds 1000/2000, policies s1/s2/s4):
  label a      = nominal predicted landing point at release - target (= miss - prederr)
  label a_km   = a + k * m_hat(z), world x/y per component; m_hat = stage-1 OLS of m on 1 + wind(2) + drift(2) at the
                 release frame, k = -beta of stage 2 a ~ 1 + m_hat (a3_kdump.py method, world frame)
Each label is written into a copy of the dump in the landing-frame `miss` slot, then fitted with the unchanged
_fit_sl_residual.py --label miss --gi (same inputs, network, epochs, fit seed 0 and episode split as A0/A1).
Held-out R2 is read from the fit logs; e (A0) and m (A1) rows come from the exp_079 fit logs (same split).
  ~/yoonho_ws/env_isaaclab/bin/python a3_labelr2.py build|fit|report
"""
import json
import os
import re
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, f"{HERE}/../ea")
import ea_check  # noqa: E402

R = os.path.expanduser("~/yoonho_ws/isaac_verify_restore")
DUMP, FIT, OUTD = f"{R}/out/ea/dump", f"{R}/out/ea/fit", f"{R}/out/a3/posthoc_r2"
POL, LAB = ("s1", "s2", "s4"), ("a", "a_km")
PY = os.path.expanduser("~/yoonho_ws/env_isaaclab/bin/python")


def build():
    meta = {}
    for p in POL:
        D = {h: dict(np.load(f"{DUMP}/{p}/v3_s1{h}.npz")) for h in ("a", "b")}
        rows, where = [], []
        for h, d in D.items():
            eps, _ = ea_check.episodes(d)
            att = d["attached"] > 0.5
            for n, s, E in eps:
                r = np.flatnonzero(att[s:E, n])
                rf = s + r[-1]
                rows.append(np.r_[d["miss"][E, n], d["pred_nom_rel"][E - 1, n], d["wind"][rf, n], d["drift"][rf, n]])
                where.append((h, n, E))
        X = np.array(rows, float)
        e, a, Z = X[:, 0:2], X[:, 2:4], X[:, 4:8]
        m = e - a
        Zc = np.c_[np.ones(len(Z)), Z]
        mh = Zc @ np.linalg.lstsq(Zc, m, rcond=None)[0]
        k = np.array([-np.linalg.lstsq(np.c_[np.ones(len(m)), mh[:, c]], a[:, c], rcond=None)[0][1] for c in (0, 1)])
        r2 = 1 - ((m - mh) ** 2).sum(0) / ((m - m.mean(0)) ** 2).sum(0)
        lab = {"a": a, "a_km": a + k * mh}
        meta[p] = dict(n=len(X), k_x=float(k[0]), k_y=float(k[1]), stage1_r2_x=float(r2[0]), stage1_r2_y=float(r2[1]),
                       var_e=float(e.var(0).sum()), var_a=float(a.var(0).sum()), var_m=float(m.var(0).sum()),
                       var_a_km=float(lab["a_km"].var(0).sum()))
        for L in LAB:
            os.makedirs(f"{OUTD}/{L}/{p}", exist_ok=True)
            for h, d in D.items():
                d2 = dict(d)
                d2["miss"] = d["miss"].copy()
                for (hh, n, E), v in zip(where, lab[L]):
                    if hh == h:
                        d2["miss"][E, n] = v
                np.savez(f"{OUTD}/{L}/{p}/v3_s1{h}.npz", **d2)
    json.dump(meta, open(f"{OUTD}/build_meta.json", "w"), indent=1)
    print(json.dumps(meta, indent=1))


def fit():
    code = f"{R}/tmp/rebuild/_fit_sl_residual.py"
    for L in LAB:
        for p in POL:
            log = f"{OUTD}/{L}/{p}/fit.log"
            if os.path.exists(log) and "release frame only" in open(log).read():
                continue
            cmd = ["flock", f"{R}/out/gpu.lock", PY, code, f"{OUTD}/{L}/{p}/v3_s1a.npz", f"{OUTD}/{L}/{p}/v3_s1b.npz",
                   "--label", "miss", "--gi", "--export_arm", "tilt"]
            with open(log, "w") as f:
                subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, check=True, cwd=f"{R}/tmp/rebuild")
            print("fit", L, p)


def parse(log):
    t = open(log).read()
    m = re.search(r"MLP\(obs \+ tilt \+ gi accum\)[^\n]*?\s(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)\n", t)
    c = re.search(r"constant \(bias only\)\s+([-\d.]+)", t)
    rel = re.search(r"release frame only \((\d+) eps\), MLP\(obs \+ tilt \+ gi accum\): R2 = ([-\d.]+)\s+RMSE = ([-\d.]+)", t)
    rms = re.search(r"test \|.*?\| RMS = ([-\d.]+)", t)
    return dict(r2=float(m.group(1)), r2_x=float(m.group(2)), r2_y=float(m.group(3)), rmse=float(m.group(4)),
                r2_const=float(c.group(1)), rel_n=int(rel.group(1)), rel_r2=float(rel.group(2)),
                rel_rmse=float(rel.group(3)), label_rms=float(rms.group(1)))


def report():
    meta = json.load(open(f"{OUTD}/build_meta.json"))
    out = {"meta": meta, "r2": {}}
    for p in POL:
        out["r2"][p] = {"e (A0)": parse(f"{FIT}/{p}/A0.log"), "m (A1)": parse(f"{FIT}/{p}/A1.log"),
                        "a": parse(f"{OUTD}/a/{p}/fit.log"), "a + k m_hat(z)": parse(f"{OUTD}/a_km/{p}/fit.log")}
    json.dump(out, open(f"{HERE}/posthoc_label_r2.json", "w"), indent=1)
    L = ["# exp_081 사후 분석 (지도교수 지시로 사후 추가, 49번 A3 절 지시 1(b)) — 정답별 보류 결정계수", "",
         "exp_079 덤프(수집 seed 1000/2000), 같은 입력(관측 26 + 누적 평균 12)·망·학습 설정·에피소드 분할(적합 seed 0).",
         "보류 $R^2$ = 보류 에피소드 전체 프레임, 낙하 프레임 = 보류 에피소드의 낙하 순간 프레임만. 구간 없음(단일 분할).", "",
         "| 정책 | 정답 | 보류 $R^2$ | $R^2_x$ | $R^2_y$ | 낙하 프레임 $R^2$ | 정답 RMS (m) |", "|---|---|---|---|---|---|---|"]
    for p in POL:
        for k, v in out["r2"][p].items():
            L.append(f"| {p} | {k} | {v['r2']:.3f} | {v['r2_x']:.3f} | {v['r2_y']:.3f} | {v['rel_r2']:.3f} | {v['label_rms']:.3f} |")
    L += ["", "| 정책 | 에피소드 | $k_x$ | $k_y$ | 1단계 $R^2_x$ | 1단계 $R^2_y$ | Var(e) | Var(a) | Var(m) | Var(a + k m̂) |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for p in POL:
        v = meta[p]
        L.append(f"| {p} | {v['n']} | {v['k_x']:.3f} | {v['k_y']:.3f} | {v['stage1_r2_x']:.3f} | {v['stage1_r2_y']:.3f} | "
                 f"{v['var_e']:.4f} | {v['var_a']:.4f} | {v['var_m']:.4f} | {v['var_a_km']:.4f} |")
    open(f"{HERE}/posthoc_label_r2.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    {"build": build, "fit": fit, "report": report}[sys.argv[1]]()
