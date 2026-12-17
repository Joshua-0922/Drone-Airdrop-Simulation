"""Extract the visual mesh of the simulated airframe (cf2x.usd, scale 5.4 as in the env) -> fig1_mesh.npz (verts, tris, 1 = propeller)."""
import os, sys
from isaaclab.app import AppLauncher
app = AppLauncher(headless=True).app
import numpy as np
from pxr import Usd, UsdGeom, UsdShade, Gf
from isaaclab_assets import CRAZYFLIE_CFG
st = Usd.Stage.Open(CRAZYFLIE_CFG.spawn.usd_path); xc = UsdGeom.XformCache(); root = xc.GetLocalToWorldTransform(st.GetDefaultPrim()).GetInverse()
V, T, C, n = [], [], [], 0
for q in Usd.PrimRange(st.GetDefaultPrim(), Usd.TraverseInstanceProxies()):
    if not q.IsA(UsdGeom.Gprim) or UsdGeom.Imageable(q).ComputeVisibility() == "invisible" or UsdGeom.Imageable(q).ComputePurpose() == "guide": continue
    mat = UsdShade.MaterialBindingAPI(q).ComputeBoundMaterial()[0]; col = None; info = ""
    if mat:
        for s in Usd.PrimRange(mat.GetPrim()):
            for i in UsdShade.Shader(s).GetInputs() if s.IsA(UsdShade.Shader) else []:
                if i.GetBaseName() in ("diffuse_color_constant", "diffuseColor", "diffuse_reflection_color", "diffuse_tint") and i.Get() is not None: col = list(i.Get()); info = i.GetBaseName()
    print("[mesh]", q.GetPath(), q.GetTypeName(), mat.GetPath() if mat else None, info, col, flush=True)
    if not q.IsA(UsdGeom.Mesh): continue
    m = UsdGeom.Mesh(q); M = np.array(xc.GetLocalToWorldTransform(q) * root); p = np.array(m.GetPointsAttr().Get(), float); p = (np.c_[p, np.ones(len(p))] @ M)[:, :3]
    fc = np.array(m.GetFaceVertexCountsAttr().Get()); fi = np.array(m.GetFaceVertexIndicesAttr().Get()); k = 0; t = []
    for c in fc:
        for j in range(1, c - 1): t.append((fi[k], fi[k + j], fi[k + j + 1]))
        k += c
    V.append(p); T.append(np.array(t) + n); C.append(np.full(len(t), q.GetParent().GetName().endswith("_prop"), int)); n += len(p)
V = np.concatenate(V) * UsdGeom.GetStageMetersPerUnit(st); print("[mesh] size m", np.ptp(V, 0), "tris", sum(map(len, T)), flush=True)
np.savez_compressed(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fig1_mesh.npz"), v=V * 5.4, t=np.concatenate(T), c=np.concatenate(C)); os._exit(0)
