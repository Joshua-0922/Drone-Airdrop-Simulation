"""감사 r1 (25_number_audit_r1.md): 원고 수치 가운데 표·노트에 바로 없는 것을 평가 JSON에서 다시 집계한다. CPU 수 초.
실행: ~/yoonho_ws/env_isaaclab/bin/python notes/research/paper_revision/handback/audit_r1_recompute.py
(1) 근접 저속 낙하(T0)의 낙하 순간 수평 속도·운반 거리 중앙값: s=0과 s=1 각각 (원고 05:21의 0.51 / 0.57 m)
(2) 기준선 시간 초과 시나리오의 교집합 (원고 05:81의 약 27개, 4.5%)
(3) 등속 통과 2.5 m/s의 aim_err_min 중앙값 (원고 05:79의 0.58 m)
(4) 기반 정책 낙하 순간 수직 속도 (원고 03:120)
(5) 기준선·학습 팔 낙하 고도 (원고 05:25)
"""
import json, os
import numpy as np

PD = 'paper/data'
EV = (3000, 4000, 5000)
G = 9.81


def ld(path):
    return json.load(open(path))


def cat(pat, field):
    return np.concatenate([np.asarray(ld(pat % s)['episodes'][field], float) for s in EV])


print('(1) T0 낙하 순간 수평 속도와 운반 거리 (released & landed)')
for cond in ('dr0', 'dr1.0'):
    pat = f'{PD}/base9/eval/T0_{cond}_s%d.json'
    v, vz, h, dl, land = (cat(pat, k) for k in ('release_speed_xy', 'release_vz', 'release_alt', 'release_delay', 'landed'))
    m = land > 0.5
    tf = (vz + np.sqrt(np.maximum(vz ** 2 + 2 * G * h, 0))) / G
    carry = v * (dl + tf)
    print(f'  {cond}: n={m.sum()}  v median {np.median(v[m]):.3f} mean {np.mean(v[m]):.3f}  carry median {np.median(carry[m]):.3f}  '
          f'alt median {np.median(h[m]):.3f}  err median {np.median(cat(pat, "release_impact_err")[m]):.3f}')

print('(2) 시간 초과 시나리오 (cause_labels에서 timeout)')
arms = ['T0_dr1.0', 'T2v1.0_dr1.0', 'T2v1.5_dr1.0', 'T2v2.5_dr1.0', 'T0_dr0', 'T2v1.0_dr0']
sets = {}
for a in arms:
    ids = set()
    for s in EV:
        j = ld(f'{PD}/base9/eval/{a}_s{s}.json')
        lab = j['cause_labels']
        to = [k for k, v in (lab.items() if isinstance(lab, dict) else enumerate(lab)) if 'time' in str(v).lower()]
        ep = j['episodes']
        key = list(zip(np.round(ep['payload_bc_scale'], 7), np.round(ep['release_delay'], 7)))
        for i, c in enumerate(ep['cause']):
            if str(c) in map(str, to) or (isinstance(lab, list) and 'time' in str(lab[int(c)]).lower()):
                ids.add((s,) + key[i])
    sets[a] = ids
    print(f'  {a}: timeouts {len(ids)}')
s1 = set.intersection(*[sets[a] for a in arms[:4]])
print(f'  intersection of the 4 s=1 baseline arms: {len(s1)} ({100 * len(s1) / 600:.1f}%)')
print(f'  intersection of all 6: {len(set.intersection(*sets.values()))}')
print('  cause_labels:', ld(f'{PD}/base9/eval/T0_dr1.0_s3000.json')['cause_labels'])

print('(3) T2v2.5 s=1 aim_err_min median (landed):')
pat = f'{PD}/base9/eval/T2v2.5_dr1.0_s%d.json'
am, land = cat(pat, 'aim_err_min'), cat(pat, 'landed') > 0.5
print(f'  landed {np.nanmedian(am[land]):.3f}, all finite {np.nanmedian(am[np.isfinite(am)]):.3f}')

print('(4) L0 낙하 순간 v_z (released), s=1, paper/data/grus8/pool')
for l0 in ('s1', 's2', 's4'):
    pat = f'{PD}/grus8/pool/L0_{l0}_dr1.0_s%d.json'
    vz, rel = cat(pat, 'release_vz'), cat(pat, 'released') > 0.5
    print(f'  {l0}: n={rel.sum()} mean {vz[rel].mean():+.3f} frac|vz|>0.45 {np.mean(np.abs(vz[rel]) > 0.45):.3f}')

print('(5) 낙하 고도 평균 (landed), s=1')
for a in ('T0', 'T2v1.0', 'T2v1.5', 'T2v2.5'):
    pat = f'{PD}/base9/eval/{a}_dr1.0_s%d.json'
    h, land = cat(pat, 'release_alt'), cat(pat, 'landed') > 0.5
    print(f'  {a}: {h[land].mean():.3f}')
