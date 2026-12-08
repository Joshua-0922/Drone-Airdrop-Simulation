import re,subprocess,sys,html
pdf=sys.argv[1]
out=subprocess.run(["pdftotext","-bbox",pdf,"-"],capture_output=True,text=True).stdout
pages=out.split("<page ")[1:]
heads=["서론","관련","문제","방법","실험","고찰","한계","결론","재현성","부록","References","참고문헌"]
res=[]
for pi,pg in enumerate(pages,1):
    ws=re.findall(r'xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)<',pg)
    for i,(a,b,c,d,w) in enumerate(ws):
        w=html.unescape(w)
        # section heading: roman numeral followed by '.' then heading word
        if re.fullmatch(r"[IVX]+\.",w) and i+1<len(ws):
            nxt=html.unescape(ws[i+1][4])
            col=0 if float(a)<306 else 1
            pos=pi-1+col*0.5+0.5*(float(b)-56.6)/(733-56.6)
            res.append((w+nxt,round(pos,3)))
        if re.fullmatch(r"[A-H]\.",w) and i+1<len(ws) and float(a)%306<70:
            nxt=html.unescape(ws[i+1][4])
            col=0 if float(a)<306 else 1
            pos=pi-1+col*0.5+0.5*(float(b)-56.6)/(733-56.6)
            res.append(("  "+w+nxt,round(pos,3)))
for r in res: print(*r)
