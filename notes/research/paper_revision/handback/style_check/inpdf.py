import re,sys
sys.path.insert(0,__file__.rsplit('/',1)[0])
from texprose import prose,sentences
pdftxt=open(sys.argv[1]).read()
def n(s):
    s=s.replace("−","-").replace("–","-").replace("—","-").replace("ﬁ","fi")
    return re.sub(r"\s+","",s)
P=n(pdftxt)
tot=0;miss=[]
for f,rng in [(a.split(':')[0],a.split(':')[1] if ':' in a else None) for a in sys.argv[2:]]:
    t=open(f).read()
    if rng:
        a,b=map(int,rng.split('-')); t="\n".join(t.split("\n")[a-1:b])
    for s in sentences(prose(t)):
        frags=[x for x in re.split(r"\[c\]|V-B|IV\b|\(2\)|E_sel|E_conf",s) if len(n(x))>=6]
        for fr in frags:
            tot+=1
            if n(fr) not in P: miss.append((f,fr))
print("조각",tot,"개 중 PDF에 없는 것",len(miss))
for m in miss[:30]: print(" ",m)
