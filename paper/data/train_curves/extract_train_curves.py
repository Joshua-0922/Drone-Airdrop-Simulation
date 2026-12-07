"""기반 정책 학습 곡선과 모델 선택용 seed(1000) 곡선을 학습 로그·검증 JSON에서 뽑는다 (r2, 2026-12-07, CPU).

  ~/yoonho_ws/env_isaaclab/bin/python paper/data/train_curves/extract_train_curves.py \
      --logs ~/yoonho_ws/isaac_verify_restore/tmp/l0_s2r7/train_s{1,2,3}.log ~/yoonho_ws/isaac_verify_restore/tmp/l0_s2r7b/train_s4.log

입력
  - 학습 로그: rsl_rl 콘솔 출력(서버 컨테이너 /tmp/l0_s2r7, /tmp/l0_s2r7b; 백업 복원본 ~/yoonho_ws/isaac_verify_restore/tmp).
    로그 원본(약 31 MB)은 저장소에 넣지 않고, 이 스크립트가 뽑은 반복별 값만 train_curves.json에 둔다.
  - 검증 JSON: 같은 폴더 val/ (서버 /tmp/l0_s2r7/val, /tmp/l0_s2r7b/val 에서 복사; 평가 seed 1000 × 200, s = 1, 결정론적 행동).
출력: train_curves.json (정책 seed별 반복마다 Mean reward[보상 × 0.1], 성공 종료 비율, 경과 시간[s]; 검증 착지 오차 중앙값).
--logs 없이 실행하면 val/ 만 다시 집계하고 train 부분은 기존 파일 값을 유지한다.
"""
import argparse, glob, json, os, re
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "train_curves.json")
ANSI = re.compile(r"\x1b\[[0-9;]*m")


def parse_log(path):
    it, rows, cur = None, [], {}
    for line in open(path, errors="ignore"):
        line = ANSI.sub("", line)
        m = re.search(r"Learning iteration (\d+)/(\d+)", line)
        if m:
            if cur:
                rows.append(cur)
            cur = {"it": int(m.group(1)) + 1, "max_it": int(m.group(2))}   # 로그의 0부터 센 번호 → 끝낸 반복 수
            continue
        if not cur:
            continue
        for key, name in (("Mean reward:", "reward"), ("Mean episode length:", "ep_len"),
                          ("Episode_Termination/success:", "success"), ("Total timesteps:", "steps")):
            if key in line:
                cur[name] = float(line.split(":")[-1])
        m = re.search(r"Time elapsed:\s*(\d+):(\d+):(\d+)", line)
        if m:
            h, mi, s = map(int, m.groups())
            cur["elapsed_s"] = 3600 * h + 60 * mi + s
    if cur:
        rows.append(cur)
    return rows


def val_curves():
    out = {}
    for f in sorted(glob.glob(os.path.join(HERE, "val", "L0_s*_i*_dr1.0_s1000.json"))):
        m = re.search(r"L0_(s\d)_i(\d+)_", os.path.basename(f))
        d = json.load(open(f))
        e = d["episodes"]
        landed = np.asarray(e["landed"], bool)
        err = np.asarray(e["release_impact_err"], float)[landed]
        out.setdefault(m.group(1), []).append({
            "it": int(m.group(2)), "n": len(landed), "delivered": int(landed.sum()),
            "median_m": float(np.median(err)) if len(err) else None,
            "within05_pct": float(100 * (err <= 0.5).sum() / len(landed))})
    for k in out:
        out[k].sort(key=lambda r: r["it"])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--logs", nargs="*", default=[])
    a = ap.parse_args()
    res = json.load(open(OUT)) if os.path.exists(OUT) else {}
    res["meta"] = {"reward_unit": "rsl_rl Mean reward = 보상 합 x 0.1 (TaskRewardCfg.reward_scale)",
                   "val": "평가 seed 1000 x 200, s = 1, 서버(L4), 착지한 에피소드의 착지 오차 중앙값",
                   "gpu": "NVIDIA L4 (로그의 GPU 표). seed 1-3은 같은 GPU에서 동시에, seed 4는 단독으로 학습"}
    if a.logs:
        res["train"] = {}
        for p in a.logs:
            seed = re.search(r"train_(s\d)\.log", p).group(1)
            rows = parse_log(p)
            res["train"][seed] = {"source": p.replace(os.path.expanduser("~"), "~"),
                                  "iterations": [r["it"] for r in rows],
                                  "reward": [r.get("reward") for r in rows],
                                  "success": [r.get("success") for r in rows],
                                  "elapsed_s": [r.get("elapsed_s") for r in rows],
                                  "steps": [r.get("steps") for r in rows]}
    res["val"] = val_curves()
    json.dump(res, open(OUT, "w"), indent=0)
    for s, v in res["val"].items():
        print(s, [(r["it"], round(r["median_m"], 3) if r["median_m"] else None) for r in v])
    for s, t in res.get("train", {}).items():
        its = t["iterations"]; i1000 = its.index(1000) if 1000 in its else None
        print(s, "iters", its[-1], "elapsed@1000 h", None if i1000 is None else round(t["elapsed_s"][i1000] / 3600, 2),
              "elapsed@end h", round(t["elapsed_s"][-1] / 3600, 2), "reward@1000", None if i1000 is None else t["reward"][i1000],
              "steps@1000", None if i1000 is None else t["steps"][i1000])


if __name__ == "__main__":
    main()
