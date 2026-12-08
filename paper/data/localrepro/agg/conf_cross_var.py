"""exp_075 선택 단계 conf: 교차 주입 3x3과 학습 환경 변형 8개를 확인용 평가 seed 6000-8000에서 집계(CPU).

계산은 기존 스크립트의 해당 블록과 같다.
  - 교차 주입: stat10_boot_local.py(= isaac_lab/_stat10_boot.py)의 cross 블록. B = 5000, rng 20261128, 시나리오 600 군집, 쌍.
    대각선과 "잔차 없음" 열 = paper/data/m4_fresh/eval 의 HAND_s*/L0_s*_dr1.0_s{6000,7000,8000}(exp_065, 같은 컴퓨터).
  - 변형: ablation_ci_local.py(= paper/data/abl_ci/ablation_ci.py)의 variants 블록. B = 10000, rng 20261207.
    기준 행 L0b/RMRb = 같은 m4_fresh JSON의 정책 seed 1(C05는 seed 2).
  공동·제외·미세조정 행은 xfer_ci_local.py를 EVAL_SEEDS=6000,7000,8000로 돌린다(이 스크립트 밖).

  EVAL_SEEDS=6000,7000,8000 python conf_cross_var.py <conf 결과 폴더> <m4_fresh/eval> <out json>
"""
import json, os, sys
import numpy as np

os.environ.setdefault("EVAL_SEEDS", "6000,7000,8000")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stat10_boot_local as SB  # noqa: E402
import ablation_ci_local as AC  # noqa: E402

CONF, M4, OUT = sys.argv[1:4]
EVAL = SB.EVAL
AC.EVAL = EVAL
L0S = SB.L0S
VARIANTS = AC.VARIANTS


def main():
    res = {"meta": {"eval_seeds": list(EVAL), "cross": "stat10 cross block, B=5000, rng 20261128",
                    "variants": "ablation_ci variants block, B=10000, rng 20261207"}, "cross": {}, "variants": {}}
    rng = np.random.default_rng(SB.RNG_SEED)
    IDX = {k: rng.integers(0, 600, (SB.B, 600)) for k in ("learned", "base") + SB.LEARNED + SB.BASE + ("T2v2.5",)}
    L0 = {P: SB.load(f"{M4}/L0_{P}_dr1.0_s%d.json") for P in L0S}
    OWN = {P: SB.load(f"{M4}/HAND_{P}_dr1.0_s%d.json") for P in L0S}
    ref_ids = L0["s1"][1]
    assert all(L0[P][1] == ref_ids and OWN[P][1] == ref_ids for P in L0S), "m4_fresh cells not aligned"
    one = lambda c: {f: v[None] for f, v in c[0].items()}  # noqa: E731
    for P in L0S:
        l0, own = one(L0[P]), one(OWN[P])
        pl, bl = SB.stats(l0), SB.stats(l0, IDX["learned"])
        po, bo = SB.stats(own), SB.stats(own, IDX["learned"])
        res["cross"][P] = {"L0": SB.summarise(pl, bl)}
        for R in L0S:
            if R == P:
                c = own
            else:
                c, ids = SB.load(f"{CONF}/a9x/eval/RMR_P{P}_R{R}_s%d.json")
                assert ids == ref_ids, f"cross cell P{P} R{R} not aligned"
                c = {f: v[None] for f, v in c.items()}
            pc, bc = SB.stats(c), SB.stats(c, IDX["learned"])
            res["cross"][P][R] = SB.summarise(pc, bc) | {"vsL0": SB.diff(pc, bc, pl, bl), "vsOwn": SB.diff(pc, bc, po, bo)}

    rng = np.random.default_rng(AC.RNG_SEED)
    IDXA = rng.integers(0, 600, (AC.B, 600))
    cell = lambda t: [AC.load_cell(t.format(s=s)) for s in EVAL]  # noqa: E731
    stackc = lambda cs: (np.concatenate([c["landed"] for c in cs])[None], np.concatenate([c["err"] for c in cs])[None])  # noqa: E731
    ref = {s: c["ids"] for s, c in zip(EVAL, cell(f"{M4}/L0_s1_dr1.0_s{{s}}.json"))}
    for var, l0 in VARIANTS:
        arms, ok = {}, True
        for k, t in {"L0v": f"{CONF}/var10/{var}_{l0}/eval/L0_{var}_{l0}_dr1.0_s{{s}}.json",
                     "RMRv": f"{CONF}/var10/{var}_{l0}/eval/RMR_{var}_{l0}_dr1.0_s{{s}}.json",
                     "L0b": f"{M4}/L0_{l0}_dr1.0_s{{s}}.json", "RMRb": f"{M4}/HAND_{l0}_dr1.0_s{{s}}.json"}.items():
            cs = cell(t)
            ok &= all(c["ids"] == ref[s] for s, c in zip(EVAL, cs))
            arms[k] = stackc(cs)
        assert ok, f"variant {var} not aligned with baseline scenarios"
        p, b = AC.boot(arms, IDXA)
        res["variants"][var] = {"l0_seed": l0, "label": AC.VAR_LABEL[var]} | {
            k: {m: AC.ci(p[k][m], b[k][m]) for m in ("cep50", "cep90", "s05", "dl")} for k in arms} | {
            "RMRv-L0v": AC.diff(p["RMRv"], b["RMRv"], p["L0v"], b["L0v"]),
            "L0v-L0b": AC.diff(p["L0v"], b["L0v"], p["L0b"], b["L0b"]),
            "RMRv-RMRb": AC.diff(p["RMRv"], b["RMRv"], p["RMRb"], b["RMRb"])}
    json.dump(res, open(OUT, "w"), indent=1)
    for P in L0S:
        print(P, "L0", round(res["cross"][P]["L0"]["cep50"][0], 3),
              [(R, round(res["cross"][P][R]["cep50"][0], 3), round(res["cross"][P][R]["vsL0"]["r50"][0], 1)) for R in L0S])
    for v, d in res["variants"].items():
        print(v, round(d["L0v"]["cep50"][0], 3), round(d["RMRv"]["cep50"][0], 3), [round(x, 1) for x in d["RMRv-L0v"]["r50"]])


if __name__ == "__main__":
    main()
