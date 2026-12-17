# exp_090 failure diagnostic, appended to task_env.py of tmp/rebuild_e90_diag only (read-only). With E90_TRAJ=<file.pt>
# it stores, for the first episode of every env slot, per policy step: x, y, z, vx, vy, vz, roll, pitch, detected, alive.
if _os.environ.get("E90_TRAJ"):
    _orig_go = DroneAirdropTaskEnv._get_observations

    def _go(self):
        out = _orig_go(self)
        s = getattr(self, "_e90t", None)
        if s is None:
            s = self._e90t = {"rows": [], "ep": torch.zeros(self.num_envs, device=self.device), "prev": self.episode_length_buf.clone() * 0 - 1}
        elb = self.episode_length_buf
        s["ep"] += ((elb <= s["prev"]) & (s["prev"] > 0)).float()
        s["prev"] = elb.clone()
        p = self._robot.data.root_pos_w - self.scene.env_origins
        r, pt, _ = euler_xyz_from_quat(self._robot.data.root_quat_w)
        w = lambda a: torch.atan2(torch.sin(a), torch.cos(a))  # noqa: E731
        s["rows"].append(torch.cat([p, self._robot.data.root_lin_vel_w, w(r)[:, None], w(pt)[:, None],
                                    self._detected.float()[:, None], (s["ep"] == 0).float()[:, None]], 1).cpu())
        s.setdefault("tgt", self._target_xy.cpu().clone())
        if len(s["rows"]) in (60, 120, 205):
            torch.save({"rows": torch.stack(s["rows"]), "tgt": s["tgt"]}, _os.environ["E90_TRAJ"])
        return out

    DroneAirdropTaskEnv._get_observations = _go
