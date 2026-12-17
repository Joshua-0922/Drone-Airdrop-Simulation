#!/usr/bin/env python3
"""Sentence-level statistics for Korean papers extracted with `pdftotext -raw`.

Usage: corpus_stats.py OUT.json FILE.txt [FILE.txt ...]
Lengths are characters without spaces, because joining lines loses spaces.
Only complete sentences ending in "다" are counted.
"""
import json
import os
import re
import statistics
import sys

H = re.compile(r"[가-힣]")
REF = re.compile(r"^\s*(References?|REFERENCES?|참\s*고\s*문\s*헌)\s*$")
SPLIT = re.compile(r"(?<=[가-힣\]\)])\.(?![0-9a-z])")
GARBLED = set("핚롞홖젂갂읷맊핛읶짂")
STARTS = ["본논문", "본연구", "제안하는", "제안한", "제안된", "또한", "따라서", "그러나", "하지만",
          "반면", "한편", "특히", "즉", "먼저", "우선", "다음으로", "마지막으로", "첫째", "둘째",
          "여기서", "이때", "이는", "이를", "이러한", "이에", "이후", "그결과", "결과적으로", "최근",
          "기존", "예를들어", "그림", "Fig", "[Fig", "표", "Table", "[Table", "식", "그리고"]
ENDS = ["제안한다", "제안하였다", "확인하였다", "확인할수있다", "확인할수있었다", "알수있다", "수있다",
        "다음과같다", "보였다", "보인다", "보여준다", "나타내었다", "나타낸다", "나타났다", "사용하였다",
        "사용한다", "수행하였다", "설계하였다", "구성된다", "구성하였다", "정의한다", "정의된다",
        "정의하였다", "의미한다", "필요하다", "시사한다", "판단된다", "예정이다", "때문이다", "것이다",
        "위함이다"]
EXPR = ["본논문", "본연구", "제안하는", "제안한", "제안된", "기법", "통해", "위해", "기반", "활용",
        "이용", "수행", "적용", "설계", "구성", "성능", "향상", "개선", "감소", "우수", "효과적",
        "검증", "입증", "확인", "분석", "평가", "비교", "대비", "각각", "경우", "때문", "위함",
        "따라서", "또한", "그러나", "하지만", "반면", "특히", "이는", "이를", "이러한", "여기서",
        "의미한다", "나타낸", "나타내", "정의"]


def ns(s):
    return re.sub(r"\s+", "", s)


def ratio(s):
    t = ns(s)
    return len(H.findall(t)) / len(t) if t else 0.0


def sentences(text):
    lines = text.split("\n")
    cut = [i for i, l in enumerate(lines) if REF.match(l) and i > len(lines) * 0.4]
    if cut:
        lines = lines[:cut[0]]
    blocks, cur = [], []
    for l in lines:
        s = l.strip()
        ok = s and (ratio(s) >= 0.35 or re.search(r"[가-힣].*\.$", s)) and (len(ns(s)) >= 6 or s.endswith("."))
        if re.match(r"^\[?(Fig|Table)\b.*[A-Za-z]{3}", s) and ratio(s) < 0.2:
            ok = False
        if re.match(r"^(\d+(\.\d+)*\.?|[ⅠⅡⅢⅣⅤⅥ]\.?)\s", s) and not s.endswith(".") and len(ns(s)) < 30:
            ok = False  # section heading
        if ok:
            cur.append(s)
        elif cur:
            blocks.append("".join(cur))
            cur = []
    if cur:
        blocks.append("".join(cur))
    out, closed = [], True
    for b in blocks:
        parts = SPLIT.split(b)
        ended = b.rstrip().endswith(".")
        for i, p in enumerate(parts):
            if (i == len(parts) - 1 and not ended) or (i == 0 and not closed):
                continue
            p = re.sub(r"^(\[[\d,\-~– ]+\])+", "", p.strip())
            core = re.sub(r"(\s*(\[[^\]]{1,40}\]|\([^)]{1,60}\)))+$", "", p).strip(" \"'”’:")
            t = ns(core)
            if 8 <= len(t) <= 400 and t.endswith("다") and ratio(core) >= 0.5 and not (set(t) & GARBLED):
                out.append(core)
        closed = ended
    seen, uniq = set(), []
    for s in out:
        if ns(s) not in seen:
            seen.add(ns(s))
            uniq.append(s)
    return uniq


def jong(c):
    k = ord(c) - 0xAC00
    return k % 28 if 0 <= k < 11172 else -1


def ending(s):
    t = ns(s)
    if t.endswith(("있다", "없다")):
        return "있다/없다"
    for k in ("하였다", "했다", "되었다", "됐다"):
        if t.endswith(k):
            return k
    if jong(t[-2]) == 20:
        return "기타 과거"
    for k in ("이다", "한다", "된다"):
        if t.endswith(k):
            return k
    if jong(t[-2]) == 4 or t.endswith("는다"):
        return "기타 현재"
    return "형용사 등"


def analyse(path):
    ss = sentences(open(path, encoding="utf-8", errors="replace").read())
    n = len(ss)
    r = {"key": os.path.basename(path)[:-4], "n": n}
    if not n:
        return r
    L = sorted(len(ns(s)) for s in ss)
    body = ns("".join(ss))
    r.update(median=statistics.median(L), mean=round(statistics.mean(L), 1), p10=L[n // 10], p90=L[n * 9 // 10],
             le30=round(sum(x <= 30 for x in L) / n, 3), ge80=round(sum(x >= 80 for x in L) / n, 3))
    r["ending"], r["start"], r["endphrase"] = {}, {}, {}
    for s in ss:
        e = ending(s)
        r["ending"][e] = r["ending"].get(e, 0) + 1
        t = ns(s)
        for table, keys, test in (("start", STARTS, t.startswith), ("endphrase", ENDS, t.endswith)):
            hit = next((k for k in keys if test(k)), None)
            if hit:
                r[table][hit] = r[table].get(hit, 0) + 1
    r["expr"] = {k: round(body.count(k) * 100 / n, 1) for k in EXPR}
    r["paren"] = round(sum("(" in s for s in ss) / n, 3)
    r["comma"] = round(sum(s.count(",") for s in ss) / n, 2)
    r["bonnonmun"] = round(sum("본논문" in ns(s) or "본연구" in ns(s) for s in ss) / n, 3)
    return r


def main():
    if len(sys.argv) < 3 or not sys.argv[1].endswith(".json"):
        sys.exit("usage: corpus_stats.py OUT.json FILE.txt [...]  (the first argument is overwritten)")
    res = [analyse(p) for p in sys.argv[2:]]
    json.dump(res, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in res:
        if r["n"]:
            e, n = r["ending"], r["n"]
            past = sum(e.get(k, 0) for k in ("하였다", "했다", "되었다", "됐다", "기타 과거")) / n
            print(f"{r['key'][:34]:34s} n={n:3d} med={r['median']:5.1f} p90={r['p90']:3d} le30={r['le30']:.2f} "
                  f"ge80={r['ge80']:.2f} past={past:.2f} hayeotda={e.get('하였다', 0) / n:.2f} haetda={e.get('했다', 0) / n:.2f} "
                  f"paren={r['paren']:.2f} bon={r['bonnonmun']:.2f}")


if __name__ == "__main__":
    main()
