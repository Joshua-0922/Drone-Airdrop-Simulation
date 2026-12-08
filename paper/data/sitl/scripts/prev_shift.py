"""SITL 이전 실행(PX4 v1.15.4) 대 이번(v1.16.2): seed 7 기반 정책 100개 같은 시나리오의 착지점 차(세계·진행 좌표)."""
import json, gzip, glob, os, sys, math
import numpy as np
def load(p):
    return json.load(gzip.open(p, "rt") if p.endswith(".gz") else open(p))
def eps(d):
    o = {}
    for f in glob.glob(os.path.join(d, "*.json")) + glob.glob(os.path.join(d, "*.json.gz")):
        r = load(f); o[r["scenario"]] = r
    return o
HERE = os.path.dirname(os.path.abspath(__file__))
PREV = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "prev_px4_1154")
NEW = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..", "runs")
for sub in ("gz_ft_data", "gzd_data"):
    a, b = eps(f"{PREV}/{sub}"), eps(f"{NEW}/{sub}")
    sc = sorted(set(a) & set(b)); W = []; H = []; hd = []
    for k in sc:
        ra, rb = a[k], b[k]
        assert abs(ra["heading_deg"] - rb["heading_deg"]) < 1e-6 and ra["wind_enu"] == rb["wind_enu"]
        da = np.subtract(ra["impact_w"][:2], ra["target_w"][:2]); db = np.subtract(rb["impact_w"][:2], rb["target_w"][:2])
        d = db - da; W.append(d)
        h = math.radians(ra["heading_deg"]); u = np.array([math.cos(h), math.sin(h)]); v = np.array([-math.sin(h), math.cos(h)])
        H.append((d @ u, d @ v)); hd.append(ra["heading_deg"])
    W, H = np.array(W), np.array(H)
    print(sub, "n", len(sc), "heading range", round(min(hd),1), round(max(hd),1),
          "world mean", W.mean(0).round(3), "heading-frame mean (along, left)", H.mean(0).round(3),
          "median err prev/new", round(np.median([a[k]["impact_err"] for k in sc]),3), round(np.median([b[k]["impact_err"] for k in sc]),3))
