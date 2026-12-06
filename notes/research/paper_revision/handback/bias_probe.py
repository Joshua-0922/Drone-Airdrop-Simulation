import numpy as np, sys
R='/home/hoyaaa04/yoonho_ws/isaac_verify_restore/tmp/grus8'
def load(seed):
    M=[];W=[];V=[];H=[]
    for tag in 'ab':
        d=np.load(f'{R}/s{seed}/v2_s1{tag}.npz')
        ep_len,att=d['ep_len'],d['attached']; T,N=ep_len.shape
        new=np.ones((T,N),bool); new[1:]=ep_len[1:]<=ep_len[:-1]
        for n in range(N):
            st=np.flatnonzero(new[:,n]).tolist()+[T]
            for s,e in zip(st[:-1],st[1:]):
                if e<T and d['miss_n'][e,n]>d['miss_n'][s,n]:
                    a=np.flatnonzero(att[s:e,n]>0.5)
                    if len(a)==0: continue
                    r=s+a[-1]
                    M.append(d['miss'][e,n]); W.append(d['wind'][s:e,n].mean(0))
                    V.append(d['state'][r,n,2:4]); H.append(d['state'][r,n,4])
    return map(np.array,(M,W,V,H))
def med(x): return np.median(np.linalg.norm(x,axis=1))
def p90(x): return np.percentile(np.linalg.norm(x,axis=1),90)
def rot(x,v):
    u=v/np.linalg.norm(v,axis=1,keepdims=True); n=np.stack([-u[:,1],u[:,0]],1)
    return np.stack([(x*u).sum(1),(x*n).sum(1)],1)
for seed in (1,2,4):
    M,W,V,H=load(seed)
    n=len(M); rng=np.random.default_rng(0); idx=rng.permutation(n); tr,te=idx[:2*n//3],idx[2*n//3:]
    Mt,Wt=rot(M,V),rot(W,V)   # along/cross-track frame at release
    print(f'--- L0 seed {seed}: episodes {n}, release speed {np.linalg.norm(V,axis=1).mean():.2f} m/s, alt {H.mean():.2f}')
    print(f'  L0 miss: CEP50 {med(M[te]):.3f}  CEP90 {p90(M[te]):.3f}  RMS {np.sqrt((M[te]**2).sum(1).mean()):.3f}')
    b_w=M[tr].mean(0); b_t=Mt[tr].mean(0)
    print(f'  mean miss world {b_w.round(3)}  track(along,cross) {b_t.round(3)}')
    print(f'  (A) minus const (track frame):  CEP50 {med(Mt[te]-b_t):.3f}  CEP90 {p90(Mt[te]-b_t):.3f}')
    # (B) linear in true mean wind, track frame
    X=np.c_[np.ones(n),Wt]; B=np.linalg.lstsq(X[tr],Mt[tr],rcond=None)[0]
    res=Mt[te]-X[te]@B; r2=1-(res**2).sum()/((Mt[te]-Mt[te].mean(0))**2).sum()
    print(f'  (B) minus const + linear(true wind): CEP50 {med(res):.3f}  CEP90 {p90(res):.3f}  R2 {r2:.3f}  gain matrix {B[1:].round(3).tolist()}')
    # (C) linear in true wind + release velocity/alt (policy state) 
    X=np.c_[np.ones(n),Wt,np.linalg.norm(V,axis=1),H,Wt*np.linalg.norm(V,axis=1)[:,None]]; B2=np.linalg.lstsq(X[tr],Mt[tr],rcond=None)[0]
    res=Mt[te]-X[te]@B2; r2=1-(res**2).sum()/((Mt[te]-Mt[te].mean(0))**2).sum()
    print(f'  (C) + speed, alt, wind x speed:      CEP50 {med(res):.3f}  CEP90 {p90(res):.3f}  R2 {r2:.3f}')
    # low-wind subset: bias at |w|<1
    lo=np.linalg.norm(W,axis=1)<1.0
    print(f'  low wind(<1 m/s) n={lo.sum()}: mean miss track {Mt[lo].mean(0).round(3)}  CEP50 {med(M[lo]):.3f}  after const {med(Mt[lo]-Mt[lo].mean(0)):.3f}')
    # wind-bin wise
    for a,b in ((0,2),(2,4),(4,9)):
        k=(np.linalg.norm(W,axis=1)>=a)&(np.linalg.norm(W,axis=1)<b)
        kt=np.isin(np.arange(n),te)&k
        X=np.c_[np.ones(n),Wt]
        print(f'   wind {a}-{b}: n_te={kt.sum()} L0 CEP50 {med(M[kt]):.3f} | const {med(Mt[kt]-b_t):.3f} | lin-wind {med(Mt[kt]-X[kt]@B):.3f}')
