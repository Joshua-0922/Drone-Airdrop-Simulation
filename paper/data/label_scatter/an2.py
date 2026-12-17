from an import *
import glob
def full(files,ref=None):
    """600 (or n_pol x 600) aligned; wind direction from ref scenario file set"""
    out=[]
    for f in sorted(files):
        e=json.load(open(f))["episodes"]; o=np.argsort(e["slot"]); g=lambda k:arr(e[k])[o]
        yaw=g("scn_cruise_yaw"); sd=re.search(r"_s(\d000)",f).group(1)
        r=json.load(open(f"{D}/e0/eval/L0_s1_s{sd}.json"))["episodes"]; ro=np.argsort(r["slot"]); rg=lambda k:arr(r[k])[ro]
        assert np.allclose(yaw,rg("scn_cruise_yaw")) and np.allclose(g("scn_target_x"),rg("scn_target_x")),f
        if "pred_nom_x" in e: ax,ay=g("pred_nom_x"),g("pred_nom_y")
        else:
            vx,vy=g("release_vx"),g("release_vy"); sp=np.hypot(vx,vy); ok=np.isfinite(sp)&(sp>=.5); s=np.where(ok,sp,1)
            ux=np.where(ok,vx/s,np.cos(yaw)); uy=np.where(ok,vy/s,np.sin(yaw)); pa,pl=g("pred_nom_along"),g("pred_nom_left")
            ax,ay=pa*ux-pl*uy,pa*uy+pl*ux
        wx,wy=rg("scn_wind_x"),rg("scn_wind_y"); W=np.hypot(wx,wy); u0,u1=wx/W,wy/W
        E=g("miss_x")*u0+g("miss_y")*u1; A=ax*u0+ay*u1
        bad=~((g("landed")>.5)&np.isfinite(E)&np.isfinite(A)); E=E.copy();E[bad]=np.nan;A[bad]=np.nan
        out.append((W,E,A,float(np.hypot(g("scn_wind_x"),g("scn_wind_y")).mean())))
    n=len(out)//3
    W=np.array([x[0] for x in out]).reshape(n,600);E=np.array([x[1] for x in out]).reshape(n,600);A=np.array([x[2] for x in out]).reshape(n,600)
    return W,E,A,out[0][3]
S={k:full(G[k]) for k in ("L0 all","L0 A(s1)","L0 B(s2)","L0 C(s4)","CCIP 1.0","CCIP 1.5","CCIP 2.5","L0 B2","L0 B3","L0 B4b")}
S["NW L0"]=full(glob.glob(D+"/ee/eval/NW_L0_s*")); S["W L0"]=full(glob.glob(D+"/ee/eval/W_L0_s*"))
for k in ("NW L0","W L0"):
    W,E,A,mw=S[k]; print(k,"actual mean wind",mw,"A %.3f E %.3f M %.3f"%(np.nanmean(A),np.nanmean(E),np.nanmean(E-A)), "slope A on W",np.polyfit(np.broadcast_to(W,A.shape)[np.isfinite(A)],A[np.isfinite(A)],1))
    for p in range(3): print("   pol",p,"A %.3f E %.3f"%(np.nanmean(A[p]),np.nanmean(E[p])))
def st(x,ix):
    W,E,A,_=x; W,E,A=W[:,ix].ravel(),E[:,ix].ravel(),A[:,ix].ravel(); k=np.isfinite(E); W,E,A=W[k],E[k],A[k]; M=E-A
    s=lambda y:np.polyfit(W,y,1)[0]
    return np.array([A.mean(),-A.mean()/M.mean(),1-s(E)/s(M),s(A)])
rng=np.random.default_rng(20261217); IX=rng.integers(0,600,(4000,600)); F=np.arange(600)
B={k:np.array([st(v,i) for i in IX]) for k,v in S.items() if k not in("NW L0","W L0")}
P={k:st(S[k],F) for k in B}
print("cols: A mean, share(mean), k slope on wind, dA/dW")
for k in B: print(k," ".join("%+.3f[%+.3f,%+.3f]"%(P[k][j],*np.percentile(B[k][:,j],[2.5,97.5])) for j in range(4)))
print("paired differences vs")
for r in ("L0 B4b","CCIP 1.0","CCIP 1.5","CCIP 2.5","L0 B2"):
  for k in ("L0 all","L0 A(s1)","L0 B(s2)","L0 C(s4)","L0 B4b"):
    if k==r: continue
    d=B[k]-B[r]; print(k,"-",r," ".join("%+.3f[%+.3f,%+.3f]"%(P[k][j]-P[r][j],*np.percentile(d[:,j],[2.5,97.5])) for j in range(4)))
# how well one scalar describes e from m (along wind and 2D)
d=load(sorted(G["L0 all"])); E,M=d[:,1],d[:,3]; EL,ML=d[:,5],d[:,5]-d[:,6]
c=(E*M).sum()/(M*M).sum(); c2=(E*M+EL*ML).sum()/(M*M+ML*ML).sum()
print("along: r0",c,"corr",np.corrcoef(E,M)[0,1],"R2 ols",np.corrcoef(E,M)[0,1]**2,"rms resid",np.sqrt(np.mean((E-c*M)**2)))
print("2D scalar",c2,"rms |e|",np.sqrt(np.mean(E**2+EL**2)),"rms |e-c m|",np.sqrt(np.mean((E-c2*M)**2+(EL-c2*ML)**2)),"median |e|",np.median(np.hypot(E,EL)),"median|e-cm|",np.median(np.hypot(E-c2*M,EL-c2*ML)))
for q in (0.5,): print("median|e-m|=|a|",np.median(np.hypot(E-M,EL-ML)))
print("range m,e pct",np.percentile(M,[0,1,50,99,100]),np.percentile(E,[0,1,50,99,100]))
W=d[:,0]
for lo,hi in((0,2),(2,4),(4,9)):
    k=(W>=lo)&(W<hi); print(lo,hi,k.sum(),"M %.3f A %.3f E %.3f"%(M[k].mean(),(E-M)[k].mean(),E[k].mean()))
