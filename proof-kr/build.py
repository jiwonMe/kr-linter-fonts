#!/usr/bin/env python3
"""ProofKR / ProofKRNotes builder (fast architecture borrowed from KarrotWriting).
Pretendard Regular + GSUB calt + COLR v0/CPAL.
  RED   #DC2626  fixed spelling mistakes
  GREEN #15803D  context-sensitive grammar (chained-context backtrack)
Only characters that occur inside rule patterns get underline variants, so the
glyph count stays small and GSUB serialisation is quick.
"""
import json
import shutil
import sys
import time
from pathlib import Path
from fontTools.colorLib.builder import buildCOLR, buildCPAL
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
import rules_proof as R
ROOT = Path(__file__).resolve().parent
SHARED_SOURCE = ROOT.parent / "source"   # shared Pretendard cache (gitignored)
BASE = SHARED_SOURCE / "Pretendard-Regular.ttf"
LICENSE = SHARED_SOURCE / "Pretendard-LICENSE.txt"
OUT = ROOT / "dist"
OUT.mkdir(exist_ok=True)
PRETENDARD_ZIP = "https://github.com/orioncactus/pretendard/releases/download/v1.3.9/Pretendard-1.3.9.zip"
def ensure_base_font():
    """Download Pretendard v1.3.9 (glyf TTF) into ../source/ if it is missing."""
    if BASE.exists() and LICENSE.exists():
        return
    import io
    import urllib.request
    import zipfile
    print(f"Downloading {PRETENDARD_ZIP} ...")
    with urllib.request.urlopen(PRETENDARD_ZIP) as r:
        data = r.read()
    SHARED_SOURCE.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        BASE.write_bytes(z.read("public/static/alternative/Pretendard-Regular.ttf"))
        LICENSE.write_bytes(z.read("LICENSE.txt"))
RED = (0xDC / 255, 0x26 / 255, 0x26 / 255, 1.0)
GREEN = (0x15 / 255, 0x80 / 255, 0x3D / 255, 1.0)
COL = {"r": 0, "g": 1}
WAVE_UPPER = -535
WAVE_LOWER = -625
WAVE_PERIOD = 560
NOTE_SCALE = 0.46
NOTE_BASELINE = -1560
NOTE_STEP = 24
def is_word_char(ch):
    return ch.isalnum() or "\uac00" <= ch <= "\ud7a3" or "\u3131" <= ch <= "\u318e"
def add_glyphs(font, items):
    new = list(font.getGlyphOrder())
    for name, glyph in items:
        font["glyf"].glyphs[name] = glyph
        new.append(name)
    font.setGlyphOrder(new)
    font["glyf"].glyphOrder = new
def wave_glyph(width):
    cycles = max(1, round(width / WAVE_PERIOD))
    quarter = width / (cycles * 4)
    amplitude = round(quarter * 0.45)
    pen = TTGlyphPen(None)
    pen.moveTo((0, WAVE_UPPER))
    for start, direction, center in [(0, 1, WAVE_UPPER), (width, -1, WAVE_LOWER)]:
        if direction < 0:
            pen.lineTo((width, center))
        for i in range(2 * cycles):
            x = start + direction * 2 * i * quarter
            y = center + direction * (-1) ** i * amplitude
            pen.qCurveTo(
                (round(x + direction * quarter), center + 2 * (y - center)),
                (round(x + direction * 2 * quarter), center),
            )
    pen.closePath()
    return pen.glyph()
def parse_flags(fl):
    left = "L" in fl
    right = "R" in fl
    not_before, not_after = [], []
    i = 0
    while i < len(fl):
        c = fl[i]
        if c == "^":
            j = i + 1
            while j < len(fl) and fl[j] not in "LR^$":
                not_before.append(fl[j]); j += 1
            i = j
        elif c == "$":
            j = i + 1
            while j < len(fl) and fl[j] not in "LR^$":
                not_after.append(fl[j]); j += 1
            i = j
        else:
            i += 1
    return left, right, not_before, not_after
def build(notes=False):
    t0 = time.time()
    family = "ProofKRNotes" if notes else "ProofKR"
    font = TTFont(BASE, recalcTimestamp=False)
    cmap = font.getBestCmap()
    glyf = font["glyf"]
    hmtx = font["hmtx"]
    red = list(R.RED)
    green = list(R.GREEN)
    chars = set()
    for p, n, _ in red:
        chars |= set(p + n)
    for _, n, pairs in green:
        chars |= set(n)
        for b, t in pairs:
            chars |= set(b + t)
    for _, _, fl in red:
        chars |= set(c for c in fl if c not in "LR^$")
    chars.discard(" ")
    missing = [c for c in sorted(chars) if ord(c) not in cmap]
    if missing:
        raise SystemExit(f"missing chars: {missing}")
    G = {c: cmap[ord(c)] for c in chars}
    G[" "] = "space"
    space = "space"
    word = [g for cp, g in sorted(cmap.items()) if is_word_char(chr(cp))]
    red_targets = {G[c] for p, *_ in red for c in p}
    green_targets = {G[c] for _, _, pairs in green for _, t in pairs for c in t}
    targets = {"r": sorted(red_targets), "g": sorted(green_targets)}
    layers = {g: [(g, 0xFFFF)] for g in set(cmap.values())
              if g in glyf.glyphs and glyf[g].numberOfContours}
    # ---- underline glyphs: one wave per (glyph, colour) -----------------
    pend = []
    made_wave = set()
    for col in "rg":
        for name in targets[col]:
            width, _ = hmtx[name]
            wg = f"{name}.w{col}"
            if wg not in made_wave:
                pend.append((wg, wave_glyph(width)))
                hmtx[wg] = (width, 0)
                made_wave.add(wg)
    add_glyphs(font, pend)
    pend = []
    for col in "rg":
        for name in targets[col]:
            comps = ([name] if name != space else []) + [f"{name}.w{col}"]
            pen = TTGlyphPen(glyf)
            for c in comps:
                pen.addComponent(c, (1, 0, 0, 1, 0, 0))
            flag = f"{name}.f{col}"
            pend.append((flag, pen.glyph()))
            hmtx[flag] = hmtx[name]
            layers[flag] = [(c, COL[col] if ".w" in c else 0xFFFF) for c in comps]
    add_glyphs(font, pend)
    # ---- notes -----------------------------------------------------------
    note_keys = []  # (colour, text)
    for _, n, _ in red:
        if ("r", n) not in note_keys:
            note_keys.append(("r", n))
    for _, n, _ in green:
        if ("g", n) not in note_keys:
            note_keys.append(("g", n))
    note_id = {k: i for i, k in enumerate(note_keys)}
    small = {}
    heads = {}  # (glyph, colour, note) -> head glyph
    def letter(ch, slot, col):
        key = (ch, slot, col)
        if key not in small:
            source = cmap[ord(ch)]
            pen = TTGlyphPen(glyf)
            pen.addComponent(source, (NOTE_SCALE, 0, 0, NOTE_SCALE, slot * NOTE_STEP, NOTE_BASELINE))
            shape = pen.glyph()
            base = f"nl.{source}.{slot}"
            if base not in glyf.glyphs:
                add_glyphs(font, [(base, shape)])
                hmtx[base] = (0, round(glyf[source].xMin * NOTE_SCALE) + slot * NOTE_STEP)
            colored = f"{base}.{col}"
            add_glyphs(font, [(colored, shape)])
            hmtx[colored] = hmtx[base]
            layers[colored] = [(base, COL[col])]
            small[key] = colored
        return small[key]
    def note_components(text, col):
        out, x = [], 0.0
        for ch in text:
            if ch != " ":
                out.append(letter(ch, round(x / NOTE_STEP), col))
            x += hmtx[cmap[ord(ch)]][0] * NOTE_SCALE
        return out
    if notes:
        wanted = set()
        for p, n, _ in red:
            wanted.add((G[p[0]], "r", n))
        for _, n, pairs in green:
            for _, t in pairs:
                wanted.add((G[t[0]], "g", n))
        pend = []
        for gname, col, n in sorted(wanted):
            k = note_id[(col, n)]
            head = f"{gname}.f{col}.n{k}"
            comps = note_components(n, col)
            pen = TTGlyphPen(glyf)
            for c in comps:
                pen.addComponent(c, (1, 0, 0, 1, 0, 0))
            pen.addComponent(f"{gname}.f{col}", (1, 0, 0, 1, 0, 0))
            pend.append((head, pen.glyph()))
            hmtx[head] = hmtx[gname]
            layers[head] = [(c, COL[col]) for c in comps] + list(layers[f"{gname}.f{col}"])
            heads[(gname, col, n)] = head
        add_glyphs(font, pend)
    font["COLR"] = buildCOLR(layers, version=0)
    font["CPAL"] = buildCPAL([[RED, GREEN]])
    # ---- GSUB --------------------------------------------------------------
    L = ["languagesystem DFLT dflt;", "languagesystem hang dflt;",
         "languagesystem latn dflt;", "languagesystem kore dflt;"]
    L.append("@word = [" + " ".join(word) + "];")
    for col in "rg":
        L.append(f"lookup Paint{col} {{ sub [" + " ".join(targets[col]) + "] by ["
                 + " ".join(f"{t}.f{col}" for t in targets[col]) + f"]; }} Paint{col};")
    head_lookup = {}
    if notes:
        groups = {}
        for (gname, col, n), head in heads.items():
            groups.setdefault((col, n), []).append((gname, head))
        for (col, n), pairs in groups.items():
            k = note_id[(col, n)]
            pairs.sort()
            L.append(f"lookup Head{k} {{ sub [" + " ".join(a for a, _ in pairs) + "] by ["
                     + " ".join(b for _, b in pairs) + f"]; }} Head{k};")
            head_lookup[(col, n)] = f"Head{k}"
    def first_lookup(col, n):
        return head_lookup[(col, n)] if notes else f"Paint{col}"
    rules = []  # list of fea lines; longest patterns first within colour
    guards = 0
    for p, n, fl in sorted(red, key=lambda r: (-len(r[0]), r[0])):
        gs = [G[c] for c in p]
        first, rest = gs[0], gs[1:]
        tail = (" " + " ".join(rest)) if rest else ""
        left, right, nb, na = parse_flags(fl)
        if left:
            rules.append(f"ignore sub @word {first}'{tail};"); guards += 1
        for ch in nb:
            rules.append(f"ignore sub {G[ch]} {first}'{tail};"); guards += 1
        if right:
            rules.append(f"ignore sub {first}'{tail} @word;"); guards += 1
        for ch in na:
            rules.append(f"ignore sub {first}'{tail} {G[ch]};"); guards += 1
        body = f"{first}' lookup {first_lookup('r', n)}" + "".join(f" {g}' lookup Paintr" for g in rest)
        rules.append(f"sub {body};")
    green_lines = []
    green_pairs = 0
    for name, n, pairs in green:
        for back, tgt in sorted(pairs, key=lambda bt: (-len(bt[0]) - len(bt[1]), bt)):
            bg = [G[c] for c in back]
            tg = [G[c] for c in tgt]
            body = (" ".join(bg) + f" {tg[0]}' lookup {first_lookup('g', n)}"
                    + "".join(f" {g}' lookup Paintg" for g in tg[1:]))
            green_lines.append(f"sub {body};")
            green_pairs += 1
    CHUNK = 50
    lookups = []
    for prefix, lines in (("R", rules), ("G", green_lines)):
        chunk, count = [], 0
        for line in lines:
            chunk.append(line)
            if line.startswith("sub "):
                count += 1
            if count >= CHUNK:
                lookups.append((prefix, chunk)); chunk, count = [], 0
        if chunk:
            lookups.append((prefix, chunk))
    names_ = []
    counters = {}
    for prefix, chunk in lookups:
        i = counters.get(prefix, 0); counters[prefix] = i + 1
        nm = f"{prefix}Detect{i}"
        names_.append(nm)
        L.append(f"lookup {nm} useExtension {{")
        L.extend("  " + x for x in chunk)
        L.append(f"}} {nm};")
    L.append("feature calt {")
    L.extend(f"  lookup {nm};" for nm in names_)
    L.append("} calt;")
    fea = "\n".join(L) + "\n"
    (ROOT / f"features_{family}.fea").write_text(fea)
    font.getReverseGlyphMap(rebuild=True)
    addOpenTypeFeaturesFromString(font, fea)
    depth = 1780 if notes else 800
    font["hhea"].descent = min(font["hhea"].descent, -depth)
    font["OS/2"].sTypoDescender = min(font["OS/2"].sTypoDescender, -depth)
    font["OS/2"].usWinDescent = max(font["OS/2"].usWinDescent, depth)
    nm_table = font["name"]
    for rec in list(nm_table.names):
        if rec.nameID in (1, 3, 4, 6, 16, 17):
            nm_table.names.remove(rec)
    ps = family + "-Regular"
    for nid, v in {1: family, 3: f"{ps}; derived from Pretendard Regular", 4: f"{family} Regular",
                   6: ps, 16: family, 17: "Regular"}.items():
        nm_table.setName(v, nid, 3, 1, 0x409)
        nm_table.setName(v, nid, 1, 0, 0)
    nm_table.setName(
        f"{family}: Pretendard Regular with OpenType calt + COLR/CPAL. Red marks fixed Korean "
        "spelling mistakes, green marks context-dependent grammar mistakes. Pretendard is (c) "
        "Kil Hyung-jin, SIL OFL 1.1; Reserved Font Name 'Pretendard'.", 10, 3, 1, 0x409)
    font["head"].fontRevision = 0.1
    ttf = OUT / f"{family}.ttf"
    font.save(ttf)
    font.flavor = "woff2"
    font.save(OUT / f"{family}.woff2")
    return {
        "family": family,
        "red_rules": len(red),
        "red_guards": guards,
        "green_groups": len(green),
        "green_context_rules": green_pairs,
        "green_by_group": {name: len(p) for name, _, p in green},
        "note_texts": len(note_keys),
        "red_underline_targets": len(targets["r"]),
        "green_underline_targets": len(targets["g"]),
        "head_variants": len(heads),
        "detect_lookups": len(lookups),
        "total_glyphs": len(font.getGlyphOrder()),
        "ttf_bytes": ttf.stat().st_size,
        "woff2_bytes": (OUT / f"{family}.woff2").stat().st_size,
        "seconds": round(time.time() - t0, 1),
    }
if __name__ == "__main__":
    ensure_base_font()
    which = sys.argv[1:] or ["plain", "notes"]
    report = {"base_font": "Pretendard Regular (SIL OFL 1.1)", "colors": {"red": "#DC2626", "green": "#15803D"}, "fonts": []}
    for w in which:
        report["fonts"].append(build(w == "notes"))
    (ROOT / "build_stats.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(json.dumps(report, ensure_ascii=False, indent=2))
