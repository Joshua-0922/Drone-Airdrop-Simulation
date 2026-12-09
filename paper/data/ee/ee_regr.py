"""exp_082 regression check (0.3 / 0.8): condition F (all factors on, multipliers at the default 1.0, code with the new
switches) must reproduce the earlier scenario-synced files episode by episode:
F_L0 = e0 L0, F_R = e0 HAND, F_A1 = e0 A1, F_A0 = a3 A0.   ~/yoonho_ws/env_isaaclab/bin/python ee_regr.py"""
import json
import os

OUT = os.path.expanduser("~/yoonho_ws/isaac_verify_restore/out")
MAP = {"L0": f"{OUT}/e0/eval/L0", "R": f"{OUT}/e0/eval/HAND", "A1": f"{OUT}/e0/eval/A1", "A0": f"{OUT}/a3/eval/A0"}
res = {}
for a, ref in MAP.items():
    ok = 0
    for p in ("s1", "s2", "s4"):
        for s in (6000, 7000, 8000):
            x = json.load(open(f"{OUT}/ee/eval/F_{a}_{p}_s{s}.json"))["episodes"]
            y = json.load(open(f"{ref}_{p}_s{s}.json"))["episodes"]
            ok += int(x == y)
    res[a] = f"{ok}/9"
print(json.dumps(res))
json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "regr.json"), "w"))
