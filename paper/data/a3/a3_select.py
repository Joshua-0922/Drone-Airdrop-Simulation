"""exp_081 (A3) gain selection on validation seed 1000 (preregistered rule, exp_081 0.4). CPU:
  ~/yoonho_ws/env_isaaclab/bin/python a3_select.py [VAL_DIR]
Per policy seed, the landing-error median (cep50 of _stat10_boot.stats over the 200 episodes):
  A3   = argmin over A1 x {0.25, 0.5, 0.75}         (advisor rule, 49 E-A 5-2)
  A0S  = argmin over A0 x {0.25, 0.5, 0.75, 1}      (fairness control)
  A3sym= argmin over A1 x {0.25, 0.5, 0.75, 1}      (secondary, assembled from main-eval files)
  A0lit= argmin over A0 x {0.25, 0.5, 0.75}         (literal grid of the instruction; reported only)
Ties -> the smaller gain. Writes g_selected.json and val_table.md next to this file.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, f"{REPO}/isaac_lab")
import _stat10_boot as SB  # noqa: E402

VAL = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/yoonho_ws/isaac_verify_restore/out/a3/val")
POL, G = ("s1", "s2", "s4"), ("0.25", "0.5", "0.75", "1")


def one(name, p):
    j = json.load(open(f"{VAL}/{name}_{p}_s1000.json"))
    assert j["meta"]["seed"] == 1000 and len(j["episodes"]["landed"]) == 200, name
    r = j["episodes"]
    d = {k: np.array([[np.nan if v is None else v for v in r[k]]], float) for k in SB.FIELDS}
    d["landed"] = d["landed"].astype(bool)
    s = SB.stats(d)
    return {k: float(s[k][0]) for k in ("cep50", "cep90", "s05", "dl", "t")}


def pick(tab, label, grid):
    best = min(grid, key=lambda g: (tab[f"{label}g{g}"]["cep50"], float(g)))
    return float(best)


def main():
    tab = {p: {"L0": one("L0", p), "R": one("R", p)} | {f"{L}g{g}": one(f"{L}g{g}", p) for L in ("A0", "A1") for g in G}
           for p in POL}
    sel = {"A3": {}, "A0S": {}, "A3sym": {}, "A0lit": {}}
    for p in POL:
        sel["A3"][p] = pick(tab[p], "A1", G[:3])
        sel["A0S"][p] = pick(tab[p], "A0", G)
        sel["A3sym"][p] = pick(tab[p], "A1", G)
        sel["A0lit"][p] = pick(tab[p], "A0", G[:3])
    json.dump(sel | {"rule": "min cep50 on seed 1000 x 200, ties -> smaller gain", "val_dir": VAL, "table": tab},
              open(f"{HERE}/g_selected.json", "w"), indent=1)
    L = ["# exp_081 (A3) 검증 seed 1000 배율 선택표 (200 에피소드, 착지 오차 중앙값 m / 90 백분위 m)", "",
         "| 팔 | " + " | ".join(POL) + " |", "|---|" + "---|" * len(POL)]
    for a in ["L0", "R"] + [f"{L}g{g}" for L in ("A0", "A1") for g in G]:
        L.append(f"| {a} | " + " | ".join(f"{tab[p][a]['cep50']:.3f} / {tab[p][a]['cep90']:.3f}" for p in POL) + " |")
    L += ["", "| 선택 | " + " | ".join(POL) + " |", "|---|" + "---|" * len(POL)]
    for k in sel:
        L.append(f"| {k} | " + " | ".join(f"{sel[k][p]:g}" for p in POL) + " |")
    open(f"{HERE}/val_table.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
