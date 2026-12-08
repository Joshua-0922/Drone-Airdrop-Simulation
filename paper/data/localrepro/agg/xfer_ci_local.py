"""[exp_075 사본] paper/data/xfer/xfer_ci.py 그대로이고, 입력 eval 폴더(XFER_EVAL)와 출력(XFER_OUT)만 환경변수로 바꿨다.
사용: PAPER_DATA=<sel 폴더> XFER_EVAL=<sel>/xfer/eval XFER_OUT=<json> python xfer_ci_local.py

교차 주입 전체 표(표 VII)의 아래 묶음: 세 정책 기록 공용 / 대상 정책 기록 제외 / 대상 정책 비행 100회 미세조정.
r2 1부(2026-12-07, CPU). 13번 3.4절 C5: 미세조정 행에 구간이 없어서 쌍 부트스트랩을 더한다.

  PAPER_DATA=paper/data ~/yoonho_ws/env_isaaclab/bin/python paper/data/xfer/xfer_ci.py

입력(평가 seed 3000-5000, 서버, s = 1, 정책 seed마다 600 시나리오):
  - 기반 정책: paper/data/grus8/pool/L0_s{1,2,4}_dr1.0_s*.json
  - 자기 잔차: paper/data/hand9/eval/HAND_s*_dr1.0_s*.json
  - 공용(POOL), 제외(LOO), 미세조정(CAL_P*_R*_ft100): paper/data/xfer/eval/ (서버 /tmp/gru10/eval 에서 복사; exp_059)
방법: isaac_lab/_stat10_boot.py 의 stats/diff 를 그대로 쓴다(백분위 95%, B = 5000, 시나리오 군집, 쌍).
      정책 seed 셋을 합친 행은 600 시나리오를 재표집하고 세 정책을 함께 둔다(_stat10_boot와 같은 방식).
출력: xfer_ci.json
"""
import json, os, sys
import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
os.environ.setdefault("PAPER_DATA", os.path.join(REPO, "paper", "data"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stat10_boot_local as SB  # noqa: E402  (exp_075: EVAL_SEEDS 환경변수를 받는 사본)

PD = os.environ["PAPER_DATA"]
HERE = os.path.dirname(os.environ["XFER_EVAL"])  # .../xfer (eval/ 아래 POOL, LOO, CAL)
L0S = ("s1", "s2", "s4")
PAT = {"L0": f"{PD}/grus8/pool/L0_%s_dr1.0_s%%d.json", "OWN": f"{PD}/hand9/eval/HAND_%s_dr1.0_s%%d.json",
       "POOL": f"{HERE}/eval/POOL_%s_s%%d.json", "LOO": f"{HERE}/eval/LOO_%s_s%%d.json"}
FT = {("s1", "s2"), ("s1", "s4"), ("s2", "s1"), ("s4", "s1")}   # (비행 정책, 잔차를 학습한 정책)


def cell(pat):
    d, ids = SB.load(pat)
    return {k: v[None] for k, v in d.items()}, ids


def main():
    rng = np.random.default_rng(SB.RNG_SEED)
    IDX = rng.integers(0, 600, (SB.B, 600))
    res = {"meta": {"B": SB.B, "rng_seed": SB.RNG_SEED, "method": "_stat10_boot stats/diff, paired, scenario cluster",
                    "eval": os.environ.get("XFER_SEEDS_NOTE", "seeds 3000-5000, local rerun (exp_075), s=1")}, "per_policy": {}, "pooled_over_policies": {}}
    cells = {}
    for p in L0S:
        for arm in ("L0", "OWN", "POOL", "LOO"):
            cells[(arm, p)] = cell(PAT[arm] % p)
        for (pp, r) in FT:
            if pp == p:
                cells[(f"FT_{r}", p)] = cell(f"{HERE}/eval/CAL_P{p}_R{r}_ft100_s%d.json")
        ref = cells[("L0", p)][1]
        out = {}
        pt0, bs0 = SB.stats(cells[("L0", p)][0]), SB.stats(cells[("L0", p)][0], IDX)
        ptO, bsO = SB.stats(cells[("OWN", p)][0]), SB.stats(cells[("OWN", p)][0], IDX)
        for arm in [a for (a, q) in cells if q == p]:
            d, ids = cells[(arm, p)]
            assert ids == ref, f"scenario ids differ: {arm} {p}"
            pt, bs = SB.stats(d), SB.stats(d, IDX)
            out[arm] = {"arm": SB.summarise(pt, bs), "vsL0": SB.diff(pt, bs, pt0, bs0), "vsOwn": SB.diff(pt, bs, ptO, bsO)}
        res["per_policy"][p] = out
    # 세 정책 합산(L0, OWN, POOL, LOO)
    for arm in ("L0", "OWN", "POOL", "LOO"):
        assert all(cells[(arm, p)][1] == cells[("L0", "s1")][1] for p in L0S)
    stack = lambda arm: {k: np.concatenate([cells[(arm, p)][0][k] for p in L0S]) for k in SB.FIELDS}
    P = {a: (SB.stats(stack(a)), SB.stats(stack(a), IDX)) for a in ("L0", "OWN", "POOL", "LOO")}
    for a in ("OWN", "POOL", "LOO"):
        res["pooled_over_policies"][a] = {"arm": SB.summarise(*P[a]), "vsL0": SB.diff(*P[a], *P["L0"]),
                                          "vsOwn": SB.diff(*P[a], *P["OWN"])}
    res["pooled_over_policies"]["L0"] = {"arm": SB.summarise(*P["L0"])}
    json.dump(res, open(os.environ["XFER_OUT"], "w"), indent=1)
    f = lambda v: f"{v[0]:+.1f} [{v[1]:+.1f}, {v[2]:+.1f}]"
    for p, o in res["per_policy"].items():
        for a, v in o.items():
            print(p, a, round(v["arm"]["cep50"][0], 3), "vsL0", f(v["vsL0"]["r50"]), "vsOwn", f(v["vsOwn"]["r50"]),
                  "dl", round(v["arm"]["dl"][0], 1))
    for a, v in res["pooled_over_policies"].items():
        print("ALL", a, round(v["arm"]["cep50"][0], 3), "" if a == "L0" else ("vsL0 " + f(v["vsL0"]["r50"]) + " vsOwn " + f(v["vsOwn"]["r50"])))


if __name__ == "__main__":
    main()
