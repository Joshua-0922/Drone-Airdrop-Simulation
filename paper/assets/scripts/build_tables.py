"""Copy the tables/algorithm of the current manuscript into paper/assets/tables (manuscript files are only read), apply the edits the
outline decided (tables 5 and B8), and build preview.pdf plus figure 3. usage: python3 build_tables.py"""
import os, re, subprocess, shutil
H = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(H); P = os.path.dirname(A); T = f"{A}/tables"; SRC = {}
for f in sorted(os.listdir(f"{P}/sections")):
    if f.endswith(".tex") and f != "appendix_supplement.tex": SRC[f] = open(f"{P}/sections/{f}").read()
def env(label):
    for f, s in SRC.items():
        for m in re.finditer(r"\\begin\{(table\*?|algbox|figure\*?)\}.*?\\end\{\1\}", s, re.S):
            if "\\label{%s}" % label in m[0]: return f, m[0]
    raise KeyError(label)
def cut(x, *rows):
    L = x.split("\n"); n = len(L); L = [l for l in L if not any(l.startswith(r) for r in rows)]; assert n - len(L) == len(rows), rows; return "\n".join(L)
PLAN = [("table1_sim", "tab:sim"), ("table2_policy", "tab:policy"), ("table3_main", "tab:main"), ("table4_rules", "tab:rules"), ("table5_ablation", "tab:ablation"), ("table6_variants", "tab:variants"), ("table7_sitl", "tab:sitl"), ("algorithm1", "alg:rmr"),
        ("tableB1_hyper", "tab:hyper"), ("tableB2_simsrc", "tab:simsrc"), ("tableB3_label", "tab:label"), ("tableB4_decomp", "tab:decomp"), ("tableB5_cross", "tab:cross"), ("tableB6_extcond", "tab:extcond"), ("tableB7_altmatch", "tab:altmatch")]
def body(x): return "\n".join(l for l in x.split("\n") if not l.lstrip().startswith("%"))
os.makedirs(T, exist_ok=True); names = []
for n, lab in PLAN:
    f, x = env(lab); x = body(x); note = "unchanged copy"
    if n == "table5_ablation":
        a = "\\multicolumn{5}{@{}l}{\\textit{학습에 쓴 착지 기록 수}} \\\\"; assert a in x
        lab3 = env("tab:label")[1]
        row = next(l for l in lab3.split("\n") if l.startswith("예측기의 오차 &")); c = [q.strip().rstrip("\\").strip() for q in row.split("&")]; assert c[1] == "0.335"
        x = x.replace(a, "\\multicolumn{5}{@{}l}{\\textit{잔차의 정답}} \\\\\n예측기의 오차 & 0.335 & @P90@ & %s & %s \\\\\n" % (c[2], c[3]) + a); note = "row of the predictor-error label added (tab:label, a3/xprime_table.md)"
        x = x.replace("@P90@", "0.700")   # 90th percentile: a3/xprime_table.md
    open(f"{T}/{n}.tex", "w").write(f"% source: paper/sections/{f} ({lab}); {note}\n{x}\n"); names.append(n)
# B8: exp_089, every cell read from agg_abl_fix.md
rows = {}; wind = "옆바람(왼쪽)"; arm = None
for l in open(f"{P}/data/abl_fix/agg_abl_fix.md"):
    q = [c.strip() for c in l.strip().strip("|").split("|")]
    if len(q) == 9 and q[2] == "전체": rows[("옆바람(왼쪽)", q[0], q[1])] = q[4]
    elif len(q) == 9 and q[2] in ("A", "B", "C", "세 정책"): rows[(q[0], q[1], q[2])] = q[4]
WN = {"옆바람(왼쪽)": "왼쪽으로 부는 옆바람", "옆바람(오른쪽)": "오른쪽으로 부는 옆바람"}; W = [w for w in dict.fromkeys(k[0] for k in rows)]; ar = list(dict.fromkeys(k[1] for k in rows)); NM = {"전체(제안)": "제안", "정답: 예측기의 오차": "정답을 예측기의 오차로"}
L = []
for w in W:
    L.append("\\multicolumn{5}{@{}l}{\\textit{%s}} \\\\" % WN.get(w, w))
    for a in ar:
        if (w, a, "A") in rows: L.append(NM.get(a, a) + " & " + " & ".join(rows[(w, a, p)] for p in ("A", "B", "C", "세 정책")) + " \\\\")
open(f"{T}/tableB8_fixed.tex", "w").write("% source: paper/data/abl_fix/agg_abl_fix.md (exp_089)\n\\begin{table}[t]\n\\caption{\\textnormal{조건을 고정한 반복 낙하의 착지 오차 중앙값 [m]. 평균풍 5\\,m/s, 목표 거리 20\\,m, 정책마다 200회. 방향은 비행 방향을 기준으로 한 평균풍의 방향이다. 돌풍, 낙하 지연, 센서 잡음은 비행마다 바뀐다. 그림 8은 이 가운데 정책 A, 왼쪽으로 부는 옆바람이다}}\n\\label{tab:fixed}\n\\centering\n\\scriptsize\n\\setlength{\\tabcolsep}{4pt}\n\\begin{tabular}{@{}lcccc@{}}\n\\toprule\n & 정책 A & 정책 B & 정책 C & 세 정책 \\\\\n\\midrule\n" + "\n".join(L) + "\n\\bottomrule\n\\end{tabular}\n\\end{table}\n"); names.append("tableB8_fixed")
# preview + figure 3
pre = open(f"{P}/main.tex").read(); pre = pre[pre.index("\\documentclass"):pre.index("\\title{")]
B = f"{os.environ['BUILD']}"; os.makedirs(B, exist_ok=True)
lt = lambda n, s: (open(f"{B}/{n}.tex", "w").write(s), [subprocess.run(["pdflatex", "-interaction=nonstopmode", f"{n}.tex"], cwd=B, stdout=subprocess.DEVNULL, env={**os.environ, "TEXINPUTS": f".:{P}:"}) for _ in range(2)])
doc = pre + "\\begin{document}\n" + "\n".join("\\input{%s/%s}" % (T, n) for n in names) + "\n\\clearpage\\end{document}"
lt("preview", doc); shutil.copy(f"{B}/preview.pdf", f"{A}/preview_tables.pdf")
f3 = env("fig:method")[1]; tik = re.search(r"\\begin\{tikzpicture\}.*?\\end\{tikzpicture\}", f3, re.S)[0]; tik = tik.replace("예측기(식~\\ref{eq:predictor})", "예측기"); assert "\\ref" not in tik
lt("fig3", "\\documentclass{article}\n\\usepackage{kotex,times,amsmath,amssymb,tikz}\n\\usetikzlibrary{arrows.meta,positioning,calc,decorations.pathreplacing}\n\\newsavebox\\bx\n\\begin{document}\n\\sbox\\bx{" + tik + "}\n\\pdfpagewidth=\\dimexpr\\wd\\bx+6pt\\pdfpageheight=\\dimexpr\\ht\\bx+\\dp\\bx+6pt\n\\pdfhorigin=0pt\\pdfvorigin=0pt\\hoffset=0pt\\voffset=0pt\n\\shipout\\vbox{\\kern3pt\\hbox{\\kern3pt\\usebox\\bx}}\n\\end{document}")
shutil.copy(f"{B}/fig3.pdf", f"{A}/figures/fig3_method.pdf"); open(f"{A}/figures/fig3_method.tex", "w").write("% source: paper/sections/04_method.tex (fig:method)\n" + tik + "\n")
subprocess.run(["pdftoppm", "-r", "300", "-png", "-singlefile", f"{B}/fig3.pdf", f"{A}/figures/fig3_method"])
log = open(f"{B}/preview.log", errors="replace").read(); print([l for l in log.split("\n") if l.startswith("!") or "Output written" in l])
