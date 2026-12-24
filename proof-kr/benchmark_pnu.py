#!/usr/bin/env python3
"""PNU-style recall benchmark for ProofKR.

usage: benchmark_pnu.py                       measure dist/ProofKR.ttf, compare with the v2 baseline
       benchmark_pnu.py FONT.ttf OUT.json     measure any font and save it (used for the v2 baseline)

A case counts as detected when any mark, red or green, overlaps the wrong span. The clean
counterpart (same sentence, right form filled in) and HARD_CLEAN must stay unmarked.
The sentences were written before any v3 rule existed; see README for what the score means.
"""
import json
import re
import sys
from pathlib import Path

import benchmark_cases
import benchmark_holdout

ROOT = Path(__file__).resolve().parent
SPAN = re.compile(r"\[([^\]>]*)>([^\]]*)\]")

def parse(line, colour):
    if line[:2] in ("g ", "r "):
        colour, line = line[0], line[2:]
    m = SPAN.search(line)
    if not m or m[1] == m[2] or len(SPAN.findall(line)) != 1:
        raise ValueError(line)
    bad = line[:m.start()] + m[1] + line[m.end():]
    good = line[:m.start()] + m[2] + line[m.end():]
    return bad, good, m.start(), m.start() + len(m[1]), colour

def measure(font, bench=benchmark_cases):
    CASES, DEFAULT_COLOUR, HARD_CLEAN = bench.CASES, bench.DEFAULT_COLOUR, bench.HARD_CLEAN
    from verify import Shaper
    sh = Shaper(font)
    res = {"font": Path(font).name, "categories": {}, "missed": {}, "clean_false_positives": [], "stray_marks": []}
    tot = [0, 0, 0]
    clean = set(HARD_CLEAN)
    for cat, lines in CASES.items():
        n = hit = col = 0
        for line in lines:
            bad, good, a, b, colour = parse(line, DEFAULT_COLOUR[cat])
            clean.add(good)
            sp = sh.spans(bad)[0]
            inside = [s for s in sp if s[0] < b and s[1] > a]
            n += 1
            if inside:
                hit += 1
                col += any(s[2] == colour for s in inside)
            else:
                res["missed"].setdefault(cat, []).append(line)
                if sp:
                    res["stray_marks"].append(sh.annotate(bad))
        res["categories"][cat] = {"cases": n, "detected": hit, "recall": round(hit / n, 4), "colour_correct": col}
        tot = [x + y for x, y in zip(tot, (n, hit, col))]
    res["total"] = {"cases": tot[0], "detected": tot[1], "recall": round(tot[1] / tot[0], 4), "colour_correct": tot[2]}
    res["clean_sentences"] = len(clean)
    res["clean_false_positives"] = [sh.annotate(t) for t in sorted(clean) if sh.spans(t)[0]]
    return res

def full(font):
    res = measure(font)
    hold = measure(font, benchmark_holdout)
    res["holdout"] = {k: hold[k] for k in ("categories", "total", "clean_sentences")}
    res["holdout"]["clean_false_positives"] = len(hold["clean_false_positives"])
    return res

def main():
    if len(sys.argv) == 3:
        res = full(sys.argv[1])
        Path(sys.argv[2]).write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n")
        print(json.dumps({k: res[k] for k in ("categories", "total", "clean_false_positives", "holdout")}, ensure_ascii=False, indent=1))
        return True
    v2 = json.loads((ROOT / "benchmark_v2_baseline.json").read_text())
    v3 = full(ROOT / "dist" / "ProofKR.ttf")
    (ROOT / "benchmark_results.json").write_text(json.dumps({"v2": v2, "v3": v3}, ensure_ascii=False, indent=2) + "\n")
    for c in list(v3["categories"]) + ["total"]:
        a = v2["total"] if c == "total" else v2["categories"][c]
        b = v3["total"] if c == "total" else v3["categories"][c]
        print(f"{c}: v2 {a['detected']}/{a['cases']} ({a['recall']:.1%})  v3 {b['detected']}/{b['cases']} "
              f"({b['recall']:.1%})  colour ok {b['colour_correct']}/{b['detected']}")
    for c in v3["holdout"]["categories"]:
        a, b = (x["holdout"]["categories"][c] for x in (v2, v3))
        print(f"holdout {c}: v2 {a['detected']}/{a['cases']}  v3 {b['detected']}/{b['cases']}")
    a, b = v2["holdout"]["total"], v3["holdout"]["total"]
    print(f"holdout total: v2 {a['detected']}/{a['cases']} ({a['recall']:.1%})  v3 {b['detected']}/{b['cases']} ({b['recall']:.1%})  "
          f"clean false positives {v3['holdout']['clean_false_positives']}")
    print("missed:", json.dumps(v3["missed"], ensure_ascii=False, indent=1))
    print(f"clean false positives: {len(v3['clean_false_positives'])}/{v3['clean_sentences']}", *v3["clean_false_positives"], sep="\n")
    return not v3["clean_false_positives"]

if __name__ == "__main__":
    sys.exit(0 if main() else 1)
