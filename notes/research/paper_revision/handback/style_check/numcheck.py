"""수치 보존 점검: git HEAD 판과 작업본의 PDF 노출 텍스트(주석 제외, 표·그림 캡션 포함)에서
수치 토큰(부호·소수·구간 포함)과 인용 키·참조 레이블을 뽑아 비교한다.
Usage: numcheck.py HEADFILE NEWFILE"""
import re,sys
from collections import Counter
sys.path.insert(0,__file__.rsplit('/',1)[0])
from texprose import strip_comments
NUM=re.compile(r"(?<![A-Za-z_])[+\-−]?\$?[+\-−]?\d+(?:\.\d+)?(?:\s*(?:--|–)\s*\$?[+\-−]?\d+(?:\.\d+)?)?")
def norm(tok):
    t=tok.replace("$","").replace("−","-").replace("–","--")
    t=re.sub(r"\s+","",t)
    return t
def extract(path):
    t=strip_comments(open(path).read())
    cites=Counter(k.strip() for c in re.findall(r"\\cite\{([^}]*)\}",t) for k in c.split(","))
    refs=Counter(re.findall(r"\\(?:ref|eqref)\{([^}]*)\}",t))
    t2=re.sub(r"\\(cite|ref|eqref|label|includegraphics)(\[[^]]*\])?\{[^}]*\}","",t)
    t2=re.sub(r"\\(begin|end)\{[^}]*\}(\{[^}]*\})?","",t2)
    t2=re.sub(r"\\(setlength|tabcolsep|hspace|vspace)\{[^}]*\}(\{[^}]*\})?","",t2)
    t2=re.sub(r"\\begin\{tikzpicture\}.*?\\end\{tikzpicture\}","",t2,flags=re.S)
    t2=re.sub(r"\[t\]|\[[a-z]+\]","",t2)
    t2=re.sub(r"\\multicolumn\{\d+\}","",t2)
    t2=re.sub(r"\\(scriptsize|tiny|LARGE|textwidth|linewidth)","",t2)
    nums=Counter(norm(m.group(0)) for m in NUM.finditer(t2))
    return nums,cites,refs
a=extract(sys.argv[1]); b=extract(sys.argv[2])
names=["수치 토큰","인용 키","참조 레이블"]
ok=True
for n,x,y in zip(names,a,b):
    setsame=set(x)==set(y); mult=x==y
    print(f"[{n}] HEAD {sum(x.values())}개(고유 {len(x)}) / 작업본 {sum(y.values())}개(고유 {len(y)}) — 집합 {'같음' if setsame else '다름'}, 중복 포함 {'같음' if mult else '다름'}")
    if not setsame:
        ok=False
        print("   HEAD에만:",sorted(set(x)-set(y))); print("   작업본에만:",sorted(set(y)-set(x)))
    if not mult:
        d={k:(x[k],y[k]) for k in set(x)|set(y) if x[k]!=y[k]}
        print("   횟수 차이(HEAD, 작업본):",dict(sorted(d.items())))
print("판정:", "수치 집합 보존" if ok else "차이 있음 — 위 목록 확인")
