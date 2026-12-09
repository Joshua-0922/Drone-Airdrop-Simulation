"""exp_082 addendum 0.8 (3): per-policy k_c and A3C^W gains g_c = clip(1 - k_c, 0, 1) from the W-condition dumps,
with exp_081's a3_kdump.py method unchanged (writes ee/k_dump_W.json; the a3 file is not touched).
  ~/yoonho_ws/env_isaaclab/bin/python ee_kdump.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = [sys.argv[0], os.path.expanduser("~/yoonho_ws/isaac_verify_restore/out/ee/dump/W")]
sys.path.insert(0, f"{HERE}/../a3")
import a3_kdump as K  # noqa: E402

os.makedirs(f"{HERE}/kW", exist_ok=True)
K.HERE = f"{HERE}/kW"
K.main()
os.replace(f"{HERE}/kW/k_dump.json", f"{HERE}/k_dump_W.json")
os.rmdir(f"{HERE}/kW")
