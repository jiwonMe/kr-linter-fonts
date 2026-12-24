#!/usr/bin/env python3
"""KarrotWriting / KarrotWritingNotes builder.
Pretendard Regular + OpenType `calt` (contextual detection of Karrot SEED UX Writing
Don't patterns, rules_karrot.py) + COLR v0/CPAL (Karrot orange #FF6F0F squiggle).
KarrotWritingNotes additionally draws a small orange suggestion ("note") under the
first glyph of every matched phrase, using zero-advance mark glyphs, so the
horizontal layout never shifts.  Architecture follows context-dot-dev/slopsans and
the caption technique of samschooler/geist-proof.
"""
import json
import shutil
import sys
from pathlib import Path
from fontTools.colorLib.builder import buildCOLR, buildCPAL
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
import rules_karrot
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
OUT.mkdir(exist_ok=True)
ORANGE = (255 / 255, 111 / 255, 15 / 255, 1.0)
# Squiggle geometry (upem 2048). Hangul yMin >= -222, Latin descenders ~ -430.
WAVE_UPPER = -535
WAVE_LOWER = -625
WAVE_PERIOD = 560
# Note geometry
NOTE_SCALE = 0.46
NOTE_BASELINE = -1560
NOTE_STEP = 24
def is_word_char(ch):
    return ch.isalnum() or "\uac00" <= ch <= "\ud7a3" or "\u3131" <= ch <= "\u318e"
def add_glyphs(font, names_to_glyphs):
    order = font.getGlyphOrder()
    new = list(order)
    for name, glyph in names_to_glyphs:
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
def build(notes=False):
    family = "KarrotWritingNotes" if notes else "KarrotWriting"
    font = TTFont(BASE, recalcTimestamp=False)
    cmap = font.getBestCmap()
    glyf = font["glyf"]
    hmtx = font["hmtx"]
    rules = list(rules_karrot.RULES)
    literal = sorted({c for p, n, *_ in rules for c in p + n})
    missing = [c for c in literal if ord(c) not in cmap]
    if missing:
        raise SystemExit(f"missing chars: {missing}")
    gname = {c: cmap[ord(c)] for c in literal}
    space = cmap[0x20]
    word = [g for cp, g in sorted(cmap.items()) if is_word_char(chr(cp))]
    digits = [cmap[ord(d)] for d in "0123456789"]
    # underline targets: every glyph that appears in a pattern
    targets = sorted({gname[c] for p, *_ in rules for c in p}
                   | ({cmap[ord(d)] for d in "0123456789"} if any("D" in r[3] for r in rules) else set()))
    # ---- underline glyphs -------------------------------------------------
    layers = {
        g: [(g, 0xFFFF)]
        for g in set(cmap.values())
        if g in glyf.glyphs and glyf[g].numberOfContours
    }
    pending, flag_specs = [], []
    for name in targets:
        width, bearing = hmtx[name]
        rule_g = name + ".line"
        pending.append((rule_g, wave_glyph(width)))
        hmtx[rule_g] = (width, 0)
        flag_specs.append((name, ([name] if name != space else []) + [rule_g]))
    add_glyphs(font, pending)
    flags_next = []
    for name, comps in flag_specs:
        pen = TTGlyphPen(glyf)
        layers[name + ".flag"] = []
        for comp in comps:
            pen.addComponent(comp, (1, 0, 0, 1, 0, 0))
            layers[name + ".flag"].append((comp, 0 if comp.endswith(".line") else 0xFFFF))
        flag = name + ".flag"
        flags_next.append((flag, pen.glyph()))
        hmtx[flag] = hmtx[name]
    add_glyphs(font, flags_next)
    # ---- note glyphs (Notes font only) ------------------------------------
    note_texts = sorted({n for _, n, _, _ in rules})
    note_id = {t: i for i, t in enumerate(note_texts)}
    small = {}
    note_glyphs_added = 0
    def letter(ch, slot):
        key = (ch, slot)
        if key not in small:
            source = cmap[ord(ch)]
            pen = TTGlyphPen(glyf)
            pen.addComponent(source, (NOTE_SCALE, 0, 0, NOTE_SCALE, slot * NOTE_STEP, NOTE_BASELINE))
            shape = pen.glyph()
            base = f"note.{source}.{slot}"
            colored = base + ".o"
            add_glyphs(font, [(base, shape), (colored, shape)])
            bearing = round(glyf[source].xMin * NOTE_SCALE) + slot * NOTE_STEP
            hmtx[base] = (0, bearing)
            hmtx[colored] = (0, bearing)
            layers[colored] = [(base, 0)]
            small[key] = colored
        return small[key]
    def note_components(text):
        out, x = [], 0
        for ch in text:
            if ch != " ":
                out.append(letter(ch, round(x / NOTE_STEP)))
            x += hmtx[cmap[ord(ch)]][0] * NOTE_SCALE
        return out
    # head variants: glyph.flag.nK = flagged glyph + note mark glyphs
    heads = {}  # (glyph, note) -> head glyph name
    if notes:
        for p, n, _, _ in rules:
            g = gname[p[0]]
            key = (g, n)
            if key in heads:
                continue
            k = note_id[n]
            head = f"{g}.flag.n{k}"
            comps = note_components(n)
            pen = TTGlyphPen(glyf)
            for c in comps:
                pen.addComponent(c, (1, 0, 0, 1, 0, 0))
            pen.addComponent(g + ".flag", (1, 0, 0, 1, 0, 0))
            add_glyphs(font, [(head, pen.glyph())])
            hmtx[head] = hmtx[g]
            layers[head] = [(c, 0) for c in comps] + list(layers[g + ".flag"])
            heads[key] = head
            note_glyphs_added += 1
    font["COLR"] = buildCOLR(layers, version=0)
    font["CPAL"] = buildCPAL([[ORANGE]])
    # ---- GSUB calt ----------------------------------------------------------
    L = ["languagesystem DFLT dflt;", "languagesystem hang dflt;",
         "languagesystem latn dflt;", "languagesystem kore dflt;"]
    L.append("@word = [" + " ".join(word) + "];")
    L.append("@digit = [" + " ".join(digits) + "];")
    L.append("lookup Paint { sub [" + " ".join(targets) + "] by ["
             + " ".join(t + ".flag" for t in targets) + "]; } Paint;")
    if notes:
        by_note = {}
        for (g, n), head in heads.items():
            by_note.setdefault(n, []).append((g, head))
        for n, pairs in by_note.items():
            k = note_id[n]
            pairs.sort()
            L.append(f"lookup Head{k} {{ sub [" + " ".join(g for g, _ in pairs) + "] by ["
                     + " ".join(h for _, h in pairs) + "]; } Head" + str(k) + ";")
    CHUNK = 40
    chunks = [[]]
    stats = {"rules": 0, "guards": 0}
    ordered = sorted(rules, key=lambda r: (-len(r[0]), r[0]))
    for p, n, cat, fl in ordered:
        gs = [gname[c] for c in p]
        first = gs[0]
        rest = gs[1:]
        if "D" in fl:  # range: digit '~' digit ; underline the whole range
            tilde = first
            chunks[-1].append(
                f"sub @digit' lookup Paint {tilde}' lookup "
                + (f"Head{note_id[n]}" if notes else "Paint")
                + " @digit' lookup Paint;"
            )
            stats["rules"] += 1
        else:
            tail = (" " + " ".join(rest)) if rest else ""
            if "L" in fl:
                chunks[-1].append(f"ignore sub @word {first}'{tail};")
                stats["guards"] += 1
            if "R" in fl:
                chunks[-1].append(f"ignore sub {first}'{tail} @word;")
                stats["guards"] += 1
            head_lk = f"Head{note_id[n]}" if notes else "Paint"
            body = f"{first}' lookup {head_lk}" + "".join(f" {g}' lookup Paint" for g in rest)
            chunks[-1].append(f"sub {body};")
            stats["rules"] += 1
        if len([x for x in chunks[-1] if x.startswith("sub ")]) >= CHUNK:
            chunks.append([])
    chunks = [c for c in chunks if c]
    for i, c in enumerate(chunks):
        L.append(f"lookup KDetect{i} useExtension {{")
        L.extend("  " + x for x in c)
        L.append(f"}} KDetect{i};")
    L.append("feature calt {")
    L.extend(f"  lookup KDetect{i};" for i in range(len(chunks)))
    L.append("} calt;")
    fea = "\n".join(L) + "\n"
    (ROOT / f"features_{family}.fea").write_text(fea)
    font.getReverseGlyphMap(rebuild=True)
    addOpenTypeFeaturesFromString(font, fea)
    # room below the baseline for the squiggle (and notes)
    depth = 1780 if notes else 800
    font["hhea"].descent = min(font["hhea"].descent, -depth)
    font["OS/2"].sTypoDescender = min(font["OS/2"].sTypoDescender, -depth)
    font["OS/2"].usWinDescent = max(font["OS/2"].usWinDescent, depth)
    names = font["name"]
    for rec in list(names.names):
        if rec.nameID in (1, 3, 4, 6, 16, 17):
            names.names.remove(rec)
    ps = family + "-Regular"
    for nid, v in {1: family, 3: f"{ps}; derived from Pretendard Regular", 4: f"{family} Regular",
                   6: ps, 16: family, 17: "Regular"}.items():
        names.setName(v, nid, 3, 1, 0x409)
        names.setName(v, nid, 1, 0, 0)
    names.setName(
        f"{family}: Pretendard Regular with OpenType calt + COLR/CPAL highlighting of phrases that "
        "Karrot's SEED Design Writing guidelines advise against. Pretendard is (c) Kil Hyung-jin, "
        "SIL OFL 1.1; Reserved Font Name 'Pretendard'. Not affiliated with Karrot.", 10, 3, 1, 0x409)
    font["head"].fontRevision = 0.1
    ttf = OUT / f"{family}.ttf"
    font.save(ttf)
    font.flavor = "woff2"
    font.save(OUT / f"{family}.woff2")
    cats = {}
    for _, _, c, _ in rules:
        cats[c] = cats.get(c, 0) + 1
    return {
        "family": family,
        "rules": len(rules),
        "rules_by_category": cats,
        "note_texts": len(note_texts),
        "underline_targets": len(targets),
        "head_variants": note_glyphs_added,
        "note_letter_glyphs": len(small) * 2,
        "detect_lookups": len(chunks),
        "total_glyphs": len(font.getGlyphOrder()),
        "ttf_bytes": ttf.stat().st_size,
        "woff2_bytes": (OUT / f"{family}.woff2").stat().st_size,
    }
if __name__ == "__main__":
    ensure_base_font()
    report = {"base_font": "Pretendard-Regular.ttf (orioncactus/pretendard v1.3.9)",
              "color": "#FF6F0F", "fonts": [build(False), build(True)]}
    (ROOT / "build_stats.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(json.dumps(report, ensure_ascii=False, indent=2))
