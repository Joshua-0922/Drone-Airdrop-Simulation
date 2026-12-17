import numpy as np
R="/home/hoyaaa04/yoonho_ws/isaac_verify_restore/tmp"
def rows(files):
    o=[]
    for f in files:
        d=np.load(f); att,el,miss,mn,w,dr=d["attached"]>.5,d["ep_len"],d["miss"],d["miss_n"],d["wind"],d["drift"]; T,N=el.shape
        new=np.ones((T,N),bool); new[1:]=el[1:]<=el[:-1]
        for n in range(N):
            st=np.flatnonzero(new[:,n]).tolist()+[T]
            for s,e in zip(st[:-1],st[1:]):
                if e<T and mn[e,n]>mn[s,n]:
                    a=np.flatnonzero(att[s:e,n])
                    if len(a): r=s+a[-1]; o.append(np.r_[miss[e,n],w[s:r+1,n].mean(0),dr[r,n],w[r,n]])
    return np.array(o)
rng=np.random.default_rng(0)
def st(x):
    M,W,D,Wr=x[:,:2],x[:,2:4],x[:,4:6],x[:,6:]
    u=W/np.linalg.norm(W,axis=1,keepdims=True); k=1-np.polyfit(W.ravel(),M.ravel(),1)[0]/np.polyfit(Wr.ravel(),D.ravel(),1)[0]
    d=(D*u).sum(1).mean(); m=(M*u).sum(1).mean(); return np.array([k,d,m,d-m,(d-m)/d])
for n,p in [("A(s1)","grus8/s1/v2_s1"),("B(s2)","grus8/s2/v2_s1"),("C(s4)","grus8/s4/v2_s1")]+[(v,f"var10/{v}/dump_") for v in "C0_s1 B4b_s1 C05_s2 C15_s1 B4a_s1 B1_s1 B2_s1 B3_s1".split()]:
    x=rows([f"{R}/{p}{h}.npz" for h in "ab"]); s=st(x); b=np.array([st(x[rng.integers(0,len(x),len(x))]) for _ in range(500)]); q=np.percentile(b,[2.5,97.5],0)
    print(n,len(x)," ".join(f"{a}={s[i]:+.3f}[{q[0,i]:+.3f},{q[1,i]:+.3f}]" for i,a in enumerate(("k","drift","miss","gap","gap/drift"))))
