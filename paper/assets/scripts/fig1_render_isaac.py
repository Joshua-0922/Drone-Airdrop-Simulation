"""Render one still of the figure-1 flight in Isaac Sim: one copy of the simulated drone/payload per chosen instant, at the
logged poses of the residual arm (no image compositing). Writes fig1_scene.png + fig1_scene.json (camera, for annotation).
usage: il.sh -p fig1_render.py OUTDIR [--headless]"""
import argparse, json, os, sys
from isaaclab.app import AppLauncher
p = argparse.ArgumentParser(); p.add_argument("out"); AppLauncher.add_app_launcher_args(p); a = p.parse_args(); a.enable_cameras = True; a.headless = True
app = AppLauncher(a).app
import numpy as np, torch
import isaaclab.sim as su
from isaaclab.sensors import Camera, CameraCfg
from isaaclab_assets import CRAZYFLIE_CFG
H = os.path.dirname(os.path.abspath(__file__)); F = np.load(f"{H}/fig1_flight.npz"); L = F["HAND"]; rel = int(F["HAND_rel"]); tgt = L[-1, 12:14]
RES = (2800, 1150)
sim = su.SimulationContext(su.SimulationCfg(dt=0.01, device="cuda:0"))
su.GroundPlaneCfg(color=(0.62, 0.66, 0.62), size=(400, 400)).func("/World/ground", su.GroundPlaneCfg(color=(0.62, 0.66, 0.62), size=(400, 400)))
c = su.DomeLightCfg(intensity=1400, color=(0.92, 0.96, 1.0)); c.func("/World/dome", c)
c = su.DistantLightCfg(intensity=2200, angle=0.8, color=(1, 0.97, 0.9)); c.func("/World/sun", c, orientation=(0.94, 0.25, -0.2, 0.0))
drones = [rel - 300, rel - 200, rel - 100, rel, rel + 60, rel + 120]; drops = list(range(rel + 25, len(L), 18))
dc = CRAZYFLIE_CFG.spawn.replace(scale=(5.4, 5.4, 5.4), rigid_props=None, articulation_props=None)
pc = su.CylinderCfg(radius=0.05, height=0.1, axis="Z", visual_material=su.PreviewSurfaceCfg(diffuse_color=(0.95, 0.35, 0.02)))
for k, i in enumerate(drones):
    i = min(i, len(L) - 1); dc.func(f"/World/d{k}", dc, translation=tuple(map(float, L[i, :3])), orientation=tuple(map(float, L[i, 3:7])))
    if i <= rel: pc.func(f"/World/c{k}", pc, translation=tuple(map(float, L[i, 7:10])))
for k, i in enumerate(drops): pc.func(f"/World/p{k}", pc, translation=tuple(map(float, L[i, 7:10])))
for r, col, z in ((0.5, (0.85, 0.1, 0.08), .004), (0.33, (1, 1, 1), .008), (0.16, (0.85, 0.1, 0.08), .012)):
    c = su.CylinderCfg(radius=r, height=0.004, axis="Z", visual_material=su.PreviewSurfaceCfg(diffuse_color=col)); c.func(f"/World/t{int(r*100)}", c, translation=(float(tgt[0]), float(tgt[1]), z))
from pxr import UsdPhysics, Usd
import omni.usd
for q in Usd.PrimRange(omni.usd.get_context().get_stage().GetPrimAtPath("/World")):   # static props only
    for api in (UsdPhysics.ArticulationRootAPI, UsdPhysics.RigidBodyAPI):
        if q.HasAPI(api): q.RemoveAPI(api)
    if q.IsA(UsdPhysics.Joint): q.SetActive(False)
d = tgt - L[rel - 300, :2]; d /= np.linalg.norm(d); n = np.array([d[1], -d[0]])        # right of the flight direction
P = lambda s, r, z: [float(v) for v in (*(tgt - s * d + r * n), z)]
eye, look = P(2.6, 12.5, 4.6), P(5.3, 0, 3.75)
cam = Camera(CameraCfg(prim_path="/World/cam", update_period=0, height=RES[1], width=RES[0], data_types=["rgb"],
      spawn=su.PinholeCameraCfg(focal_length=24.0, horizontal_aperture=26.5, clipping_range=(0.1, 500))))
sim.reset(); cam.set_world_poses_from_view(torch.tensor([eye], device="cuda:0"), torch.tensor([look], device="cuda:0"))
for _ in range(60): sim.render(); cam.update(0.01)
from PIL import Image
Image.fromarray(cam.data.output["rgb"][0, ..., :3].cpu().numpy()).save(f"{a.out}/fig1_scene.png")
json.dump(dict(K=cam.data.intrinsic_matrices[0].tolist(), pos=cam.data.pos_w[0].tolist(), quat_ros=cam.data.quat_w_ros[0].tolist(), res=RES, drones=[int(i) for i in drones], d=d.tolist(), n=n.tolist()), open(f"{a.out}/fig1_scene.json", "w"))
print("[fig1] ok", flush=True); os._exit(0)
