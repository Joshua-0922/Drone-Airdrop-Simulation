"""Turn a section .tex into plain prose (what appears in the PDF), for sentence stats and number checks.
Usage: texprose.py FILE [--keep-floats] [--range START END]  (line range, 1-based, inclusive, applied before stripping)"""
import re,sys
def strip_comments(t):
    out=[]
    for line in t.split("\n"):
        if re.match(r"^\s*%",line): continue
        line=re.sub(r"(?<!\\)%.*$","",line)
        out.append(line)
    return "\n".join(out)
def prose(t, keep_floats=False):
    t=strip_comments(t)
    if not keep_floats:
        t=re.sub(r"\\begin\{(figure\*?|table\*?|algbox)\}.*?\\end\{\1\}","",t,flags=re.S)
    import os
    labs=dict(re.findall(r"\\newlabel\{([^}]*)\}\{\{([^}]*)\}",open(os.environ.get("AUX","build/main.aux")).read()))
    cites={}
    try:
        for i,k in enumerate(re.findall(r"\\bibitem\{([^}]*)\}",open(os.environ.get("BBL","build/main.bbl")).read()),1): cites[k]=str(i)
    except Exception: pass
    t=re.sub(r"\\cite\{([^}]*)\}",lambda m:"["+", ".join(cites.get(k.strip(),"?") for k in m.group(1).split(","))+"]",t)
    t=re.sub(r"\\eqref\{([^}]*)\}",lambda m:"("+labs.get(m.group(1),"?")+")",t)
    t=re.sub(r"\\ref\{([^}]*)\}",lambda m:labs.get(m.group(1),"?"),t)
    t=re.sub(r"\\eqref\{[^}]*\}","(2)",t)
    t=re.sub(r"\\ref\{sec:[^}]*\}","V-B",t)
    t=re.sub(r"\\ref\{(tab|fig):[^}]*\}","IV",t)
    t=re.sub(r"\\label\{[^}]*\}","",t)
    t=re.sub(r"\\(sub)?section\{[^}]*\}","",t)
    t=re.sub(r"\\begin\{abstract\}|\\end\{abstract\}|\\begin\{itemize\}|\\end\{itemize\}","",t)
    t=t.replace("\\item","\n\n")
    t=t.replace("\\Esel","E_sel").replace("\\Econf","E_conf").replace("\\Lz","기반 정책")
    t=t.replace("\\,"," ").replace("\\%","%").replace("--","–").replace("~"," ")
    t=re.sub(r"\\textbf\{([^}]*)\}",r"\1",t)
    t=re.sub(r"\\emph\{([^}]*)\}",r"\1",t)
    t=re.sub(r"\\textit\{([^}]*)\}",r"\1",t)
    t=t.replace("$","")
    t=re.sub(r"\\(pm)"," ± ",t)
    t=re.sub(r"\\[a-zA-Z]+\*?","",t)
    t=t.replace("{","").replace("}","")
    t=re.sub(r"[ \t]+"," ",t)
    return t
def sentences(p):
    # paragraphs separated by blank lines; within paragraph newline = space
    paras=[re.sub(r"\s*\n\s*"," ",x).strip() for x in re.split(r"\n\s*\n",p)]
    sents=[]
    for para in paras:
        if not para: continue
        parts=re.split(r"(?<![0-9A-Za-z])\.(?=\s|$)|(?<=[0-9])\.(?=\s+[가-힣A-Z(])(?<=다\.)",para)
        for s in parts:
            s=s.strip()
            if len(s)>=4: sents.append(s+".")
    return sents
if __name__=="__main__":
    args=sys.argv[1:]
    f=args[0]; t=open(f).read() if f!="-" else sys.stdin.read()
    if "--range" in args:
        i=args.index("--range"); a,b=int(args[i+1]),int(args[i+2])
        t="\n".join(t.split("\n")[a-1:b])
    p=prose(t,"--keep-floats" in args)
    ss=sentences(p)
    if "--list" in args:
        for s in ss: print(len(s),"|",s)
    L=[len(s) for s in ss]
    if L:
        import statistics
        print(f"N={len(L)} mean={statistics.mean(L):.1f} median={statistics.median(L):.0f} max={max(L)} >120={sum(l>120 for l in L)} >150={sum(l>150 for l in L)} >250={sum(l>250 for l in L)}")
