"""Numpy port vs the torch originals (golden pairs written by isaac_lab/_export_deploy.py)."""
import os
import math
import numpy as np
from drop_policy import policy_core as pc

M = np.load(os.path.join(os.path.dirname(__file__), "..", "models", "drop_policy_models.npz"))


def test_actor_matches_torch():
    a = pc.Actor(M)
    out = np.stack([a(o) for o in M["golden_obs"]])
    assert np.abs(out - M["golden_act"]).max() < 1e-4


def test_constants_match_isaac_cfg():
    """policy_core constants == the cfg defaults _export_deploy.py parsed from isaac_lab/drone_airdrop."""
    c = lambda k: M["cfg_" + k]  # noqa: E731
    assert np.allclose(pc.ACT_SCALE, [c("vx_scale")[0], c("vy_scale")[0], c("vz_scale")[0], c("yaw_scale")[0]])
    for name, key in [("VZ_DOWN_MAX", "vz_down_max"), ("RATE_LIMIT", "rate_limit"), ("G", "gravity"),
                      ("RELEASE_DELAY_MEAN", "release_delay_mean"), ("PAYLOAD_MOUNT_Z", "payload_mount_z"),
                      ("PAYLOAD_GROUND_Z", "payload_ground_z"), ("PAYLOAD_LAND_EPS", "payload_land_eps"),
                      ("DRAG_COEF_NOMINAL", "payload_drag_coef_nominal"), ("RESIDUAL_SCALE", "oracle_scale"),
                      ("REVEAL_RADIUS", "reveal_radius")]:
        assert getattr(pc, name) == c(key)[0], name
    for k, v in pc.GATE.items():
        assert v == c(k)[0], k
    assert pc.EPISODE_STEPS == round(c("episode_length_s")[0] / pc.POLICY_DT)
    lo, hi = c("detect_delay_range_s")
    assert lo <= pc.DETECT_DELAY <= hi and pc.DETECT_DELAY <= pc.POLICY_DT   # acquired one policy step late
    # the values the dumped Isaac run actually used (play.py _sl_save consts)
    tau, mount, land, _, g, _ = M["replay_consts"]
    assert (pc.RELEASE_DELAY_MEAN, pc.PAYLOAD_MOUNT_Z, pc.PAYLOAD_GROUND_Z + pc.PAYLOAD_LAND_EPS, pc.G) == (tau, mount, land, g)


def test_rmr_sequence_matches_torch():
    r = pc.RMRResidual(M)
    for o, x, d in zip(M["golden_rmr_obs"], M["golden_rmr_x"], M["golden_rmr_out"]):
        r2 = pc.RMRResidual(M); r2.acc, r2.cnt, r2.v0 = r.acc.copy(), r.cnt, r.v0   # features without the net
        assert np.abs(r2.features(o) - x).max() < 1e-5
        assert np.abs(r(o) - d).max() < 1e-4
    r.reset()   # handoff: the accumulators start over
    assert np.abs(r(M["golden_rmr_obs"][0]) - M["golden_rmr_out"][0]).max() < 1e-4


def test_gru_sequence_matches_torch():
    g = pc.GRUResidual(M)
    out = np.stack([g(o) for o in M["golden_rmr_obs"]])
    assert np.abs(out - M["golden_gru"]).max() < 1e-4


def test_replay_real_isaac_episodes_actor_and_rmr():
    """Dumped observations of real Isaac episodes (8 env slots x 402 steps, resets included):
    numpy actor and numpy RMR == torch on the same sequences."""
    obs, new = M["replay_obs"], M["replay_new"]
    a = pc.Actor(M)
    worst_a = worst_r = 0.0
    for n in range(obs.shape[1]):
        r = pc.RMRResidual(M)
        for k in range(obs.shape[0]):
            if new[k, n]:
                r.reset()
            worst_a = max(worst_a, np.abs(a(obs[k, n]) - M["replay_act"][k, n]).max())
            worst_r = max(worst_r, np.abs(r(obs[k, n]) - M["replay_rmr"][k, n]).max())
    assert new.sum() > 20 and worst_a < 1e-4 and worst_r < 1e-4, (worst_a, worst_r)


def _rot(roll, pitch, yaw):
    cr, sr, cp, sp, cy, sy = math.cos(roll), math.sin(roll), math.cos(pitch), math.sin(pitch), math.cos(yaw), math.sin(yaw)
    return (np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]]) @ np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])
            @ np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]]))


def test_replay_observation_builder_vs_isaac():
    """The numpy observation built from the dumped TRUE state reproduces the dumped Isaac observation
    (which carries sensor noise: 0.01 per channel, 0.05 m/s on velocity) on every channel that is a
    function of position / velocity / target / flags. Attitude, body rates and prev_action are not in
    the dump and are fed back from the observation itself (so channels 9-15, 21-24 are not tested).
    The target is not dumped either: it is recovered per episode from channels 0:2."""
    obs, new, st = M["replay_obs"], M["replay_new"], M["replay_state"]
    det, att, el = M["replay_detected"] > 0.5, M["replay_attached"] > 0.5, M["replay_ep_len"]
    chans = [0, 1, 2, 3, 4, 5, 6, 7, 8, 16, 17, 18, 19, 20, 25]
    p = pc.DropPolicy(dict(M), np.zeros(2), arm="L0")
    errs = []
    for n in range(obs.shape[1]):
        starts = np.flatnonzero(new[:, n]).tolist() + [obs.shape[0]]
        for s, e in zip(starts[:-1], starts[1:]):
            d = det[s:e, n]
            if d.sum() < 8:
                continue
            p.target_xy = np.median(st[s:e, n, :2][d] + 20.0 * obs[s:e, n, :2][d], axis=0)
            for k in range(s, e):
                o = obs[k, n]
                p.prev_action, p.attached, p.step_count = o[21:25], bool(att[k, n]), el[k, n]
                pos = np.array([st[k, n, 0], st[k, n, 1], st[k, n, 4]]); vel = np.array([st[k, n, 2], st[k, n, 3], st[k, n, 5]])
                mine = p.observation(pos, vel, _rot(o[9] * math.pi, o[10] * math.pi, math.atan2(o[11], o[12])),
                                     o[13:16] * math.pi, bool(det[k, n]))
                errs.append((mine - o)[chans])
    errs = np.array(errs)
    assert len(errs) > 1000
    assert np.abs(errs).mean(0).max() < 0.02, np.abs(errs).mean(0)    # noise level
    assert np.abs(errs.mean(0)).max() < 0.005, errs.mean(0)           # no systematic offset (wrong tau = 0.03 on ch 2)


def _level(pos, vel):
    return np.asarray(pos, float), np.asarray(vel, float), np.eye(3), np.zeros(3)


def test_step_rmr_residual_detection_delay_and_descent_floor():
    p = pc.DropPolicy(dict(M), np.array([5.0, 0.0]), arm="RMR")
    p.reset(np.array([3.0, 0.0, 0.0]))
    assert np.allclose(p.prev_action, [0.75, 0.0, 0.0, 0.0])
    state = _level([0.0, 0.0, 7.0], [3.0, 0.0, 0.0])           # 5 m from the target: inside the reveal radius
    _, _, obs1 = p.step(*state)
    assert obs1[25] == 0.0 and np.all(obs1[:5] == 0.0)          # not acquired on the first step inside
    assert np.allclose(p.residual_m, pc.RMRResidual(M)(obs1), atol=1e-9)
    nom = pc.nominal_impact([0.0, 0.0], [3.0, 0.0], 0.0, 7.0)
    err, _, _ = p.ccip(state[0], state[1])
    assert np.allclose(err, nom + np.clip(p.residual_m, -2.0, 2.0) - p.target_xy)
    _, _, obs2 = p.step(*state)
    assert obs2[25] == 1.0 and abs(obs2[2] - err[0] / 10.0) < 1e-6   # acquired; aim error carries the residual
    # descent command floor: T0 high above its release altitude asks for -2 m/s, the command stops at -1.5
    t0 = pc.DropPolicy(dict(M), np.array([50.0, 0.0]), arm="T0")
    t0.reset(np.array([3.0, 0.0, 0.0]))
    for _ in range(6):
        v, _, _ = t0.step(*_level([0.0, 0.0, 8.0], [3.0, 0.0, 0.0]))
    assert v[2] == -pc.VZ_DOWN_MAX and abs(t0.prev_action[2] + 2.0 / 3.0) < 1e-9


def test_baseline_t2_fires_at_the_horizon_minimum():
    lead = pc.nominal_impact([0.0, 0.0], [1.0, 0.0], 0.0, 5.3)[0]      # impact point ahead of the drone
    before = pc.baseline_action("T2", [0.0, 0.0, 5.3], [1.0, 0.0, 0.0], np.array([lead + 0.5, 0.0]), True)
    at = pc.baseline_action("T2", [0.0, 0.0, 5.3], [1.0, 0.0, 0.0], np.array([lead - 0.01, 0.0]), True)
    far = pc.baseline_action("T2", [0.0, 0.0, 5.3], [1.0, 0.0, 0.0], np.array([lead - 2.0, 0.0]), True)
    assert before[4] == -1.0 and at[4] == 1.0 and far[4] == -1.0      # still closing / minimum now / minimum now but > gate radius
    assert abs(before[0] - 1.0 / 4.0) < 1e-9 and before[1] == 0.0 and before[2] == 0.0   # 1 m/s pass, level at 5.3 m
    blind = pc.baseline_action("T2", [0.0, 0.0, 6.3], [0.0, 2.0, 0.0], np.array([20.0, 0.0]), False)
    assert np.allclose(blind[:3], [0.0, 1.0, -0.8 / 3.0])               # holds its direction at 4 m/s (clipped), descends


def test_baseline_t0_hover_rule():
    tgt = np.array([10.0, 0.0])
    assert pc.baseline_action("T0", [9.5, 0.0, 5.3], [0.3, 0.0, 0.0], tgt, True)[4] == 1.0
    assert pc.baseline_action("T0", [9.5, 0.0, 5.3], [1.0, 0.0, 0.0], tgt, True)[4] == -1.0    # not stopped
    assert pc.baseline_action("T0", [8.0, 0.0, 5.3], [0.3, 0.0, 0.0], tgt, True)[4] == -1.0    # not overhead
    a = pc.baseline_action("T0", [0.0, 1.0, 5.3], [3.0, 0.0, 0.0], tgt, True)
    assert np.allclose(a[:2], [1.0, -0.6 / 3.0])                        # kp 0.6, capped at 4 m/s


def test_release_first_crossing_and_gate():
    p = pc.DropPolicy(dict(M), np.array([10.0, 0.0]), arm="L0")
    p.reset(np.zeros(3)); p.wants_drop = True
    lead = pc.nominal_impact([0.0, 0.0], [2.0, 0.0], 0.0, 6.0)[0]
    x0 = 10.0 - lead                                                    # predicted impact exactly on the target
    fired = [p.release_check(*_level([x, 0.0, 6.0], [2.0, 0.0, 0.0])) for x in (x0 - 0.04, x0 - 0.02, x0 - 0.005, x0 + 0.015, x0 + 0.035)]
    assert fired == [False, False, False, True, False]                  # once, on the first sub-step that stops closing
    for bad in (_level([x0 + 0.015, 0.0, 4.9], [2.0, 0.0, 0.0]),       # below the 5 m floor
                _level([x0 + 0.015, 0.0, 6.0], [2.0, 0.0, -0.6])):     # not level: |vz| > 0.5
        q = pc.DropPolicy(dict(M), np.array([10.0, 0.0]), arm="L0")
        q.reset(np.zeros(3)); q.wants_drop = True
        q.release_check(*_level([x0 - 0.2, 0.0, 6.0], [2.0, 0.0, 0.0]))
        assert q.release_check(*bad) is False


def test_nominal_impact_matches_isaac():
    for i in range(len(M["golden_pos"])):
        nom = pc.nominal_impact(M["golden_pos"][i], M["golden_vel"][i], M["golden_vz"][i], M["golden_alt"][i])
        assert np.abs(nom - M["golden_nom"][i]).max() < 1e-3
        assert abs(pc.time_to_fall(M["golden_alt"][i], M["golden_vz"][i]) - M["golden_tf"][i]) < 1e-4


def test_frames_level_hover_facing_east():
    # PX4: yaw 90 deg (facing East) level; NED velocity 1 m/s East -> ENU vx = 1, yaw_enu = 0
    q = (math.cos(math.pi / 4), 0.0, 0.0, math.sin(math.pi / 4))
    pos, vel, R, ang = pc.px4_to_enu([2.0, 3.0, -10.0], [0.0, 1.0, 0.5], q, [0.1, 0.2, 0.3])
    assert np.allclose(pos, [3.0, 2.0, 10.0]) and np.allclose(vel, [1.0, 0.0, -0.5])
    r, p, y = pc.euler_xyz(R)
    assert abs(r) < 1e-9 and abs(p) < 1e-9 and abs(y) < 1e-9
    assert np.allclose(ang, [0.1, -0.2, -0.3])


def test_pitch_sign_nose_down_forward():
    # FRD pitch -10 deg (nose down) facing North -> FLU pitch +10 deg in Isaac's xyz convention
    th = math.radians(-10)
    q = (math.cos(th / 2), 0.0, math.sin(th / 2), 0.0)
    _, _, R, _ = pc.px4_to_enu([0, 0, 0], [0, 0, 0], q, [0, 0, 0])
    r, p, y = pc.euler_xyz(R)
    assert abs(math.degrees(p) - 10.0) < 1e-6 and abs(math.degrees(y) - 90.0) < 1e-6
