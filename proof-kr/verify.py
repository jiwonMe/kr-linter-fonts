#!/usr/bin/env python3
"""HarfBuzz verification for ProofKR / ProofKRNotes.
Output notation: ~red~ = spelling mark, _green_ = context-grammar mark, «note» = inline note."""
import sys
from pathlib import Path
import uharfbuzz as hb
from fontTools.ttLib import TTFont
import rules_proof as R
import verify_corpus as C

ROOT = Path(__file__).resolve().parent


class Shaper:
    def __init__(self, path):
        self.font = hb.Font(hb.Face(hb.Blob.from_file_path(str(path))))
        f = TTFont(path)
        self.order = f.getGlyphOrder()
        self.notes = {}
        fea = Path(path).parent.parent / ("features_" + Path(path).stem + ".fea")

    def run(self, text, calt=True):
        buf = hb.Buffer(); buf.add_str(text); buf.guess_segment_properties()
        hb.shape(self.font, buf, {"calt": calt})
        names = [self.order[i.codepoint] for i in buf.glyph_infos]
        clusters = [i.cluster for i in buf.glyph_infos]
        adv = sum(p.x_advance for p in buf.glyph_positions)
        zero = all(p.x_advance == 0 for n, p in zip(names, buf.glyph_positions) if n.startswith("nl."))
        return names, clusters, adv, zero

    def spans(self, text, calt=True):
        """returns list of (start, end, colour, has_note) in character offsets"""
        names, clusters, adv, zero = self.run(text, calt)
        res = []
        for k, (n, c) in enumerate(zip(names, clusters)):
            col = None
            if ".fr" in n: col = "r"
            elif ".fg" in n: col = "g"
            if col is None:
                continue
            later = [x for x in clusters[k + 1:] if x > c]
            end = min(later) if later else len(text)
            res.append([c, end, col, ".n" in n and n.rsplit(".n", 1)[-1].isdigit()])
        return res, adv, zero

    def annotate(self, text, calt=True):
        sp, adv, zero = self.spans(text, calt)
        marks = {}
        for s, e, col, note in sp:
            for i in range(s, e):
                marks[i] = col
        out, cur = "", None
        for i, ch in enumerate(text):
            m = marks.get(i)
            if m != cur:
                if cur: out += "~" if cur == "r" else "_"
                if m: out += "~" if m == "r" else "_"
                cur = m
            out += ch
            for s, e, col, note in sp:
                if note and s == i:
                    out += "«note»"
        if cur: out += "~" if cur == "r" else "_"
        return out

    def colors(self, text):
        sp, _, _ = self.spans(text)
        return "".join(sorted(set(c for *_, c, _ in [(a, b, c) for a, b, c, d in sp])))

    def width(self, text, calt=True):
        return self.run(text, calt)[2]


RED_CASES = [
    "나는 안되요 그렇게 하면.", "몇일 동안 금새 끝났고 어의없게 역활을 설레임으로 착각했다.",
    "희안하게 일일히 따지더니 오랫만에 건들이더라.", "웬지 왠만하면 곰곰히 생각해 보고 깨끗히 정리하자.",
    "어쨋든 어짜피는 늦었고 몇년 동안 설겆이를 했다.", "김치찌게와 된장찌게와 육계장을 먹었다.",
    "됬다고 말했지만 되요? 되서 그런지 돼고 나서 뵈요.", "않되는 일이고 않해 본 일이다.",
    "있슴 없슴 했슴 눈쌀을 찌푸렸다.", "일이 문안하게 끝났다.", "않 된다.", "안 돼다.",
]
GREEN_BAD = [
    ("정답을 맞추다.", "맞추"), ("문제를 맞췄다.", "맞췄"), ("과녁을 맞추다.", "맞추"), ("답을 맞추다.", "맞추"),
    ("서류를 결제했다.", "결제"), ("품의를 결제 올렸다.", "결제"), ("기안을 결제 받았다.", "결제"), ("상사에게 결제 받았다.", "결제"),
    ("감기가 낳았다.", "낳"), ("병이 낳았다.", "낳"), ("상처가 낳았다.", "낳"), ("훨씬 낳은 선택이다.", "낳"),
    ("편지를 붙였다.", "붙였"), ("택배를 붙였다.", "붙였"), ("소포를 붙였다.", "붙였"), ("안건을 붙였다.", "붙였"), ("부침개를 붙였다.", "붙였"),
    ("서로 틀리다.", "틀리"), ("의견이 틀린다.", "틀린"), ("성격이 틀리다.", "틀리"), ("서로 생각이 틀리다.", "틀리"),
    ("손가락으로 가르쳤다.", "가르쳤"), ("방향을 가르친다.", "가르친"), ("시계가 가르치는 방향", "가르치"),
    ("학생으로써 책임을 다했다.", "으로써"), ("개발자로써 일한다.", "로써"), ("대표로써 인사했다.", "로써"),
    ("부모로써 할 일", "로써"), ("교사로써 가르친다.", "로써"), ("시민으로써 투표한다.", "으로써"),
    ("대화로서 해결한다.", "로서"), ("노력으로서 이루었다.", "으로서"), ("실력으로서 증명했다.", "으로서"),
    ("가지 안았다.", "안았"), ("먹지 안았다.", "안았"), ("하지 안았다.", "안았"), ("보지 안았다.", "안았"),
    ("오지 안았다.", "안았"), ("되지 안았다.", "안았"),
]
CLEAN = [
    "시간을 맞추다.", "눈높이를 맞추다.", "퍼즐을 맞추다.", "카드로 결제했다.", "비용을 결제했다.",
    "아이를 낳았다.", "결과를 낳았다.", "스티커를 붙였다.", "이름표를 붙였다.", "답이 틀리다.",
    "계산이 틀리다.", "학생을 가르쳤다.", "수학을 가르쳤다.", "학생으로서 책임을 다했다.", "개발자로서 일한다.",
    "노력으로써 이루었다.", "대화로써 해결한다.", "가지 않았다.", "안 갔다.", "안 된다.", "어제 일이 잘 됐다.",
    "어의가 진맥을 했다.", "이것같이 좋은 날은 없다.", "황금새를 보았다.", "돈을 벌었다.",
    # everyday Korean
    "오늘 아침에 커피를 마시고 회사에 갔다.", "내일은 친구와 영화를 보러 갈 예정이다.",
    "이 책은 정말 재미있어서 하룻밤 만에 다 읽었다.", "서울의 겨울은 춥지만 공기가 맑다.",
    "우리는 어제 회의에서 새로운 계획을 논의했다.", "고양이가 창가에서 햇볕을 쬐고 있다.",
    "점심으로 김치찌개를 먹었는데 정말 맛있었다.", "그 문제는 생각보다 어렵지 않았다.",
    "주말에 가족과 함께 등산을 다녀왔다.", "선생님께서 학생들에게 숙제를 내주셨다.",
    "비가 와서 우산을 챙겨 나왔다.", "동생은 요즘 피아노를 열심히 배우고 있다.",
    "이 식당은 가격이 저렴하고 서비스가 좋다.", "나는 매일 아침 삼십 분씩 걷는다.",
    "그 영화는 많은 관객의 사랑을 받았다.", "새로운 스마트폰을 사고 싶다.",
    "어머니는 정원에 꽃을 심으셨다.", "기차가 정시에 도착했다.", "우리는 서로 다른 의견을 존중해야 한다.",
    "그는 오랜만에 고향에 내려갔다.", "그녀는 왠지 오늘은 기분이 좋아 보였다.",
    "회의 자료를 미리 준비해 두었다.", "아이들이 운동장에서 뛰어놀고 있다.",
    "며칠 동안 비가 와서 며칠째 집에만 있었다.", "역할을 나누어 일을 했다.",
]


CLEAN = list(dict.fromkeys(CLEAN + C.CLEAN))

EXTRA = [t for d in (C.RED_BY_CATEGORY, C.GREEN_BY_GROUP) for cs in d.values() for t, _ in cs]

def covered(sh, text, target, colour, notes):
    """target must carry the given colour, nothing outside it another one, and the note must show"""
    sp, _, _ = sh.spans(text)
    a = text.index(target); b = a + len(target)
    inside = [x for x in sp if x[0] < b and x[1] > a]
    marked = {i for s, e, *_ in sp for i in range(s, e)}
    while b in marked: b += 1              # a longer rule may run past the target
    while a - 1 in marked: a -= 1
    inside = [x for x in sp if x[0] < b and x[1] > a]
    return (bool(inside) and any(x[2] == colour for x in inside)
            and all(x[0] < b and x[1] > a for x in sp)
            and (not notes or any(x[3] for x in inside)))

def recall(sh, notes, fails):
    print("-- recall by red category")
    for cat, cases in C.RED_BY_CATEGORY.items():
        miss = [t for t, w in cases if not covered(sh, t, w, "r", notes)]
        fails += miss
        print(f"{cat}: {len(cases) - len(miss)}/{len(cases)}  (rules: {len(R.RED_BY_CATEGORY[cat])})", *miss)
    print("-- recall by green group")
    n = hit = 0
    for grp in R.GREEN_GROUPS:
        cases = C.GREEN_BY_GROUP.get(grp)
        if not cases:
            fails.append(f"no test case: {grp}"); print("NO CASE", grp); continue
        miss = [t for t, w in cases if not (covered(sh, t, w, "g", notes) or covered(sh, t, w, "r", False) and (t, w) in C.RED_OK)]
        fails += miss
        n += len(cases); hit += len(cases) - len(miss)
        if miss: print("MISS", grp, miss)
    print(f"green: {hit}/{n} in {len(R.GREEN_GROUPS)} groups")

def main():
    ok_all = True
    for fname in ("ProofKR.ttf", "ProofKRNotes.ttf"):
        p = ROOT / "dist" / fname
        if not p.exists():
            continue
        sh = Shaper(p)
        notes = "Notes" in fname
        fails = []
        print(f"===== {fname}")
        print("-- red spelling (must be red)")
        for t in RED_CASES:
            sp, _, _ = sh.spans(t)
            hit = any(c == "r" for _, _, c, _ in sp)
            runs = []
            for s_, e_, c_, n_ in sorted(sp):
                if runs and runs[-1][1] == s_:
                    runs[-1][1] = e_
                else:
                    runs.append([s_, e_, n_])
            note_ok = (not notes) or (bool(runs) and all(r_[2] for r_ in runs))
            if not (hit and note_ok): fails.append(t)
            print(("OK  " if hit and note_ok else "MISS"), sh.annotate(t))
        print("-- green context errors (target must be green)")
        for t, tgt in GREEN_BAD:
            sp, _, _ = sh.spans(t)
            greens = [t[s:e] for s, e, c, _ in sp if c == "g"]
            reds = [t[s:e] for s, e, c, _ in sp if c == "r"]
            marked = "".join(greens)
            hit = bool(greens) and all(ch in tgt for ch in marked) and not reds
            runs = []
            for s_, e_, c_, n_ in sorted(sp):
                if runs and runs[-1][1] == s_:
                    runs[-1][1] = e_
                else:
                    runs.append([s_, e_, n_])
            note_ok = (not notes) or (bool(runs) and all(r_[2] for r_ in runs))
            if not (hit and note_ok): fails.append(t)
            print(("OK  " if hit and note_ok else "MISS"), sh.annotate(t))
        recall(sh, notes, fails)
        print("-- clean sentences (must have 0 marks)")
        fp = 0
        for t in CLEAN:
            sp, _, _ = sh.spans(t)
            bad = bool(sp)
            fp += bad
            if bad: print("FP  ", sh.annotate(t))
        print(f"clean false positives: {fp}/{len(CLEAN)}")
        print("-- calt off: no marks, identical widths; notes zero-width")
        off_bad = wid_bad = zw_bad = 0
        for t in RED_CASES + [x for x, _ in GREEN_BAD] + CLEAN + EXTRA:
            if sh.spans(t, calt=False)[0]: off_bad += 1
            if sh.width(t, True) != sh.width(t, False): wid_bad += 1
            if not sh.run(t)[3]: zw_bad += 1
        print(f"calt-off marked: {off_bad}, width changed by calt: {wid_bad}, note glyphs with nonzero advance: {zw_bad}")
        ok = not fails and fp == 0 and off_bad == 0 and wid_bad == 0 and zw_bad == 0
        ok_all &= ok
        print(f"failures: {fails}")
        print("RESULT", "PASS" if ok else "FAIL")
    return ok_all


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
