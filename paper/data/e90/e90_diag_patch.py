# exp_090 diagnostic, appended to drone_airdrop/task_env.py of the run copy tmp/rebuild_e90_diag only (read-only: the
# original _resolve_release runs unchanged). One JSON line per release command of an env slot's first episode:
# held = 100 Hz ticks the request (action[4] > 0.5) had been on, genuine = the predicted error was still closing on the
# tick before (the 100 Hz test found the crossing), else it was already opening when the request arrived.
import json as _json
import os as _os

if _os.environ.get("E90_DIAG"):
    _orig_rr = DroneAirdropTaskEnv._resolve_release

    def _rr(self):
        s = getattr(self, "_e90", None)
        if s is None:
            N = self.num_envs
            s = self._e90 = {"held": torch.zeros(N, device=self.device), "p1": torch.full((N,), float("inf"), device=self.device),
                             "p2": torch.full((N,), float("inf"), device=self.device), "done": torch.zeros(N, dtype=torch.bool, device=self.device),
                             "n": 0}
        rel0 = self._released.clone()
        s["held"] = torch.where(self._wants_drop, s["held"] + 1, torch.zeros_like(s["held"]))
        tick = s["n"] % int(self.cfg.decimation)
        s["n"] += 1
        _orig_rr(self)
        d = self._d_impact_sub_prev
        fire = self._released & ~rel0 & ~s["done"]
        if bool(fire.any()):
            i = fire.nonzero().squeeze(-1)
            cols = [i, s["held"][i], (s["p1"][i] < s["p2"][i]).float(), d[i], self._detected[i].float()]
            with open(_os.environ["E90_DIAG"], "a") as fh:
                for r in zip(*[c.tolist() for c in cols]):
                    fh.write(_json.dumps({"env": r[0], "held": r[1], "genuine": r[2], "d": r[3], "det": r[4], "tick": tick}) + "\n")
            s["done"] |= fire
        s["p2"], s["p1"] = s["p1"], d.clone()

    DroneAirdropTaskEnv._resolve_release = _rr
