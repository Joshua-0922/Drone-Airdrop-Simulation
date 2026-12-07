"""그림 3 (자체 보정과 과보정, (a) 기반 정책 단독) — 개정 r1.

실행 (CPU, GPU·Isaac 불필요):
  ~/yoonho_ws/env_isaaclab/bin/python paper/figures/make_fig_selfcomp.py               # 저장소 자료에서 (수 초)
  ~/yoonho_ws/env_isaaclab/bin/python paper/figures/make_fig_selfcomp.py --from_dumps  # 덤프에서 다시 추출 (약 2-3분)
출력: paper/figures/r1_fig_selfcomp.png, 표준출력에 정책별 기울기와 자체 보정 비율

자료: 잔차의 학습 자료로 쓴 기반 정책 단독 비행 기록(외란 세기 s=1, 수집 seed 1000·2000, 정책 seed 1·2·4 각 3000 에피소드).
      평가 seed 3000-8000과 겹치지 않는다.
      저장소 자료: paper/data/selfcomp/rows_s{1,2,4}.npz — 덤프에서 아래 load()로 뽑은 에피소드별 값(M, Wpre, D, Wr).
      덤프 원본(정책·seed당 13-14 MB, 저장소에 넣지 않음): 서버 /tmp 백업 복원본
      ~/yoonho_ws/isaac_verify_restore/tmp/grus8/s{1,2,4}/v2_s1{a,b}.npz  (--from_dumps, 환경 변수 SELFCOMP_DUMPS로 경로 변경)
      r1.1(2026-12-07): 저장소 자료에서 그린 그림이 덤프에서 그린 그림과 바이트 단위로 같음을 확인했다.
계산: notes/research/paper_revision/handback/bias_probe_v2.py의 load()와 자체 보정 비율 부분을 그대로 옮겼다
      (21_student_answers_r1.md 표 0-C, Q1, Q16). 좌표 규약은 같은 노트 0.1절.
  - 착지 오차 벡터 M = 착지점 - 목표 지점 (세계 좌표), 낙하 전 평균풍 Wpre, 낙하 직전 프레임의 바람 표류 D와 순간 바람 Wr
  - 표류의 풍속 기울기 g_drift = polyfit(Wr, D), 착지 오차의 풍속 기울기 g_miss = polyfit(Wpre, M) (두 축을 합쳐 1차 회귀)
  - 자체 보정 비율 = 1 - g_miss / g_drift   (주 값, 11_advisor_review_plan_r1.md 2.2절 C1)
그림: 가로축 = 낙하 전 평균풍 크기, 세로축 = 착지 오차 벡터의 바람 방향 성분. 점은 에피소드, 실선은 착지 오차 기울기,
      점선은 바람 표류 기울기(정책이 전혀 보정하지 않았을 때의 기준).
"""
import os
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.environ.get('SELFCOMP_DUMPS', os.path.expanduser('~/yoonho_ws/isaac_verify_restore/tmp/grus8'))
ROWS = os.path.join(HERE, '..', 'data', 'selfcomp')
OUT = os.path.join(HERE, 'r1_fig_selfcomp.png')
FROM_DUMPS = '--from_dumps' in sys.argv


def load_dumps(seed):
    rows = {k: [] for k in ('M', 'Wpre', 'D', 'Wr')}
    for tag in 'ab':
        d = np.load(f'{R}/s{seed}/v2_s1{tag}.npz')
        att, el = d['attached'] > 0.5, d['ep_len']
        miss, mn, wind, drift = d['miss'], d['miss_n'], d['wind'], d['drift']
        T, N = el.shape[:2]
        new = np.ones((T, N), bool)
        new[1:] = el[1:] <= el[:-1]
        for n in range(N):
            st_ = np.flatnonzero(new[:, n]).tolist() + [T]
            for s, e in zip(st_[:-1], st_[1:]):
                if e < T and mn[e, n] > mn[s, n]:
                    a = np.flatnonzero(att[s:e, n])
                    if len(a) == 0:
                        continue
                    r = s + a[-1]
                    rows['M'].append(miss[e, n])
                    rows['Wpre'].append(wind[s:r + 1, n].mean(0))
                    rows['D'].append(drift[r, n])
                    rows['Wr'].append(wind[r, n])
    return {k: np.array(v) for k, v in rows.items()}


def load(seed):
    f = os.path.join(ROWS, f'rows_s{seed}.npz')
    if FROM_DUMPS:
        d = load_dumps(seed)
        os.makedirs(ROWS, exist_ok=True)
        np.savez_compressed(f, **d)
        return d
    z = np.load(f)
    return {k: z[k] for k in ('M', 'Wpre', 'D', 'Wr')}


plt.rcParams.update({"font.family": "Noto Sans CJK JP", "axes.unicode_minus": False, "font.size": 7,  # r3: 한국어 글자(30번 경미 6)
                     "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
                     "savefig.dpi": 300, "savefig.bbox": "tight", "savefig.pad_inches": 0.02})
fig, axs = plt.subplots(1, 3, figsize=(3.5, 1.55), sharey=True)
rng = np.random.default_rng(0)
for ax, seed in zip(axs, (1, 2, 4)):
    d = load(seed)
    g_drift = np.polyfit(d['Wr'].ravel(), d['D'].ravel(), 1)[0]
    g_miss = np.polyfit(d['Wpre'].ravel(), d['M'].ravel(), 1)[0]
    ratio = 1 - g_miss / g_drift
    print(f'seed {seed}: episodes {len(d["M"])}, drift slope {g_drift:.3f}, miss slope {g_miss:.3f}, self-comp {ratio:.3f}')
    w = np.linalg.norm(d['Wpre'], axis=1)
    u = d['Wpre'] / np.maximum(w[:, None], 1e-6)
    along = (d['M'] * u).sum(1)
    idx = rng.choice(len(w), size=min(800, len(w)), replace=False)
    ax.scatter(w[idx], along[idx], s=1.0, color='#1baf7a', alpha=0.35, lw=0, rasterized=True)
    xs = np.array([0, 6.5])
    ax.plot(xs, g_drift * xs, '--', color='#52514e', lw=0.9, label='바람 표류')
    ax.plot(xs, g_miss * xs, '-', color='#0b6e4f', lw=1.1, label='기반 정책')
    ax.axhline(0, color='#cccccc', lw=0.5, zorder=0)
    ax.set_title(f'정책 seed {seed}: {ratio:.2f}', fontsize=6.2, pad=4)
    ax.set_xlim(0, 6.5); ax.set_ylim(-0.9, 1.8); ax.set_xticks([0, 2, 4, 6])
    ax.set_xlabel('평균풍 [m/s]', fontsize=6.5)
axs[0].set_ylabel('바람 방향\n착지 오차 [m]', fontsize=6.5)
axs[0].legend(loc='upper left', fontsize=5.5, handlelength=1.6)
fig.savefig(OUT)
print('written', OUT)
