"""Figure 1. (a) the logged simulation flight (fig1_flight.npz, residual arm) drawn with the simulated airframe mesh (MAG x size) and
logged attitudes, ray-traced with warp (Isaac Sim's own renderer does not start on this machine's driver); (b) schematic.
usage: ~/yoonho_ws/env_isaaclab/bin/python fig1_make.py"""
import os
import numpy as np, warp as wp
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import ConnectionPatch, Rectangle
H = os.path.dirname(os.path.abspath(__file__)); F = np.load(f"{H}/fig1_flight.npz"); M = np.load(f"{H}/fig1_mesh.npz")
L = F["HAND"]; rel = int(F["HAND_rel"]); tgt = L[-1, 12:14].astype(float); wind = F["wind"]  # episode mean wind; MAG: airframe and payload drawn larger than life, stated in the caption
MAG = 2.0
d = tgt - L[rel - 200, :2]; d /= np.linalg.norm(d); n = np.array([d[1], -d[0]])
P = lambda s, r, z: np.array([*(tgt + s * d + r * n), z])
def rot(q):
    w, x, y, z = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
V, T, C, k = [], [], [], 0
def add(v, t, c):
    global k
    V.append(v); T.append(t + k); C.append(np.broadcast_to(c, (len(t), 3))); k += len(v)
def box(p, r=0.05 * MAG, h=0.1 * MAG, N=28):   # payload cylinder
    a = np.linspace(0, 2*np.pi, N, endpoint=False); ring = np.c_[r*np.cos(a), r*np.sin(a)]
    v = np.r_[np.c_[ring, np.full(N, -h/2)], np.c_[ring, np.full(N, h/2)], [[0, 0, -h/2], [0, 0, h/2]]] + p; j = (np.arange(N)+1) % N; i = np.arange(N)
    add(v, np.r_[np.c_[i, j, i+N], np.c_[j, j+N, i+N], np.c_[j, i, i*0+2*N], np.c_[i+N, j+N, i*0+2*N+1]], (0.95, 0.35, 0.03))
IDX = [rel - 255, rel - 170, rel - 85, rel, rel + 80]; DROP = [i for i in range(rel + 30, len(L) - 1, 17)]
for i in IDX:
    add(MAG * M["v"] @ rot(L[i, 3:7]).T + L[i, :3], M["t"], np.where(M["c"][:, None] > 0, [0.30, 0.34, 0.40], [0.13, 0.15, 0.19]))
    if i <= rel: box(L[i, :3] + MAG * (L[i, 7:10] - L[i, :3]))
for i in DROP + [len(L) - 1]: box(L[i, 7:10] if i < len(L) - 1 else [*L[-1, 7:9], 0.05 * MAG])
wp.init(); dev = "cuda:0"
mesh = wp.Mesh(wp.array(np.concatenate(V).astype(np.float32), dtype=wp.vec3, device=dev), wp.array(np.concatenate(T).astype(np.int32).ravel(), dtype=int, device=dev))
col = wp.array(np.concatenate(C).astype(np.float32), dtype=wp.vec3, device=dev)
@wp.kernel
def shade(m: wp.uint64, col: wp.array(dtype=wp.vec3), o: wp.vec3, dirs: wp.array(dtype=wp.vec3), sun: wp.vec3, tg: wp.vec3, out: wp.array(dtype=wp.vec3)):
    i = wp.tid(); r = dirs[i]; q = wp.mesh_query_ray(m, o, r, 1.0e4); g = 1.0e9
    if r[2] < -1.0e-5: g = -o[2] / r[2]
    sky = wp.lerp(wp.vec3(0.97, 0.98, 0.99), wp.vec3(0.80, 0.88, 0.96), wp.clamp(r[2] * 3.0, 0.0, 1.0))
    if not q.result and g > 1.0e8: out[i] = sky; return
    n = wp.vec3(0.0, 0.0, 1.0); c = wp.vec3(0.80, 0.83, 0.78); t = g
    if q.result and q.t < g:
        t = q.t; n = q.normal; c = col[q.face]
        if wp.dot(n, r) > 0.0: n = -n
    p = o + r * t
    if not (q.result and q.t < g):
        rr = wp.length(p - tg)
        if rr < 0.5: c = wp.vec3(0.85, 0.12, 0.10)
        if rr < 0.33: c = wp.vec3(0.97, 0.97, 0.97)
        if rr < 0.16: c = wp.vec3(0.85, 0.12, 0.10)
    s = wp.rand_init(7, i); lit = 0.0; ao = 0.0; b = p + n * 1.0e-3
    for j in range(12):
        l = wp.normalize(sun + wp.sample_unit_sphere_surface(s) * 0.02)
        if not wp.mesh_query_ray(m, b, l, 100.0).result: lit += wp.max(wp.dot(n, l), 0.0) / 12.0
        h = wp.normalize(n + wp.sample_unit_sphere_surface(s))
        if not wp.mesh_query_ray(m, b, h, 3.0).result: ao += 1.0 / 12.0
    e = 0.45 * ao + 0.75 * lit; res = wp.vec3(c[0] * e, c[1] * e, c[2] * e)
    out[i] = wp.lerp(res, wp.vec3(0.97, 0.98, 0.99), wp.clamp((t - 22.0) / 60.0, 0.0, 1.0))
WA, WB, HH = 4.95, 2.1, 2.85; PX = 450; W, Hh = int(WA * PX), int(HH * PX); SS = 2
eye, look = P(-3.0, 15.8, 5.2), P(-4.6, 0, 4.25); fw = look - eye; fw /= np.linalg.norm(fw); rt = np.cross(fw, [0, 0, 1]); rt /= np.linalg.norm(rt); up = np.cross(rt, fw); f = 0.90 * W
x, y = np.meshgrid((np.arange(W * SS) + .5) / SS - W / 2, Hh / 2 - (np.arange(Hh * SS) + .5) / SS)
D = fw + (x[..., None] * rt + y[..., None] * up) / f; D /= np.linalg.norm(D, axis=-1, keepdims=True)
out = wp.zeros(x.size, dtype=wp.vec3, device=dev)
wp.launch(shade, x.size, [mesh.id, col, wp.vec3(*eye), wp.array(D.reshape(-1, 3).astype(np.float32), dtype=wp.vec3, device=dev), wp.normalize(wp.vec3(*(0.35 * n - 0.3 * d), 1.0)), wp.vec3(*tgt, 0.0)], [out], device=dev)
img = np.clip(out.numpy().reshape(Hh, SS, W, SS, 3).mean((1, 3)), 0, 1)
def pj(p): p = np.atleast_2d(p) - eye; z = p @ fw; return np.c_[W / 2 + f * (p @ rt) / z, Hh / 2 - f * (p @ up) / z]
plt.rcParams.update({"font.family": "Noto Sans CJK JP", "axes.unicode_minus": False, "font.size": 7.5})
fig = plt.figure(figsize=(WA + WB + 0.11, HH)); tw = WA + WB + 0.11
a = fig.add_axes([0, 0, WA / tw, 1]); b = fig.add_axes([(WA + 0.11) / tw, 0, WB / tw, 1])
a.imshow(img); a.set(xlim=(0, W), ylim=(Hh, 0)); a.set_xticks([]); a.set_yticks([])
e = min(rel + 130, len(L) - 1)
a.plot(*pj(L[rel - 330:e, :3]).T, color="#2a78d6", lw=1.1, ls=(0, (5, 2)), zorder=1.5); a.plot(*pj(L[rel:, 7:10]).T, color="#e8590c", lw=1.3, ls=(0, (1.2, 1.2)))
lab = lambda p, s, dx, dy, **kw: a.annotate(s, pj(p)[0], xytext=(dx, dy), textcoords="offset points", ha="center", va="center", fontsize=7.5, arrowprops=dict(arrowstyle="-", lw=0.6, color="#444", shrinkB=7), **kw)
lab(L[IDX[2], :3], "멈추지 않고 접근", 0, 22); lab(L[rel, :3], "낙하", 0, 22); lab(L[DROP[2], 7:10], "페이로드", -26, -4); lab([*tgt, 0], "목표 지점", -50, 2)
w0 = P(-7.2, 0, 1.9); u = np.array([*wind, 0]) / np.linalg.norm(wind); q = pj([w0, w0 + 2.2 * u])
a.annotate("", q[1], q[0], arrowprops=dict(arrowstyle="-|>", lw=2, color="#0b7285", mutation_scale=12)); a.text(*(q.mean(0) + [0, 62]), f"평균풍 {np.linalg.norm(wind):.1f} m/s", color="#0b7285", ha="center", fontsize=7.5)
c = pj(np.array([[*tgt, 0]]))[0]; bw, bh = 175, 80; a.add_patch(Rectangle((c[0] - bw, c[1] - bh), 2 * bw, 2 * bh, fill=False, ec="#333", lw=0.9))
a.text(0.012, 0.985, "(a) 시뮬레이션 비행", transform=a.transAxes, va="top", fontsize=8, weight="bold")
b.set(xlim=(-1.0, 1.0), ylim=(0, 2.34)); b.set_xticks([]); b.set_yticks([]); b.text(0.03, 0.975, "(b) 잔차의 개념", transform=b.transAxes, va="top", fontsize=8, weight="bold")
def row(y, x0, name, ex):
    b.text(-0.95, y + 0.46, name, fontsize=7.5, weight="bold"); b.plot([-0.9, 0.9], [y, y], color="#aaa", lw=0.8, zorder=0); b.plot([0, 0], [y - 0.07, y + 0.07], color="#c92a2a", lw=0); b.plot(0, y, "*", ms=11, color="#ffd400", mec="k", mew=0.6, zorder=2)
    b.annotate("", (x0 + 0.6, y + 0.19), (x0, y + 0.19), arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#0b7285")); b.text(x0 + 0.3, y + 0.235, "바람에 밀림", ha="center", fontsize=6.5, color="#0b7285")
    b.plot(x0, y, "o", ms=6.5, mfc="w", mec="#2a78d6", mew=1.4, zorder=3 if x0 else 1.9); b.plot(x0 + 0.6, y, "o", ms=5.5, color="#e8590c", mec="k", mew=0.5, zorder=3)
row(1.52, 0.0, "잔차 없음", 0.6); row(0.58, -0.6, "잔차 있음", 0)
b.annotate("", (0.6, 1.37), (0, 1.37), arrowprops=dict(arrowstyle="<->", lw=1.1, color="#c92a2a", shrinkA=0, shrinkB=0)); b.text(0.3, 1.31, "남은 착지 오차\n(잔차의 정답)", ha="center", va="top", fontsize=6.5, color="#c92a2a", linespacing=1.1)
b.annotate("", (0.0, 0.43), (-0.6, 0.43), arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#2a78d6", shrinkA=0, shrinkB=0)); b.text(-0.3, 0.38, "예측 착지점에 더한 잔차", ha="center", va="top", fontsize=6.5, color="#2a78d6")
for x0, mk in ((-0.9, dict(marker="o", ms=5, mfc="w", mec="#2a78d6", mew=1.2)), (-0.27, dict(marker="o", ms=4.5, color="#e8590c", mec="k", mew=0.5)), (0.36, dict(marker="*", ms=8, color="#ffd400", mec="k", mew=0.5))):
    b.plot(x0, 0.1, **mk); b.text(x0 + 0.07, 0.1, {-0.9: "예측 착지점", -0.27: "실제 착지점", 0.36: "목표 지점"}[x0], va="center", fontsize=6)
for sy, by in ((-bh, 2.34), (bh, 0)): fig.add_artist(ConnectionPatch((c[0] + bw, c[1] + sy), (-1, by), "data", "data", axesA=a, axesB=b, lw=0.6, color="#333", ls="--"))
fig.savefig(f"{H}/../figures/fig1_overview.png", dpi=400); print("ok", pj(L[IDX, :3]).round(), c.round(), W, Hh)
