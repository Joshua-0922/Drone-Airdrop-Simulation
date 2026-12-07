"""bias_probe_v2 — 지도교수 예비 분석(bias_probe.py)의 좌표계 확인 후 보강판 (2026-12-07, 학생 답변 21_student_answers_r1 Q18).

좌표계 (코드 확인, 21_student_answers_r1.md Q18 참고):
  miss  = _last_miss_xy = 화물 착지점 - 목표 지점, 환경 원점 기준 세계 좌표 (drone_airdrop_env.py:1629)
  state = [pos_x, pos_y, vel_x, vel_y, alt, vz], 세계 좌표, 속도는 root_lin_vel_w (play.py:563-564, 581-589)
  wind  = _wind_xy = 프레임별 순간 바람(평균풍 + Dryden 돌풍), 공기가 향하는 방향(v_air = wind - v) (drone_airdrop_env.py:1362, 1599)
  drift = oracle_impact_residual(wind_only=True): 그 프레임에서 낙하하면 순간 바람이 만드는 표류(m)
  obs[2:4]*10 = 예측 착지점(공칭, 잔차 없음) - 인지 목표 지점 (task_env.py:_ccip, _get_observations)

v1과 달라진 점:
  (1) 바람 평균을 에피소드 전체(낙하 뒤 포함)와 낙하 전 구간(인과적) 두 가지로 계산
  (2) 2:1 분할을 20회 반복해 평균과 표준편차를 보고 (v1은 1회)
  (3) 등방 스칼라 이득 1개 모형(miss = c + g * wind)을 추가
  (4) 낙하 순간 수직 속도를 상태 항에 추가
  (5) 자체 보정 비율을 두 방법으로 계산: k = -(조준 오차 관측을 표류에 회귀한 기울기),
      1 - (착지 오차의 풍속 기울기)/(표류의 풍속 기울기)
여전히 개방 루프 근사이다. 예측을 뺀 나머지일 뿐, 그 보정을 넣고 비행한 결과가 아니다.

실행: ~/yoonho_ws/env_isaaclab/bin/python bias_probe_v2.py   (CPU, 약 3분)
"""
import numpy as np

R = '/home/hoyaaa04/yoonho_ws/isaac_verify_restore/tmp/grus8'


def load(seed):
    rows = {k: [] for k in ('M', 'Wall', 'Wpre', 'V', 'H', 'VZ', 'A', 'D', 'Wr')}
    for tag in 'ab':
        d = np.load(f'{R}/s{seed}/v2_s1{tag}.npz')
        obs, st, att, el = d['obs'], d['state'], d['attached'] > 0.5, d['ep_len']
        miss, mn, wind, drift = d['miss'], d['miss_n'], d['wind'], d['drift']
        T, N, _ = obs.shape
        new = np.ones((T, N), bool)
        new[1:] = el[1:] <= el[:-1]
        for n in range(N):
            st_ = np.flatnonzero(new[:, n]).tolist() + [T]
            for s, e in zip(st_[:-1], st_[1:]):
                if e < T and mn[e, n] > mn[s, n]:
                    a = np.flatnonzero(att[s:e, n])
                    if len(a) == 0:
                        continue
                    r = s + a[-1]                       # 마지막 탑재 프레임
                    rows['M'].append(miss[e, n])
                    rows['Wall'].append(wind[s:e, n].mean(0))
                    rows['Wpre'].append(wind[s:r + 1, n].mean(0))
                    rows['V'].append(st[r, n, 2:4])
                    rows['H'].append(st[r, n, 4])
                    rows['VZ'].append(st[r, n, 5])
                    rows['A'].append(obs[r, n, 2:4] * 10.0)
                    rows['D'].append(drift[r, n])
                    rows['Wr'].append(wind[r, n])
    return {k: np.array(v) for k, v in rows.items()}


def rot(x, v):
    u = v / np.linalg.norm(v, axis=1, keepdims=True)
    nrm = np.stack([-u[:, 1], u[:, 0]], 1)
    return np.stack([(x * u).sum(1), (x * nrm).sum(1)], 1)


def med(x):
    return np.median(np.linalg.norm(x, axis=1))


def p90(x):
    return np.percentile(np.linalg.norm(x, axis=1), 90)


def fit_res(X, Y, tr, te):
    B = np.linalg.lstsq(X[tr], Y[tr], rcond=None)[0]
    return Y[te] - X[te] @ B, B


for seed in (1, 2, 4):
    d = load(seed)
    n = len(d['M'])
    M = rot(d['M'], d['V'])
    Wa, Wp = rot(d['Wall'], d['V']), rot(d['Wpre'], d['V'])
    spd = np.linalg.norm(d['V'], axis=1)
    one = np.ones(n)
    designs = {
        'L0 (no correction)': None,
        'const only': np.c_[one],
        'const + iso gain x wind(pre-release)': None,       # 특수 처리
        'const + linear(wind, whole episode)': np.c_[one, Wa],
        'const + linear(wind, pre-release)': np.c_[one, Wp],
        '+ release speed, alt, vz, wind x speed': np.c_[one, Wp, spd, d['H'], d['VZ'], Wp * spd[:, None]],
    }
    res = {k: [] for k in designs}
    bins = {(0, 2): [], (2, 4): [], (4, 99): []}
    gains = []
    wmag = np.linalg.norm(d['Wpre'], axis=1)
    for rep in range(20):
        rng = np.random.default_rng(rep)
        idx = rng.permutation(n)
        tr, te = idx[:2 * n // 3], idx[2 * n // 3:]
        for k, X in designs.items():
            if k.startswith('L0'):
                r = M[te]
            elif k.startswith('const + iso'):
                # miss = c + g * w : 두 축에 같은 스칼라 g
                c0 = M[tr].mean(0)
                w0 = Wp[tr].mean(0)
                g = (((M[tr] - c0) * (Wp[tr] - w0)).sum()) / (((Wp[tr] - w0) ** 2).sum())
                c = c0 - g * w0
                gains.append(g)
                r = M[te] - (c + g * Wp[te])
            else:
                r, _ = fit_res(X, M, tr, te)
            res[k].append((med(r), p90(r)))
        r_lin, _ = fit_res(designs['const + linear(wind, pre-release)'], M, tr, te)
        for (lo, hi) in bins:
            kk = (wmag[te] >= lo) & (wmag[te] < hi)
            bins[(lo, hi)].append((med(M[te][kk]), med(r_lin[kk]), kk.sum()))
    print(f'=== L0 seed {seed}: episodes {n}, release speed {spd.mean():.2f} m/s, alt {d["H"].mean():.2f} m, '
          f'vz {d["VZ"].mean():+.2f} m/s (frac>0 {np.mean(d["VZ"] > 0):.2f})')
    for k, v in res.items():
        v = np.array(v)
        print(f'  {k:42s} median {v[:, 0].mean():.3f} +- {v[:, 0].std():.3f} | p90 {v[:, 1].mean():.3f} +- {v[:, 1].std():.3f}')
    print(f'  iso gain g (m per m/s): {np.mean(gains):.3f} +- {np.std(gains):.3f}')
    for (lo, hi), v in bins.items():
        v = np.array(v)
        print(f'   wind {lo}-{hi if hi < 99 else "inf"} m/s (n_te~{v[:, 2].mean():.0f}): L0 {v[:, 0].mean():.3f} -> lin(pre) {v[:, 1].mean():.3f}')
    # 자체 보정 비율, 두 방법
    k_aim = -np.polyfit(d['D'].ravel(), d['A'].ravel(), 1)[0]
    g_drift = np.polyfit(d['Wr'].ravel(), d['D'].ravel(), 1)[0]
    g_miss = np.polyfit(d['Wpre'].ravel(), d['M'].ravel(), 1)[0]
    print(f'  self-compensation: k(aim on drift) {k_aim:.3f} | drift per m/s {g_drift:.3f} | miss per m/s {g_miss:.3f} '
          f'| 1 - miss/drift slope {1 - g_miss / g_drift:.3f}')
