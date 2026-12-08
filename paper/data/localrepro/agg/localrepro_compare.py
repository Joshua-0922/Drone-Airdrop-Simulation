"""exp_075: 원고의 \\Esel 인용 수치를 서버(NVIDIA L4) 값과 로컬(RTX 5070 Ti) 재실행 값으로 나란히 놓고,
34번 노트 4절의 선택 재확인 판정(S1-S4)과 3절 "수치가 바뀔 때의 사전 규칙"을 그대로 적용한다(CPU).

입력(모두 같은 폴더 구조):
  SRV  = paper/data                     서버 평가 JSON과 집계(stat10/stats.json, abl_ci/ablation_ci.json, xfer/xfer_ci.json,
                                         train_curves/val, grus8/pool)
  LOC  = <out>/sel                      로컬 재실행 평가 JSON
  AGG  = <out>/agg                      로컬 집계(stat10/stats.json, abl_ci/ablation_ci.json, xfer_ci.json,
                                         conf_cross_var.json, conf_xfer_ci.json, b1_heldout_r2.json)
  python localrepro_compare.py <SRV> <LOC> <AGG>   -> AGG/compare.md, AGG/compare.json
"""
import glob, json, os, re, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("EVAL_SEEDS", "3000,4000,5000")
import stat10_boot_local as SB  # noqa: E402

SRV, LOC, AGG = sys.argv[1:4]
J = lambda p: json.load(open(p))  # noqa: E731
S_ST, L_ST = J(f"{SRV}/stat10/stats.json"), J(f"{AGG}/stat10/stats.json")
S_AB, L_AB = J(f"{SRV}/abl_ci/ablation_ci.json"), J(f"{AGG}/abl_ci/ablation_ci.json")
S_XF, L_XF = J(f"{SRV}/xfer/xfer_ci.json"), J(f"{AGG}/xfer_ci.json")
OUT = {"rows": [], "judge": {}}
md = []


def p(v, d=1, sign=True):
    f = f"{{:{'+' if sign else ''}.{d}f}}"
    return f"{f.format(v[0])} [{f.format(v[1])}, {f.format(v[2])}]"


def sig(v): return bool(v[1] > 0 or v[2] < 0)


def row(item, what, s, l, note=""):
    OUT["rows"].append(dict(item=item, what=what, server=s, local=l, note=note))
    md.append(f"| {item} | {what} | {s} | {l} | {note} |")


md += ["# exp_075 서버(L4) 대 로컬(RTX 5070 Ti) — 원고의 \\Esel 인용 수치", "",
       "같은 체크포인트·가중치·인자·평가 seed. 구간 = 95% 백분위 부트스트랩(원 집계 스크립트와 같은 B·난수 seed).", "",
       "| 항목 | 수치 | 서버 | 로컬 | 비고 |", "|---|---|---|---|---|"]

# ---------------- A1: release vz (seed 3000-5000, s=1, L0 alone)
for l0 in SB.L0S:
    out = []
    for root in (SRV, LOC):
        vz = []
        for s in SB.EVAL:
            e = J(f"{root}/grus8/pool/L0_{l0}_dr1.0_s{s}.json")["episodes"]
            rel = np.asarray(e["released"], bool)
            vz.append(np.asarray(e["release_vz"], float)[rel])
        vz = np.concatenate(vz)
        out.append(f"{vz.mean():+.2f} m/s, |v_z|>0.45: {100 * (np.abs(vz) > 0.45).mean():.0f}%")
    row("A1", f"정책 {l0} 낙하 수직 속도 평균, 한계 근처 비율", *out)

# ---------------- A2 / S1: model-selection curve (seed 1000)
def val(root):
    o = {}
    for f in sorted(glob.glob(f"{root}/train_curves/val/L0_s*_i*_dr1.0_s1000.json")):
        m = re.search(r"L0_(s\d)_i(\d+)_", os.path.basename(f))
        e = J(f)["episodes"]
        land = np.asarray(e["landed"], bool)
        o.setdefault(m.group(1), {})[int(m.group(2))] = float(np.median(np.asarray(e["release_impact_err"], float)[land]))
    return o


VS, VL = val(SRV), val(LOC)
s1ok = {}
for l0 in ("s1", "s2", "s3", "s4"):
    fs = lambda v: " ".join(f"{i}:{v[l0][i]:.3f}" for i in sorted(v[l0]))  # noqa: E731
    am = lambda v: min(v[l0], key=v[l0].get)  # noqa: E731
    row("A2", f"seed 1000 검증 중앙값 {l0} (반복:m)", fs(VS), fs(VL), f"최소 {am(VS)} → {am(VL)}")
    if l0 in ("s1", "s2"):
        s1ok[l0] = am(VL) in (750, 1000)
OUT["judge"]["S1_checkpoint_1000"] = dict(rule="seed 1·2 모두 8점 최소가 750 또는 1000회", local_argmin={k: min(VL[k], key=VL[k].get) for k in ("s1", "s2")},
                                          server_argmin={k: min(VS[k], key=VS[k].get) for k in ("s1", "s2")}, holds=all(s1ok.values()))

# ---------------- stat10 (A3, A4, A5, A8, A9, A10, A11)
R = lambda st, c: st["diff"][c]["RMR-L0"]["r50"]  # noqa: E731
row("A3", "s=1 잔차 감소 % (세 정책, 쌍)", p(R(S_ST, "dr1.0")), p(R(L_ST, "dr1.0")), "표 cross 대각선 합산")
row("A4", "26–30 m 감소 %", p(R(S_ST, "R26-30_dr1.0")), p(R(L_ST, "R26-30_dr1.0")))
row("A5", "s=0 감소 % (비쌍)", p(R(S_ST, "dr0")), p(R(L_ST, "dr0")))
for b in ("<2", "2-4", ">=4"):
    row("A8", f"평균풍 {b} m/s 감소 %", p(S_ST["bins"]["dr1.0"][b]["RMR-L0"]["r50"]), p(L_ST["bins"]["dr1.0"][b]["RMR-L0"]["r50"]),
        f"시나리오 {S_ST['bins']['dr1.0'][b]['scenarios']} / {L_ST['bins']['dr1.0'][b]['scenarios']}")
for c in ("tau1", "tau0.3"):
    row("A9", f"돌풍만 {c} 변화 %", p(R(S_ST, c)), p(R(L_ST, c)), f"0과 구별: {sig(R(S_ST, c))} → {sig(R(L_ST, c))}")
for c in ("dr1.5", "dr2.5"):
    row("A10", f"{c} 감소 %", p(R(S_ST, c)), p(R(L_ST, c)))
DRS = ["dr0", "dr0.5", "dr1.0", "dr1.5", "dr2.0", "dr2.5"]
ECONF_RULE = {"T0": [0.442, 0.419, 0.495, 0.623, 0.728, 0.908], "T2v1.0": [0.210, 0.241, 0.391, 0.591, 0.901, 1.036]}  # 05절 주석, agg_r2.md A3
for a in ("T0", "T2v1.0"):
    g = lambda st: " / ".join(f"{st['arm'][c][a]['cep50'][0]:.3f}" for c in DRS)  # noqa: E731
    row("A11", f"규칙 {a} 중앙값 s=0…2.5 (\\Econf: {' / '.join(f'{x:.3f}' for x in ECONF_RULE[a])})", g(S_ST), g(L_ST),
        "최대 |로컬−서버| " + f"{max(abs(L_ST['arm'][c][a]['cep50'][0] - S_ST['arm'][c][a]['cep50'][0]) for c in DRS):.4f} m")
row("—", "stat10 대조값 dr1.0 CEP50 (L0/GRU/RMR/T0/T2v1.0)", " / ".join(f"{v:.3f}" for v in S_ST["crosscheck_dr1.0_cep50"].values()),
    " / ".join(f"{v:.3f}" for v in L_ST["crosscheck_dr1.0_cep50"].values()))

# ---------------- A6 / S2 / S3 (ablation_ci)
row("A6", "학습 에피소드 100개 대 L0 %", p(S_AB["vsL0"]["N100"]["r50"]), p(L_AB["vsL0"]["N100"]["r50"]), f"0과 구별: {sig(S_AB['vsL0']['N100']['r50'])} → {sig(L_AB['vsL0']['N100']['r50'])}")
row("A6", "관측 경로만 대 제안 방법 %", p(S_AB["vsRMR"]["OBSPATH"]["r50"]), p(L_AB["vsRMR"]["OBSPATH"]["r50"]), f"유의: {sig(S_AB['vsRMR']['OBSPATH']['r50'])} → {sig(L_AB['vsRMR']['OBSPATH']['r50'])}")
row("A6", "바람 표류 전량 P90 대 L0 %", p(S_AB["vsL0"]["DRIFT_g1"]["r90"]), p(L_AB["vsL0"]["DRIFT_g1"]["r90"]), f"유의: {sig(S_AB['vsL0']['DRIFT_g1']['r90'])} → {sig(L_AB['vsL0']['DRIFT_g1']['r90'])}")
GROUPS = {"학습 목표": ("RMR", "DRIFT_g0.5", "DRIFT_g1"), "주입 경로": ("RMR", "OBSPATH", "GATE"),
          "추정기": ("RMR", "GRU", "OBS"), "학습 기록 수": ("RMR", "N1000", "N300")}
order = {}
for gname, arms in GROUPS.items():
    o = lambda ab: " < ".join(sorted(arms, key=lambda k: ab["arm"][k]["cep50"][0]))  # noqa: E731
    c = lambda ab: " / ".join(f"{ab['arm'][k]['cep50'][0]:.3f}" for k in arms)  # noqa: E731
    order[gname] = dict(server=o(S_AB), local=o(L_AB), same=o(S_AB) == o(L_AB))
    row("A6", f"묶음 순서 {gname} ({'/'.join(arms)} 중앙값)", f"{o(S_AB)} ({c(S_AB)})", f"{o(L_AB)} ({c(L_AB)})")
OUT["judge"]["four_group_order"] = order
rk = lambda ab, k: ab["arm"][k]["cep50"][0]  # noqa: E731
for tag, ab in (("server", S_AB), ("local", L_AB)):
    OUT["judge"].setdefault("S2_label_miss", {})[tag] = dict(
        order=rk(ab, "RMR") < rk(ab, "DRIFT_g0.5") < rk(ab, "DRIFT_g1"),
        rmr_minus_drift05=ab["vsRMR"]["DRIFT_g0.5"]["r50"], ci_excl0=sig(ab["vsRMR"]["DRIFT_g0.5"]["r50"]))
    OUT["judge"].setdefault("S3_running_mean_mlp", {})[tag] = dict(
        order=rk(ab, "RMR") < rk(ab, "GRU") < rk(ab, "OBS"), gru_vs_rmr=ab["vsRMR"]["GRU"]["r50"], ci_excl0=sig(ab["vsRMR"]["GRU"]["r50"]))
for k in ("S2_label_miss", "S3_running_mean_mlp"):
    OUT["judge"][k]["holds"] = all(OUT["judge"][k]["local"][x] for x in ("order", "ci_excl0"))
row("S2", "잔차 − 표류×0.5 (vsRMR 부호 반대) %", p(S_AB["vsRMR"]["DRIFT_g0.5"]["r50"]), p(L_AB["vsRMR"]["DRIFT_g0.5"]["r50"]), "표류×0.5가 제안 방법보다 큰 %")
row("S3", "GRU 대 제안 방법 %", p(S_AB["vsRMR"]["GRU"]["r50"]), p(L_AB["vsRMR"]["GRU"]["r50"]))

# ---------------- S4: output smoothing (EMA alpha vs alpha = 1.0 = GRU)
rng = np.random.default_rng(SB.RNG_SEED)
IDX = rng.integers(0, 600, (SB.B, 600))
cell = lambda pat: SB.stack([SB.load(pat % l0 if "%s" in pat else pat) for l0 in SB.L0S])  # noqa: E731
gru = SB.stack([SB.load(f"{LOC}/gru10/eval/GRU_{l0}_dr1.0_s%d.json") for l0 in SB.L0S])
pg, bg = SB.stats(gru), SB.stats(gru, IDX)
s4 = {"alpha1.0_cep50": SB.ci(pg["cep50"][0], bg["cep50"])}
ok = True
for a in ("0.1", "0.2", "0.3"):
    d = SB.stack([SB.load(f"{LOC}/abl9/pool/EMA{a}_{l0}_dr1.0_s%d.json") for l0 in SB.L0S])
    pe, be = SB.stats(d), SB.stats(d, IDX)
    df = SB.diff(pe, be, pg, bg)["r50"]
    s4[f"alpha{a}"] = dict(cep50=SB.ci(pe["cep50"][0], be["cep50"]), vs_alpha1=df, smaller_sig=bool(df[2] < 0))
    ok &= not (df[2] < 0)
    row("S4", f"GRU 출력 평활 α={a} 대 α=1.0 %", "— (exp_053: α 0.1–1.0 → 0.243–0.253 m)", f"{pe['cep50'][0]:.3f} m, {p(df)}")
s4["holds"] = ok
OUT["judge"]["S4_no_smoothing"] = s4

# ---------------- A12: cross 3x3 + xfer rows (Esel)
def cross_rows(st, xf):
    o = {}
    for P in SB.L0S:
        for Rr in SB.L0S:
            c = st["cross"][P][Rr]
            o[(P, Rr)] = (c["cep50"][0], c["vsL0"]["r50"], c["vsOwn"]["r50"])
    return o


CS, CL = cross_rows(S_ST, S_XF), cross_rows(L_ST, L_XF)
cap_off = []
for (P, Rr), v in CS.items():
    w = CL[(P, Rr)]
    off = P != Rr
    if off:
        cap_off.append(dict(cell=f"P{P} R{Rr}", server_worse_sig=bool(v[2][1] > 0), local_worse_sig=bool(w[2][1] > 0)))
    row("A12", f"교차 P{P}·R{Rr} 중앙값, 대 L0 %", f"{v[0]:.3f} ({p(v[1])})", f"{w[0]:.3f} ({p(w[1])})",
        (f"대 자신 {p(v[2])} → {p(w[2])}" if off else "대각선"))
for P in SB.L0S:
    row("A12", f"잔차 없음 {P}", f"{S_ST['cross'][P]['L0']['cep50'][0]:.3f}", f"{L_ST['cross'][P]['L0']['cep50'][0]:.3f}")
loo = []
for arm, name in (("OWN", "자신"), ("POOL", "세 정책 공동"), ("LOO", "대상 정책 제외")):
    for P in SB.L0S:
        a, b = S_XF["per_policy"][P][arm], L_XF["per_policy"][P][arm]
        row("A12", f"{name} {P}", f"{a['arm']['cep50'][0]:.3f} ({p(a['vsL0']['r50'])})", f"{b['arm']['cep50'][0]:.3f} ({p(b['vsL0']['r50'])})",
            "" if arm == "OWN" else f"대 자신 {p(a['vsOwn']['r50'])} → {p(b['vsOwn']['r50'])}")
        if arm == "LOO":
            loo.append(dict(policy=P, server_worse_sig=bool(a["vsOwn"]["r50"][1] > 0), local_worse_sig=bool(b["vsOwn"]["r50"][1] > 0)))
    a, b = S_XF["pooled_over_policies"][arm], L_XF["pooled_over_policies"][arm]
    row("A12", f"{name} 세 정책 합산", f"{a['arm']['cep50'][0]:.3f} ({p(a['vsL0']['r50'])})", f"{b['arm']['cep50'][0]:.3f} ({p(b['vsL0']['r50'])})",
        "" if arm == "OWN" else f"대 자신 {p(a['vsOwn']['r50'])} → {p(b['vsOwn']['r50'])}")
ft = lambda xf: [(P, k, xf["per_policy"][P][k]["vsL0"]["r50"][0], xf["per_policy"][P][k]["vsOwn"]["r50"]) for P in SB.L0S for k in xf["per_policy"][P] if k.startswith("FT_")]  # noqa: E731
fs_, fl_ = ft(S_XF), ft(L_XF)
row("A12", "미세조정 100회 대 L0 % (범위)", f"{-max(x[2] for x in fs_):.1f}–{-min(x[2] for x in fs_):.1f}", f"{-max(x[2] for x in fl_):.1f}–{-min(x[2] for x in fl_):.1f}",
    "; ".join(f"P{x[0]}←{x[1][3:]} {x[2]:+.1f}" for x in fl_))
own = lambda xf: [xf["per_policy"][P]["OWN"]["vsL0"]["r50"][0] for P in SB.L0S]  # noqa: E731
row("A12", "자신의 잔차 대 L0 % (범위)", f"{-max(own(S_XF)):.1f}–{-min(own(S_XF)):.1f}", f"{-max(own(L_XF)):.1f}–{-min(own(L_XF)):.1f}")
OUT["judge"]["cross_caption"] = dict(off_diagonal=cap_off, loo=loo,
                                     holds=all(c["local_worse_sig"] for c in cap_off) and all(x["local_worse_sig"] for x in loo if x["policy"] in ("s1", "s2")))

# ---------------- A13: variants (Esel)
rng_ = []
for v, d in S_AB["variants"].items():
    e = L_AB["variants"][v]
    rng_.append(e["RMRv-L0v"]["r50"][0])
    row("A13", f"변형 {v} 기반 / +잔차 [m], 배달률, 변화 %",
        f"{d['L0v']['cep50'][0]:.3f} / {d['RMRv']['cep50'][0]:.3f}, {d['L0v']['dl'][0]:.1f}, {p(d['RMRv-L0v']['r50'])}",
        f"{e['L0v']['cep50'][0]:.3f} / {e['RMRv']['cep50'][0]:.3f}, {e['L0v']['dl'][0]:.1f}, {p(e['RMRv-L0v']['r50'])}")
srng = [d["RMRv-L0v"]["r50"][0] for d in S_AB["variants"].values()]
row("A13", "변형 잔차 이득 범위 %", f"{-max(srng):.1f}–{-min(srng):.1f}", f"{-max(rng_):.1f}–{-min(rng_):.1f}")
row("A13", "최종 설정(참고) seed 1 기반 / +잔차, 배달률", f"{S_AB['variants']['C0']['L0b']['cep50'][0]:.3f} / {S_AB['variants']['C0']['RMRb']['cep50'][0]:.3f}, {S_AB['variants']['C0']['L0b']['dl'][0]:.1f}",
    f"{L_AB['variants']['C0']['L0b']['cep50'][0]:.3f} / {L_AB['variants']['C0']['RMRb']['cep50'][0]:.3f}, {L_AB['variants']['C0']['L0b']['dl'][0]:.1f}")

# ---------------- B1/B2
if os.path.exists(f"{AGG}/b1_heldout_r2.json"):
    b = J(f"{AGG}/b1_heldout_r2.json")
    row("B1", "보류 R² 순간 관측 / + 누적 평균 (s1, s2, s4)", "0.254, 0.357, 0.383 / 0.465, 0.540, 0.585 (서버 적합 로그)",
        ", ".join(f"{b[t]['r2_heldout_obs']:.3f}" for t in SB.L0S) + " / " + ", ".join(f"{b[t]['r2_heldout_obs_plus_running_mean']:.3f}" for t in SB.L0S), "배포 가중치, CPU")
    row("B1", "예측–참 바람 상관 (낙하 시점)", "0.79, 0.84, 0.86 (exp_056)", ", ".join(f"{b[t]['corr_pred_vs_true_wind_release']:.2f}" for t in SB.L0S))
    row("B2", "학습 프레임 / 학습 에피소드 (분할 seed 0)", "97320/1934, 96405/1975, 95208/1963 (서버 적합 로그)",
        ", ".join(f"{b[t]['train_frames']}/{b[t]['train_eps']}" for t in SB.L0S))

# ---------------- conf (optional stage)
if os.path.exists(f"{AGG}/conf_cross_var.json"):
    C = J(f"{AGG}/conf_cross_var.json")
    md += ["", "## 선택 단계 conf: 확인용 seed 6000–8000(로컬)", "", "| 칸 | \\Esel 로컬 | \\Econf 로컬 | 비고 |", "|---|---|---|---|"]
    conf_off = []
    for P in SB.L0S:
        for Rr in SB.L0S:
            a, b = L_ST["cross"][P][Rr], C["cross"][P][Rr]
            note = "대각선" if P == Rr else f"대 자신 {p(b['vsOwn']['r50'])}"
            if P != Rr:
                conf_off.append(dict(cell=f"P{P} R{Rr}", worse_sig=bool(b["vsOwn"]["r50"][1] > 0)))
            md.append(f"| P{P}·R{Rr} | {a['cep50'][0]:.3f} ({p(a['vsL0']['r50'])}) | {b['cep50'][0]:.3f} ({p(b['vsL0']['r50'])}) | {note} |")
        md.append(f"| 잔차 없음 {P} | {L_ST['cross'][P]['L0']['cep50'][0]:.3f} | {C['cross'][P]['L0']['cep50'][0]:.3f} | |")
    OUT["judge"]["conf_cross_off_diagonal_worse_than_own"] = conf_off
    if os.path.exists(f"{AGG}/conf_xfer_ci.json"):
        X = J(f"{AGG}/conf_xfer_ci.json")
        for arm, name in (("OWN", "자신"), ("POOL", "공동"), ("LOO", "제외")):
            for P in SB.L0S:
                a, b = L_XF["per_policy"][P][arm], X["per_policy"][P][arm]
                md.append(f"| {name} {P} | {a['arm']['cep50'][0]:.3f} ({p(a['vsL0']['r50'])}) | {b['arm']['cep50'][0]:.3f} ({p(b['vsL0']['r50'])}) | "
                          + ("" if arm == "OWN" else f"대 자신 {p(b['vsOwn']['r50'])}") + " |")
            a, b = L_XF["pooled_over_policies"][arm], X["pooled_over_policies"][arm]
            md.append(f"| {name} 합산 | {a['arm']['cep50'][0]:.3f} ({p(a['vsL0']['r50'])}) | {b['arm']['cep50'][0]:.3f} ({p(b['vsL0']['r50'])}) | "
                      + ("" if arm == "OWN" else f"대 자신 {p(b['vsOwn']['r50'])}") + " |")
        fc = ft(X)
        md.append(f"| 미세조정 100회 대 L0 (범위) | {-max(x[2] for x in fl_):.1f}–{-min(x[2] for x in fl_):.1f} | {-max(x[2] for x in fc):.1f}–{-min(x[2] for x in fc):.1f} | "
                  + "; ".join(f"P{x[0]}←{x[1][3:]} {x[2]:+.1f}" for x in fc) + " |")
        md.append(f"| 자신 대 L0 (범위) | {-max(own(L_XF)):.1f}–{-min(own(L_XF)):.1f} | {-max(own(X)):.1f}–{-min(own(X)):.1f} | |")
        OUT["judge"]["conf_loo_worse_than_own"] = {P: bool(X["per_policy"][P]["LOO"]["vsOwn"]["r50"][1] > 0) for P in SB.L0S}
        OUT["judge"]["conf_pool_vs_own"] = X["pooled_over_policies"]["POOL"]["vsOwn"]["r50"]
    cr = []
    for v, d in C["variants"].items():
        e = L_AB["variants"][v]
        cr.append(d["RMRv-L0v"]["r50"][0])
        md.append(f"| 변형 {v} | {e['L0v']['cep50'][0]:.3f} / {e['RMRv']['cep50'][0]:.3f}, {e['L0v']['dl'][0]:.1f}, {p(e['RMRv-L0v']['r50'])} | "
                  f"{d['L0v']['cep50'][0]:.3f} / {d['RMRv']['cep50'][0]:.3f}, {d['L0v']['dl'][0]:.1f}, {p(d['RMRv-L0v']['r50'])} | |")
    md.append(f"| 변형 이득 범위 | {-max(rng_):.1f}–{-min(rng_):.1f} | {-max(cr):.1f}–{-min(cr):.1f} | |")

md += ["", "## 판정", "", "```json", json.dumps(OUT["judge"], ensure_ascii=False, indent=1), "```"]
open(f"{AGG}/compare.md", "w").write("\n".join(md) + "\n")
json.dump(OUT, open(f"{AGG}/compare.json", "w"), ensure_ascii=False, indent=1)
print("\n".join(md))
