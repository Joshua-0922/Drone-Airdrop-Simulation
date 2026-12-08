import re,subprocess,sys
pdf=sys.argv[1]
n=int(re.search(r"Pages:\s+(\d+)",subprocess.run(["pdfinfo",pdf],capture_output=True,text=True).stdout).group(1))
out=subprocess.run(["pdftotext","-f",str(n),"-l",str(n),"-bbox",pdf,"-"],capture_output=True,text=True).stdout
ws=[(float(a),float(b),float(c),float(d)) for a,b,c,d in re.findall(r'xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)"',out)]
pw=612
left=[w for w in ws if w[0]<pw/2]; right=[w for w in ws if w[0]>=pw/2]
def f(y): return (y-56.6)/(733-56.6)
if right:
    y=max(w[3] for w in right); frac=(1+f(y))/2
else:
    y=max(w[3] for w in left); frac=f(y)/2
print(f"pages={n} last-page col={'R' if right else 'L'} y={y:.1f} -> {n-1+frac:.3f}")
