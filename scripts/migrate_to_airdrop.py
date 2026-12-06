#!/usr/bin/env python3
"""Mechanical transform: legacy project term -> `airdrop` (file contents + paths).

This is the transform that was applied to main. Do NOT use it alone before
`git merge origin/main`: transforming only the branch makes every renamed line a
"both sides changed" conflict. To bring an old-name branch up to date use
scripts/merge_main_airdrop.sh, which transforms the merge base, the branch and
then merges, so only genuine content conflicts remain.

Run at a repo root with a clean tree; it edits files and runs `git mv` but does
not commit. It is idempotent. The legacy words are built from pieces so this
file itself stays clean.
"""
import subprocess
import sys

OLD = "bomb" + "ard"
CASES = [(OLD, "airdrop"), (OLD.capitalize(), "Airdrop"), (OLD.upper(), "AIRDROP")]
KO = "폭" + "격"
KO_PAIRS = [(KO + " 시스템", "투하 시스템"), (KO + "기", "투하 항공기"), (KO + " 패스", "투하 패스"),
            (KO + "이냐", "투하냐"), (KO + "원", "투하원")]
SKIP_PREFIX = (".claude/",)


def sh(*args):
    return subprocess.run(args, capture_output=True, check=True).stdout


def tracked():
    return [p for p in sh("git", "ls-files", "-z").decode("utf-8", "surrogateescape").split("\0") if p]


def sub_bytes(b):
    for a, c in CASES:
        b = b.replace(a.encode(), c.encode())
    for a, c in KO_PAIRS:
        b = b.replace(a.encode(), c.encode())
    return b


def rename_term(s):
    for a, c in CASES:
        s = s.replace(a, c)
    return s


def main():
    import os
    changed = 0
    for p in tracked():
        if p.startswith(SKIP_PREFIX) or os.path.islink(p) or not os.path.isfile(p):
            continue
        data = open(p, "rb").read()
        if b"\0" in data[:8000]:
            continue  # binary: leave untouched
        new = sub_bytes(data)
        if new != data:
            open(p, "wb").write(new)
            changed += 1
    print(f"contents rewritten: {changed} files")

    moved = 0
    for rnd in range(1, 10):
        prefixes = set()
        for p in tracked():
            if p.startswith(SKIP_PREFIX):
                continue
            parts = p.split("/")
            for i, c in enumerate(parts):
                if OLD in c.lower():
                    prefixes.add("/".join(parts[: i + 1]))
                    break
        if not prefixes:
            break
        for old in sorted(prefixes):
            parent, _, last = old.rpartition("/")
            new = (parent + "/" if parent else "") + rename_term(last)
            if os.path.exists(new):
                sys.exit(f"target already exists, resolve by hand: {old} -> {new}")
            subprocess.run(["git", "mv", "--", old, new], check=True)
            moved += 1
    print(f"paths moved: {moved}")


if __name__ == "__main__":
    main()
