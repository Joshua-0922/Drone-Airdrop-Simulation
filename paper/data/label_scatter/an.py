import json, glob, numpy as np, re
D="/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation/paper/data"
def arr(x): return np.array([np.nan if v is None else v for v in x],float)
def load(files):
    out=[]
    for f in files:
        e=json.load(open(f))["episodes"]; o=np.argsort(e["slot"]); g=lambda k:arr(e[k])[o]
        yaw=g("scn_cruise_yaw"); L=g("landed")>.5
        if "pred_nom_x" in e: ax,ay=g("pred_nom_x"),g("pred_nom_y")
        else:
            vx,vy=g("release_vx"),g("release_vy"); sp=np.hypot(vx,vy); ok=np.isfinite(sp)&(sp>=.5); s=np.where(ok,sp,1)
            ux=np.where(ok,vx/s,np.cos(yaw)); uy=np.where(ok,vy/s,np.sin(yaw)); pa,pl=g("pred_nom_along"),g("pred_nom_left")
            ax,ay=pa*ux-pl*uy,pa*uy+pl*ux
        wx,wy=g("scn_wind_x"),g("scn_wind_y"); W=np.hypot(wx,wy); u=np.array([wx,wy])/np.maximum(W,1e-9)
        ex,ey=g("miss_x"),g("miss_y"); E=ex*u[0]+ey*u[1]; A=ax*u[0]+ay*u[1]
        EL=-ex*u[1]+ey*u[0]; AL=-ax*u[1]+ay*u[0]
        ok=L&np.isfinite(E)&np.isfinite(A); scn=np.arange(200)+200*len(out) if True else 0
        sd=int(re.search(r"_s(\d000)",f).group(1)); sid=(sd//1000-6)*200+np.arange(200)
        out.append(np.stack([W,E,A,E-A,sid,EL,AL,np.hypot(ex,ey)],1)[ok])
    return np.concatenate(out)
def stats(d, P=None):
    W,E,A,M=d[:,0],d[:,1],d[:,2],d[:,3]
    sl=lambda x,y:np.polyfit(x,y,1)[0]
    r0=lambda x,y:(x*y).sum()/(x*x).sum()
    return dict(M=M.mean(),A=A.mean(),E=E.mean(),share=-A.mean()/M.mean(),ols=sl(M,E),r0=r0(M,E),iv=sl(W,E)/sl(W,M),sWM=sl(W,M),sWE=sl(W,E),sWA=sl(W,A),below=(E<M).mean(),below2=((E<M)[W>=2]).mean())
def boot(d,B=2000,seed=20261217):
    rng=np.random.default_rng(seed); ids=[np.flatnonzero(d[:,4]==k) for k in range(600)]; r=[]
    for _ in range(B):
        ix=np.concatenate([ids[k] for k in rng.integers(0,600,600)]); r.append(stats(d[ix]))
    return {k:np.percentile([x[k] for x in r],[2.5,97.5]) for k in r[0]}
G={"L0 all":glob.glob(D+"/e0/eval/L0_s*"),"L0 A(s1)":glob.glob(D+"/e0/eval/L0_s1*"),"L0 B(s2)":glob.glob(D+"/e0/eval/L0_s2*"),"L0 C(s4)":glob.glob(D+"/e0/eval/L0_s4*"),
"HAND":glob.glob(D+"/e0/eval/HAND_s*"),"A0":glob.glob(D+"/e0/eval/A0_s*"),"A1":glob.glob(D+"/e0/eval/A1_s*"),"A3":glob.glob(D+"/a3/eval/A3_s*"),"A3C":glob.glob(D+"/a3/eval/A3C_s*")}
for v in("1.0","1.5","2.5"): G["CCIP "+v]=glob.glob(f"{D}/pair/eval/SY_T2v{v}_s*")
G["hover T0"]=glob.glob(f"{D}/pair/eval/SY_T0_s*")
for b in("B2","B3","B4b"): G["L0 "+b]=glob.glob(f"{D}/abl_sc/eval/L0_{b}_*")
if __name__=="__main__":
    for n,f in G.items():
        f=sorted(f)
        try: d=load(f)
        except Exception as ex: print(n,len(f),"ERR",repr(ex)); continue
        s=stats(d); c=boot(d,1000)
        print(n,len(f),len(d),"med|e| %.3f"%np.median(d[:,7])); print("   "+"  ".join(f"{k} {s[k]:+.3f}[{c[k][0]:+.3f},{c[k][1]:+.3f}]" for k in s))
