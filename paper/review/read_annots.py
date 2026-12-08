#!/usr/bin/env python3
"""PDF 주석(형광펜·밑줄·취소선·메모)을 쪽 순서대로 출력한다. 사용: read_annots.py [pdf]"""
import sys, pathlib
import pymupdf as fitz

path = sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).with_name("review.pdf")
doc = fitz.open(path)
n = 0
for page in doc:
    mid = page.rect.width / 2
    annots = [a for a in page.annots() if a.type[1] not in ("Popup", "Link")]
    annots.sort(key=lambda a: (a.rect.x0 >= mid, a.rect.y0))  # 2단 조판: 왼쪽 단부터
    for a in annots:
        n += 1
        v = a.vertices or []
        words = page.get_text("words")
        def inside(r, pad=0):  # 글자 중심이 영역 안에 있는 단어
            return " ".join(w[4] for w in words if r.x0 - pad <= (w[0] + w[2]) / 2 <= r.x1 + pad
                            and r.y0 - pad / 4 <= (w[1] + w[3]) / 2 <= r.y1 + pad / 4)
        quads = [fitz.Quad(v[i:i + 4]).rect for i in range(0, len(v) - 3, 4)]
        marked = " ".join(inside(r) for r in quads).strip() if a.type[1] in ("Highlight", "Underline", "StrikeOut", "Squiggly") else ""
        if not marked:  # 메모·도형 주석: 주변 글을 위치 단서로
            marked = "(주변) " + inside(a.rect, pad=40)
        col = "왼쪽" if a.rect.x0 < mid else "오른쪽"
        print(f"[{n}] p.{page.number + 1} {col} {a.type[1]}")
        print("    표시:", " ".join(marked.split()))
        print("    메모:", a.info.get("content", "").strip() or "-")
print(f"주석 {n}건")
