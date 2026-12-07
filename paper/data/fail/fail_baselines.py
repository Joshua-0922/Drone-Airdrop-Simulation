"""표 IX의 규칙 기준선 행: 배달하지 못한 에피소드의 종료 원인과 모든 기준선이 함께 실패한 시나리오. r2 2부, 2026-12-07, CPU.

  ~/yoonho_ws/env_isaaclab/bin/python paper/data/fail/fail_baselines.py

입력: paper/data/r1_ext/r1exp/eval/{T0, T0fix_r0.3_v0.3, T2v1.0, T2v1.5, T2v2.5}_dr1.0_s{6000,7000,8000}.json
      (새 평가 seed 6000-8000, 로컬, s = 1, exp_066). 바람 보정 정지 낙하(HW*)는 외부 비교 방법 대기([M1])라 넣지 않는다.
출력: fail_baselines.json (같은 폴더)
정의: fail_paired.py와 같다. 배달하지 못함 = landed False, 원인 = cause_labels[cause].
      시나리오 키 = (평가 seed, payload_bc_scale, release_delay). 기준선끼리는 같은 시나리오 목록(agg_r1_ext.md A3).
"""
import json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
EV = os.path.join(HERE, "..", "r1_ext", "r1exp", "eval")
SEEDS = (6000, 7000, 8000)
ARMS = ("T0", "T0fix_r0.3_v0.3", "T2v1.0", "T2v1.5", "T2v2.5")


def load(arm):
    rows, labels = {}, None
    for s in SEEDS:
        d = json.load(open(os.path.join(EV, f"{arm}_dr1.0_s{s}.json")))
        e, labels = d["episodes"], d["cause_labels"]
        key = list(zip(np.round(e["payload_bc_scale"], 7), np.round(e["release_delay"], 7)))
        assert len(set(key)) == len(key) == 200
        for i, k in enumerate(key):
            rows[(s,) + k] = (bool(e["landed"][i]), labels[int(e["cause"][i])], bool(e["released"][i]))
    return rows, labels


def main():
    data = {a: load(a)[0] for a in ARMS}
    keys = set(data[ARMS[0]])
    assert all(set(data[a]) == keys for a in ARMS)
    out = {"meta": {"source": "paper/data/r1_ext/r1exp/eval, eval seeds 6000-8000 (local), s=1, exp_066",
                    "script": "paper/data/fail/fail_baselines.py"}, "causes": {}, "common_undelivered": {}}
    for a in ARMS:
        nd = [v for v in data[a].values() if not v[0]]
        cnt = {}
        for v in nd:
            cnt[v[1]] = cnt.get(v[1], 0) + 1
        out["causes"][a] = {"episodes": len(data[a]), "delivered": len(data[a]) - len(nd), "undelivered": len(nd),
                            "by_cause": cnt, "released_but_not_landed": sum(v[2] for v in nd)}
    allfail = [k for k in keys if all(not data[a][k][0] for a in ARMS)]
    allto = [k for k in allfail if all(data[a][k][1] == "timeout" for a in ARMS)]
    out["common_undelivered"]["all_five"] = len(allfail)
    out["common_undelivered"]["all_five_all_timeout"] = len(allto)
    old4 = ("T0", "T2v1.0", "T2v1.5", "T2v2.5")
    out["common_undelivered"]["old_four"] = sum(all(not data[a][k][0] for a in old4) for k in keys)
    out["common_undelivered"]["n_scenarios"] = len(keys)
    json.dump(out, open(os.path.join(HERE, "fail_baselines.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
