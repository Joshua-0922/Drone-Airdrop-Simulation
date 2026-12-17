#!/usr/bin/env python3
"""Find word sequences the manuscript shares with the collected papers (and with nothing else of ours).

Usage: overlap_check.py LITERATURE_DIR FILE.tex [...]   (N=8 characters-without-spaces window x3 by default)
Spaces are ignored, because text extracted from PDFs loses them. Reports every shared run of at least MIN characters.
This is a first screen against copied wording, not a substitute for an official similarity check.
"""
import glob, os, re, sys
MIN = int(os.environ.get("MIN", "18"))


def clean(s):
    return re.sub(r"[^0-9A-Za-z가-힣]", "", s)


def tex(s):
    s = "\n".join(l for l in s.split("\n") if not l.lstrip().startswith("%"))
    s = re.sub(r"\\(cite|ref|eqref|label|input|includegraphics)(\[[^\]]*\])?\{[^}]*\}", " ", s)
    return re.sub(r"\\[a-zA-Z]+", " ", s)


papers = {os.path.basename(p)[:-4] + ("" if "raw" not in p else "(raw)"): clean(open(p, encoding="utf-8", errors="replace").read())
          for d in ("txt_kci", "txt_kci_raw", "txt_en") for p in glob.glob(os.path.join(sys.argv[1], d, "*.txt"))}
print("papers:", len(papers))
for f in sys.argv[2:]:
    t = clean(tex(open(f, encoding="utf-8").read())); i = 0; found = 0
    while i + MIN <= len(t):
        hit = [k for k, v in papers.items() if t[i:i + MIN] in v]
        if not hit:
            i += 1; continue
        n, k = max((next(m for m in range(len(t) - i, MIN - 1, -1) if t[i:i + m] in papers[h]), h) for h in hit)
        print(f"{os.path.basename(f)}: {n} chars, {k}: {t[i:i + n]}"); found += 1; i += n
    print(f, "shared runs >=", MIN, ":", found, "of", len(t), "chars")
