#!/usr/bin/env python3
"""ProofKR / ProofKRNotes builder (fast architecture borrowed from KarrotWriting).
Pretendard Regular + GSUB calt + COLR v0/CPAL.
  RED   #DC2626  fixed spelling mistakes
  GREEN #15803D  context-sensitive grammar (chained-context backtrack)
Only characters that occur inside rule patterns get underline variants, so the
glyph count stays small and GSUB serialisation is quick.
"""
import json
from itertools import groupby
import shutil
import sys
import time
from pathlib import Path
from fontTools.colorLib.builder import buildCOLR, buildCPAL
from fontTools.feaLib import builder as fea_builder
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.otlLib import builder as otl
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
def tokens(text):
    """Split a pattern into tokens: single characters or {NAME} glyph classes."""
    out, i = [], 0
    while i < len(text):
        if text[i] == "{":
            j = text.index("}", i)
            out.append(text[i:j + 1]); i = j + 1
        else:
            out.append(text[i]); i += 1
    return out
def parse_flags(fl):
    """L / R                 eojeol start / end
    ^XY  $XY              not preceded / followed by syllable X or Y
    ^(ab|cd)  $(ab|cd)    not preceded / followed by a sequence
    B(ab|cd)  A(ab|cd)    must be preceded / followed by one of the sequences
    Sequences may contain spaces and {CLASS} tokens."""
    res = {"L": False, "R": False, "^": [], "$": [], "B": [], "A": []}
    i = 0
    while i < len(fl):
        c = fl[i]
        if c in "LR":
            res[c] = True; i += 1
        elif c in "^$BA":
            if fl[i + 1:i + 2] == "(":
                j = fl.index(")", i)
                res[c] += fl[i + 2:j].split("|"); i = j + 1
            else:
                i += 1
                while i < len(fl) and fl[i] not in "LR^$BA":
                    res[c].append(fl[i]); i += 1
        else:
            raise ValueError(f"bad flags {fl!r}")
    return res
class FastChain(otl.ChainContextSubstBuilder):
    """feaLib compiles every subtable in formats 1, 2 and 3 to compare sizes. Our lookups are
    already shaped for the lowest format that can express them, so take that one."""
    def getCompiledSize_(self, subtables):
        return subtables[0].Format
fea_builder.ChainContextSubstBuilder = FastChain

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
    def collect(text):
        chars.update(t for t in tokens(text) if len(t) == 1)
    for p, n, fl in red:
        collect(p + n)
        f = parse_flags(fl)
        for key in "^$BA":
            for seq in f[key]:
                collect(seq)
    for _, n, pairs, ignores in green:
        collect(n)
        for back, tgt, look, _ in pairs:
            collect(back + tgt + look)
        for back, tgt, look in ignores:
            collect(back + tgt + look)
    chars.discard(" ")
    missing = [c for c in sorted(chars) if ord(c) not in cmap]
    if missing:
        raise SystemExit(f"missing chars: {missing}")
    G = {c: cmap[ord(c)] for c in chars}
    G[" "] = "space"
    def gl(text):
        """fea glyph sequence for a pattern string"""
        return " ".join("@" + t[1:-1] if t[0] == "{" else G[t] for t in tokens(text))
    space = "space"
    word = [g for cp, g in sorted(cmap.items()) if is_word_char(chr(cp))]
    red_targets = {G[c] for p, *_ in red for c in p} | {cmap[ord(c)] for c in R.IMPOSSIBLE if ord(c) in cmap}
    green_targets = {G[c] for _, _, pairs, _ in green for _, t, _, _ in pairs for c in t}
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
    for _, n, _, _ in green:
        if ("g", n) not in note_keys:
            note_keys.append(("g", n))
    note_id = {k: i for i, k in enumerate(note_keys)}
    letters = []  # note letters and whole-note glyphs, registered in one batch
    heads = {}  # (glyph, colour, note) -> head glyph
    def add_note_glyph(name, pen):
        letters.append((name, pen.glyph())); glyf.glyphs[name] = letters[-1][1]
        hmtx[name] = (0, 0)
    def letter(ch, slot):
        base = f"nl.{cmap[ord(ch)]}.{slot}"
        if base not in glyf.glyphs:
            pen = TTGlyphPen(glyf)
            pen.addComponent(cmap[ord(ch)], (NOTE_SCALE, 0, 0, NOTE_SCALE, slot * NOTE_STEP, NOTE_BASELINE))
            add_note_glyph(base, pen)
            hmtx[base] = (0, round(glyf[cmap[ord(ch)]].xMin * NOTE_SCALE) + slot * NOTE_STEP)
        return base
    note_glyphs = {}
    def note_glyph(text):
        """One composite per note text. COLR v0 holds at most 65,535 layers, so a note
        has to be a single layer rather than one layer per letter."""
        if text not in note_glyphs:
            pen, x = TTGlyphPen(glyf), 0.0
            for ch in text:
                if ch != " ":
                    pen.addComponent(letter(ch, round(x / NOTE_STEP)), (1, 0, 0, 1, 0, 0))
                x += hmtx[cmap[ord(ch)]][0] * NOTE_SCALE
            note_glyphs[text] = f"nl.t{len(note_glyphs)}"
            add_note_glyph(note_glyphs[text], pen)
        return note_glyphs[text]
    if notes:
        wanted = set()
        for p, n, _ in red:
            wanted.add((G[p[0]], "r", n))
        for _, n, pairs, _ in green:
            for _, t, _, _ in pairs:
                wanted.add((G[t[0]], "g", n))
        pend = []
        for gname, col, n in sorted(wanted):
            k = note_id[(col, n)]
            head = f"{gname}.f{col}.n{k}"
            text = note_glyph(n)
            pen = TTGlyphPen(glyf)
            pen.addComponent(text, (1, 0, 0, 1, 0, 0))
            pen.addComponent(f"{gname}.f{col}", (1, 0, 0, 1, 0, 0))
            pend.append((head, pen.glyph()))
            hmtx[head] = hmtx[gname]
            layers[head] = [(text, COL[col])] + list(layers[f"{gname}.f{col}"])
            heads[(gname, col, n)] = head
        add_glyphs(font, letters + pend)
    font["COLR"] = buildCOLR(layers, version=0)
    font["CPAL"] = buildCPAL([[RED, GREEN]])
    # ---- GSUB --------------------------------------------------------------
    L = ["languagesystem DFLT dflt;", "languagesystem hang dflt;",
         "languagesystem latn dflt;", "languagesystem kore dflt;"]
    L.append("@word = [" + " ".join(word) + "];")
    for cname, members in R.CLASSES.items():
        L.append(f"@{cname} = [" + " ".join(cmap[ord(c)] for c in members if ord(c) in cmap) + "];")
    for col in "rg":
        L.append(f"lookup Paint{col} {{ sub [" + " ".join(targets[col]) + "] by ["
                 + " ".join(f"{t}.f{col}" for t in targets[col]) + f"]; }} Paint{col};")
    head_lookup = {}
    if notes:
        groups = {}
        for (gname, col, n), head in heads.items():
            groups.setdefault((col, n), []).append((gname, head))
        # Notes whose first glyphs differ share one lookup; one lookup per note
        # (2,400+) overflows the 16-bit lookup offsets.
        bins = []
        for key, pairs in sorted(groups.items(), key=lambda kv: (-len(kv[1]), note_id[kv[0]])):
            i = next((i for i, b in enumerate(bins) if not any(a in b for a, _ in pairs)), len(bins))
            if i == len(bins):
                bins.append({})
            bins[i].update(pairs)
            head_lookup[key] = f"Head{i}"
        for i, b in enumerate(bins):
            L.append(f"lookup Head{i} {{ sub [" + " ".join(sorted(b)) + "] by ["
                     + " ".join(b[a] for a in sorted(b)) + f"]; }} Head{i};")
    def first_lookup(col, n):
        return head_lookup[(col, n)] if notes else f"Paint{col}"
    guards = 0
    def red_block(p, n, f):
        """ignore statements + sub statements of one rule (L/R are handled per lookup)"""
        nonlocal guards
        gs = [G[c] for c in p]
        marked = " ".join(f"{g}'" for g in gs)
        out = [f"ignore sub {gl(seq)} {marked};" for seq in f["^"]]
        out += [f"ignore sub {marked} {gl(seq)};" for seq in f["$"]]
        guards += len(out) + f["L"] + f["R"]
        body = f"{gs[0]}' lookup {first_lookup('r', n)}" + "".join(f" {g}' lookup Paintr" for g in gs[1:])
        for back in f["B"] or [""]:
            for look in f["A"] or [""]:
                out.append(f"sub {gl(back)} {body} {gl(look)};".replace("  ", " ").replace(" ;", ";"))
        return out
    green_pairs = sum(len(pairs) for _, _, pairs, _ in green)
    def merge_guarded(rows):
        """Guarded rules cost one or two subtables each, so fold rules that differ in a
        single position into one rule with a glyph class there (same match set)."""
        seqs = {(tuple(frozenset([t]) for t in tokens(b)), tuple(frozenset([t]) for t in tokens(t_)),
                 tuple(frozenset([t]) for t in tokens(k)), fl) for b, t_, k, fl in rows}
        changed = True
        while changed:
            changed = False
            for part in (1, 0, 2):
                for pos in range(max((len(r[part]) for r in seqs), default=0)):
                    groups = {}
                    for r in seqs:
                        if pos < len(r[part]):
                            key = r[:part] + (r[part][:pos] + (None,) + r[part][pos + 1:],) + r[part + 1:]
                        else:
                            key = r
                        groups.setdefault(key, []).append(r)
                    if len(groups) < len(seqs):
                        changed = True
                        seqs = set()
                        for key, rs in groups.items():
                            if len(rs) == 1:
                                seqs.add(rs[0]); continue
                            u = frozenset().union(*(r[part][pos] for r in rs))
                            p0 = key[part][:pos] + (u,) + key[part][pos + 1:]
                            seqs.add(key[:part] + (p0,) + key[part + 1:])
        out = [r for r in seqs]
        return sorted(out, key=lambda r: (-sum(map(len, r[:3])), str([sorted(x) for p in r[:3] for x in p]), r[3]))
    def cls(tok_set):
        """one position: a glyph, a named class or an inline class"""
        gs = [gl(t) if t.startswith("{") else G[t] for t in sorted(tok_set)]
        return gs[0] if len(gs) == 1 else "[" + " ".join(gs) + "]"
    def union(rows, size):
        """per position, every glyph used there"""
        return ["[" + " ".join(sorted({g for r in rows for g in r[k]})) + "]" for k in range(size)]
    def expand(t):
        return [cmap[ord(c)] for c in R.CLASSES[t[1:-1]] if ord(c) in cmap] if t[0] == "{" else [G[t]]
    def glyph_rows(seqs):
        return [[[g for t in pos for g in expand(t)] for pos in seq] for seq in seqs]

    # A format 1 subtable must stay below 64 KB, and one statement costs about
    # 10 + 2 * context + 6 * marked glyphs there.
    SUBTABLE_BYTES = 40000
    lookups = []
    def emit(prefix, blocks, header=(), split=False):
        """One lookup. `header` statements each get their own subtable; the blocks share
        glyph-keyed subtables, or get one subtable each when they contain classes (split)."""
        body = []
        for h in header:
            body += [h, "subtable;"]
        size = 0
        for blk in blocks:
            cost = sum(10 + 6 * x.count("'") + 2 * x.count(" ") for x in blk)
            if size and (split or size + cost > SUBTABLE_BYTES):
                body.append("subtable;"); size = 0
            body += blk; size += cost
            if split:
                body = body[:-len(blk)] + [y for x in blk for y in (x, "subtable;")][:-1]
        if body and body[-1] == "subtable;":
            body.pop()
        lookups.append((prefix, body))

    # RED: longest patterns first, so a specific rule paints before a shorter one can.
    # All patterns in a lookup have one length and the same L/R flags, so a single
    # blanket ignore ("a word character stands before / after") serves every rule.
    parsed = [(p, n, parse_flags(fl), "{" in fl) for p, n, fl in red]
    key = lambda r: (-len(r[0]), r[2]["L"], r[2]["R"], r[3])
    for (neg, left, right, has_class), grp in groupby(sorted(parsed, key=lambda r: key(r) + (r[0],)), key=key):
        grp = list(grp)
        pos = union([[[G[c]] for c in p] for p, *_ in grp], -neg)
        header = []
        if left:
            header.append(f"ignore sub @word {pos[0]}';")
        if right:
            header.append(f"ignore sub {pos[0]}' {' '.join(pos[1:])} @word;".replace("  ", " "))
        emit("R", [red_block(p, n, f) for p, n, f, _ in grp], header, split=has_class)
    # syllables no Korean text uses: painted wherever they stand
    never = [cmap[ord(c)] for c in R.IMPOSSIBLE if ord(c) in cmap]
    lookups.append(("R", ["sub [" + " ".join(never) + "]' lookup Paintr;"]))

    # GREEN: same idea; rows of one lookup agree on flags and context lengths.
    def green_sub(n, back, tg, look):
        x = f"sub {back} {tg[0]}' lookup {first_lookup('g', n)}" + "".join(f" {g}' lookup Paintg" for g in tg[1:])
        return " ".join(f"{x} {look};".split()).replace(" ;", ";")
    pools = {}      # (group or None, flags, back length, target+look length) -> [(note, row)]
    for gi, (name, n, pairs, ignores) in enumerate(green):
        for row in pairs:
            b, t, k, fl = row
            shape = (fl, len(tokens(b)) if "L" in fl else -1, len(tokens(t + k)) if "R" in fl else -1, "{" in b + k + t)
            pools.setdefault((gi if ignores else -1,) + shape, []).append((n, row))
    for (gi, fl, nb, nt, has_class), rows in sorted(pools.items(), key=lambda kv: kv[0]):
        header = []
        if gi >= 0:
            header = [" ".join(f"ignore sub {gl(b)} {' '.join(G[c] + chr(39) for c in t)} {gl(k)};".split()).replace(" ;", ";")
                      for b, t, k in green[gi][3]]
        rows = sorted(rows, key=lambda x: -sum(len(y) for y in x[1][:3]))
        if nb >= 0:
            pos = union(glyph_rows([[[c] for c in tokens(b)] + [[t[0]]] for _, (b, t, _, _) in rows]), nb + 1)
            header.append(f"ignore sub @word {' '.join(pos)}';")
        if nt >= 0:
            pos = union(glyph_rows([[[c] for c in tokens(t + k)] for _, (_, t, k, _) in rows]), nt)
            header.append(f"ignore sub {pos[0]}' {' '.join(pos[1:])} @word;".replace("  ", " "))
        blocks = []
        if has_class:
            by_note = {}
            for n, row in rows:
                by_note.setdefault(n, []).append(row)
            for n, rs in by_note.items():
                blocks += [[green_sub(n, " ".join(map(cls, b)), [cls(x) for x in t], " ".join(map(cls, k)))]
                           for b, t, k, _ in merge_guarded(rs)]
        else:
            blocks = [[green_sub(n, gl(b), [G[c] for c in t], gl(k))] for n, (b, t, k, _) in rows]
        emit("G", blocks, header, split=has_class)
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
        "red_by_category": {c: len(v) for c, v in R.RED_BY_CATEGORY.items()},
        "red_guards": guards,
        "green_groups": len(R.GREEN_GROUPS),
        "green_context_rules": green_pairs,
        "green_by_group": R.GREEN_GROUPS,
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
