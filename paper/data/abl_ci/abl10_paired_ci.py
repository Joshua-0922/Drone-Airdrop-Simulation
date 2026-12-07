"""abl10_paired_ci — 제거 실험(exp_058, restore/tmp/abl10) 행에 쌍 부트스트랩 구간을 붙인다 (2026-12-07, 21_student_answers_r1 Q20).

쌍 맞춤: 평가 JSON의 에피소드 순서는 종료 순서라 팔마다 다르다. final_tables_v7과 같은 방식으로
시나리오 식별값(payload_bc_scale, release_delay)으로 정렬해 맞춘다(DR 1.0에서는 두 값이 연속 난수라 사실상 유일).
재표집 단위: 평가 seed별 200 시나리오(seed 3000/4000/5000 × 200 = 600)를 뽑고, 뽑힌 시나리오의
L0 seed 1·2·4 에피소드 3개가 함께 따라온다(논문 04_experiments.tex:84의 규약).
지표: 착지한 에피소드의 착지 오차 중앙값(CEP50)의 상대 차이 %. 미착지는 그 팔에서 제외(논문과 같음).
실행: ~/yoonho_ws/env_isaaclab/bin/python abl10_paired_ci.py   (CPU, 1분 이내)
"""
import json
import numpy as np

T = '/home/hoyaaa04/yoonho_ws/isaac_verify_restore/tmp'
P = '/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation/paper/data'
SEEDS = (1, 2, 4)
EVAL = (3000, 4000, 5000)


def load(path):
    e = json.load(open(path))['episodes']
    key = np.round(np.array(e['payload_bc_scale']), 6) * 1e3 + np.round(np.array(e['release_delay']), 6)
    o = np.argsort(key)
    err = np.array(e['release_impact_err'], float)
    err[~np.array(e['landed'], bool)] = np.nan
    return key[o], err[o]


def arm(fmt):
    """returns err[eval_idx, L0_seed_idx, scenario] (nan = not landed) and the keys for checking."""
    E = np.zeros((3, 3, 200))
    K = np.zeros((3, 3, 200))
    for i, ev in enumerate(EVAL):
        for j, s in enumerate(SEEDS):
            K[i, j], E[i, j] = load(fmt.format(s=s, ev=ev))
    return K, E


ref = {
    'L0': arm(P + '/grus8/pool/L0_s{s}_dr1.0_s{ev}.json'),
    'RMR': arm(P + '/hand9/eval/HAND_s{s}_dr1.0_s{ev}.json'),
}
rows = ['GATE', 'OBSPATH', 'DRIFT_g1', 'DRIFT_g0.5', 'OBS', 'NOGI', 'H64', 'H256', 'SEED1', 'SEED2',
        'N30_k0', 'N100_k0', 'N300', 'N1000']
arms = {r: arm(T + '/abl10/eval/' + r + '_s{s}_s{ev}.json') for r in rows}

# 쌍 맞춤 확인: 모든 팔의 정렬된 키가 기준과 같아야 한다
for name, (K, _) in list(arms.items()) + [('RMR', ref['RMR'])]:
    assert np.allclose(K, ref['L0'][0]), f'scenario keys differ for {name}'
print('pairing check passed: all arms share the 600 scenarios (x 3 L0 seeds)')

rng = np.random.default_rng(0)
B = 5000
idx = rng.integers(0, 200, size=(B, 3, 200))           # 평가 seed마다 200개 재표집


def cep50(E, ii):
    # E[3 eval, 3 L0 seed, 200]; ii[3, 200]
    x = np.stack([E[i][:, ii[i]] for i in range(3)])     # (3, 3, 200)
    return np.nanmedian(x)


def compare(Ea, Eb):
    pt = np.nanmedian(Ea) / np.nanmedian(Eb) - 1
    bs = np.array([cep50(Ea, idx[b]) / cep50(Eb, idx[b]) - 1 for b in range(B)])
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return 100 * pt, 100 * lo, 100 * hi


EL, ER = ref['L0'][1], ref['RMR'][1]
print(f'{"arm":12s} {"CEP50":>6s} | {"vs L0 % [95% CI]":>26s} | {"vs RMR % [95% CI]":>26s}')
print(f'{"L0":12s} {np.nanmedian(EL):6.3f} |')
p, lo, hi = compare(ER, EL)
print(f'{"RMR":12s} {np.nanmedian(ER):6.3f} | {p:+7.1f} [{lo:+6.1f}, {hi:+6.1f}]{"*" if hi < 0 or lo > 0 else " "}   |')
for r in rows:
    Ea = arms[r][1]
    a = compare(Ea, EL)
    b = compare(Ea, ER)
    sa = '*' if a[2] < 0 or a[1] > 0 else ' '
    sb = '*' if b[2] < 0 or b[1] > 0 else ' '
    print(f'{r:12s} {np.nanmedian(Ea):6.3f} | {a[0]:+7.1f} [{a[1]:+6.1f}, {a[2]:+6.1f}]{sa}   | {b[0]:+7.1f} [{b[1]:+6.1f}, {b[2]:+6.1f}]{sb}')
