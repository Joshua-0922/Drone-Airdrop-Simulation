#!/usr/bin/env python3
"""Compare every quote in corner brackets in the given notes with the paper texts.

Usage: check_quotes.py LITERATURE_DIR NOTE.md [NOTE.md ...]
A per-paper note (<key>.md) is compared with that paper only; any other note
is compared with the whole corpus. Whitespace is ignored.
"""
import glob
import os
import re
import sys


def squash(s):
    s = s.replace("­", "").replace("’", "'").replace("‘", "'")
    s = s.replace("“", '"').replace("”", '"').replace("–", "-").replace("—", "-")
    s = s.replace("ﬁ", "fi").replace("ﬂ", "fl")
    return re.sub(r"[\s\-]+", "", s)


def load(lit):
    texts = {}
    for d in ("txt_kci", "txt_kci_raw", "txt_en"):
        for p in glob.glob(os.path.join(lit, d, "*.txt")):
            key = os.path.basename(p)[:-4]
            t = squash(open(p, encoding="utf-8", errors="replace").read())
            texts[key] = texts.get(key, "") + "\n" + t
    return texts


def main():
    texts = load(sys.argv[1])
    for note in sys.argv[2:]:
        body = open(note, encoding="utf-8").read()
        quotes = [q.strip() for q in re.findall(r"⟦(.*?)⟧", body, re.S)]
        key = os.path.basename(note)[:-3]
        pool = [texts[key]] if key in texts else list(texts.values())
        bad = [q for q in quotes if len(squash(q)) > 3 and not any(squash(q) in t for t in pool)]
        print(f"{key}: quotes={len(quotes)} failed={len(bad)}")
        if "-v" in os.environ.get("CQ", ""):
            for q in bad:
                print("   ✗", q[:160].replace("\n", " "))


if __name__ == "__main__":
    main()
