"""감사 r1 (25_number_audit_r1.md): 자체 보정 비율·기울기를 그림 생성 없이 다시 계산한다.
paper/figures/make_fig_selfcomp.py의 load()와 계산을 그대로 옮기고, 그림 파일은 쓰지 않는다.
추가로 (1) 표류를 낙하 전 평균풍에 회귀한 기울기, (2) 관측 쪽 회귀 k, (3) 원점을 지나는 스칼라 회귀를 함께 낸다.
실행: ~/yoonho_ws/env_isaaclab/bin/python notes/research/paper_revision/handback/audit_r1_selfcomp.py
"""
import os
import numpy as np

R = os.path.expanduser('~/yoonho_ws/isaac_verify_restore/tmp/grus8')


def load(seed):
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


for seed in (1, 2, 4):
    d = load(seed)
    g_drift = np.polyfit(d['Wr'].ravel(), d['D'].ravel(), 1)[0]
    g_drift_pre = np.polyfit(d['Wpre'].ravel(), d['D'].ravel(), 1)[0]
    g_miss = np.polyfit(d['Wpre'].ravel(), d['M'].ravel(), 1)[0]
    print(f'seed {seed}: episodes {len(d["M"])}, drift slope (release-frame wind) {g_drift:.4f}, '
          f'drift slope (pre-release mean wind) {g_drift_pre:.4f}, miss slope {g_miss:.4f}, '
          f'self-comp {1 - g_miss / g_drift:.4f} (vs 1/3 = 0.3333), with pre-mean drift slope {1 - g_miss / g_drift_pre:.4f}')
