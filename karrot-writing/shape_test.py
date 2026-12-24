#!/usr/bin/env python3
"""HarfBuzz verification for KarrotWriting / KarrotWritingNotes."""
import sys
from pathlib import Path
import uharfbuzz as hb
from fontTools.ttLib import TTFont
import rules_karrot

ROOT = Path(__file__).resolve().parent


class Shaper:
    def __init__(self, path):
        self.font = hb.Font(hb.Face(hb.Blob.from_file_path(str(path))))
        f = TTFont(path)
        self.order = f.getGlyphOrder()
        self.cmap = f.getBestCmap()

    def run(self, text, calt=True):
        buf = hb.Buffer(); buf.add_str(text); buf.guess_segment_properties()
        hb.shape(self.font, buf, {"calt": calt})
        infos = buf.glyph_infos
        names = [self.order[i.codepoint] for i in infos]
        clusters = [i.cluster for i in infos]
        adv = sum(p.x_advance for p in buf.glyph_positions)
        segs = []
        for k, c in enumerate(clusters):
            later = [x for x in clusters[k + 1:] if x > c]
            segs.append(text[c:min(later)] if later else text[c:])
        return names, segs, adv

    def marked(self, text, calt=True):
        names, segs, adv = self.run(text, calt)
        self.last_flagged = sum(".flag" in n for n in names)
        out, run, notes = [], "", []
        for n, s in zip(names, segs):
            flagged = ".flag" in n
            if ".n" in n and n.rsplit(".n", 1)[-1].isdigit():
                notes.append(int(n.rsplit(".n", 1)[-1]))
            if flagged:
                run += s
            else:
                if run:
                    out.append("[" + run + "]"); run = ""
                out.append(s)
        if run:
            out.append("[" + run + "]")
        return "".join(out), notes, adv


def main():
    ok = True
    for fname in ("KarrotWriting.ttf", "KarrotWritingNotes.ttf"):
        sh = Shaper(ROOT / "dist" / fname)
        notes_font = "Notes" in fname
        print(f"===== {fname}")
        print("-- Don't examples (must be marked)")
        for t in rules_karrot.DONT_EXAMPLES:
            m, notes, adv = sh.marked(t)
            hit = sh.last_flagged > 0
            ok &= hit
            print(("OK  " if hit else "MISS"), m, f"notes={notes}" if notes_font else "")
        print("-- Do examples (must be clean)")
        fp = 0
        for t in rules_karrot.DO_EXAMPLES:
            m, notes, adv = sh.marked(t)
            bad = sh.last_flagged > 0
            fp += bad
            ok &= not bad
            print(("FP  " if bad else "OK  "), m)
        print(f"Do false positives: {fp}/{len(rules_karrot.DO_EXAMPLES)}")
        print("-- calt off must be clean")
        for t in rules_karrot.DONT_EXAMPLES[:3]:
            m, _, _ = sh.marked(t, calt=False)
            ok &= m.count("[") == t.count("[")
            print(("OK  " if sh.last_flagged == 0 else "BAD "), m)
        print("-- guards / ranges")
        for t in ["직거래 쿨거래 중고거래", "끌올!", "10~20개, 1~5일, 안녕~ 반가워요~", "가격은 3~5만원", "좋아요!! 정말??", "404 페이지, 1404"]:
            m, notes, adv = sh.marked(t)
            print("    ", m, f"notes={notes}" if notes_font else "")
        print("-- layout must not shift (advance width with calt on == off)")
        diff = 0
        for t in rules_karrot.DONT_EXAMPLES + rules_karrot.DO_EXAMPLES:
            a1 = sh.run(t, True)[2]; a0 = sh.run(t, False)[2]
            if a1 != a0:
                diff += 1; print("SHIFT", t, a1, a0)
        print("shifted lines:", diff)
        ok &= diff == 0
    print("ALL OK" if ok else "FAILURES")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
