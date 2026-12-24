"""ProofKR rules, assembled for build.py.

RED   = fixed spelling mistakes: (wrong, correction, flags)
        flags: L = must start an eojeol, R = must end an eojeol,
               ^XY = must not be preceded by X/Y, $XY = must not be followed by X/Y
GREEN = context grammar: (name, correction, [(backtrack, marked_target), ...])
        fires only when the marked target is directly preceded (after one space, or
        inside the same eojeol) by one of the backtracks.
"""
import rules_kr as _old
import rules_red
import rules_red3
import rules_red3s
import rules_green
import rules_green3
import rules_green3v
import rules_lexicon
import rules_guards

# ---------------------------------------------------------------- RED
# Later duplicates lose; a rule whose pattern is already contained in an unguarded
# rule stays, because longer patterns run first and carry a better correction.
RED_BY_CATEGORY, _seen = {}, set()
for _cat, _rules in rules_red.CATEGORIES.items():
    for _r in _rules:
        if _r[0] == _r[1].replace("‿", ""):
            continue
        if _r[0] in rules_guards.FLAGS:
            _r = (_r[0], _r[1], rules_guards.FLAGS[_r[0]])
        elif _r[0] in rules_guards.DROP:
            continue
        if _r[0] not in _seen:
            _seen.add(_r[0])
            RED_BY_CATEGORY.setdefault(_cat, []).append(_r)
# v3 word lists; any item that contains an unguarded rule would be marked anyway
_plain = {r[0] for rs in RED_BY_CATEGORY.values() for r in rs if not r[2]}
def _new(p):
    return not any(p[i:j] in _plain for i in range(len(p)) for j in range(i + 1, len(p) + 1))
for _cat, _rules in (("비표준어", rules_lexicon.NONSTANDARD), ("사이시옷", rules_lexicon.SAISIOT),
                     ("부사(-이/-히)", rules_lexicon.ADVERBS), ("두벌식 오타", rules_lexicon.TYPOS)):
    for _r in _rules:
        if _r[0] in rules_guards.FLAGS:
            _r = (_r[0], _r[1], rules_guards.FLAGS[_r[0]])
        if _r[0] not in _seen and _r[0] not in rules_guards.DROP and _new(_r[0]):
            _seen.add(_r[0])
            RED_BY_CATEGORY.setdefault(_cat, []).append(_r)
RED = [r for rs in RED_BY_CATEGORY.values() for r in rs]

# single syllables that no Korean text uses: one class rule each, marked without a note
IMPOSSIBLE = [c for c in rules_lexicon.IMPOSSIBLE if c not in _plain]

# ---------------------------------------------------------------- GREEN
_P = ["을", "를", "은", "는", "이", "가", "도", "만"]


def _jong(ch):
    return (ord(ch) - 0xAC00) % 28


def forms(nouns, obj=False, subj=False, bare=True, extra=()):
    """Noun + agreeing particles (을/를, 은/는, 이/가 chosen by batchim)."""
    out = []
    for n in dict.fromkeys(nouns):
        j = _jong(n[-1]) != 0
        if bare:
            out.append(n)
        if obj:
            out.append(n + ("을" if j else "를"))
        if subj:
            out += [n + ("은" if j else "는"), n + ("이" if j else "가")]
        out += [n + p for p in ("도", "만")] if (obj or subj) else []
        out += [n + p for p in extra]
    return list(dict.fromkeys(out))


GREEN = []


def g(name, fix, pairs):
    GREEN.append((name, fix, list(dict.fromkeys(pairs))))


def cross(backs, targets):
    return [(b + " ", t) for b in backs for t in targets]


# 맞추다 / 맞히다
g("맞추다→맞히다", "맞히다", cross(
    forms(["정답", "문제", "답", "과녁", "퀴즈", "예상", "범인", "시험 문제"], obj=True),
    ["맞추", "맞춰", "맞췄", "맞춘", "맞출", "맞춥"]))

# 결제 / 결재
g("결제→결재", "결재", cross(
    forms(["서류", "품의", "품의서", "기안", "기안서", "보고서", "기획안", "결재 서류"], obj=True)
    + ["상사에게", "부장님께", "팀장님께", "사장님께", "과장님께", "이사님께", "대표님께",
       "윗선에", "상사한테", "부장님에게", "팀장님에게", "사장님에게", "결재권자에게"],
    ["결제"]))

# 낳다 / 낫다
g("낳다→낫다", "낫다", cross(
    forms(["감기", "병", "상처", "기침", "열", "통증", "상태", "몸살", "독감", "두통", "배탈",
           "증상", "염증", "골절", "화상"], subj=True) + ["훨씬"],
    ["낳"]))

# 붙이다 / 부치다
g("붙이다→부치다", "부치다", cross(
    forms(["편지", "택배", "소포", "짐", "우편", "엽서", "원고", "안건"], obj=True)
    + forms(["부침개", "파전", "빈대떡", "김치전"], obj=True),
    ["붙이", "붙여", "붙였", "붙인", "붙일", "붙입"]))

# 틀리다 / 다르다
g("틀리다→다르다", "다르다", cross(
    ["서로"] + forms(["의견", "성격", "취향", "스타일", "성향",
                     "환경", "문화", "풍습", "습관", "가치관"], subj=True),
    ["틀리", "틀린", "틀렸", "틀릴", "틀려", "틀림", "틀립"]))

# 가르치다 / 가리키다
g("가르치다→가리키다", "가리키다", cross(
    ["손가락으로", "손으로", "검지로", "방향을", "방향은", "방향도", "시계가", "시계는", "바늘이",
     "화살표가", "나침반이", "나침반의 바늘이", "시곗바늘이", "북쪽을", "남쪽을", "그쪽을",
     "이쪽을", "저쪽을"],
    ["가르치", "가르쳐", "가르쳤", "가르친", "가르칠", "가르침", "가르칩"]))

# 로서 / 으로써 : the cue is the noun itself, inside the same eojeol; mark only the suffix
_TAIL = ["", "는", "의", "서", "도", "만"]


def suffix_pairs(words, wrong, tail=None):
    """wrong = '으로써' (role nouns, should be 로서) or '로서' (means nouns, should be 로써)."""
    out = []
    for w in dict.fromkeys(words):
        j = _jong(w[-1])
        vowel_like = j == 0 or j == 8
        if wrong == "으로써":
            suf = "로써" if vowel_like else "으로써"
        else:
            suf = "로서" if vowel_like else "으로서"
        out += [(w, suf + t) for t in tail or _TAIL]
    return out


g("으로써→로서(자격)", "로서(자격)", suffix_pairs(_old._ROLES, "으로써"))

# -지 않- : auxiliary 않다 written 안 right after an eojeol ending in -지
g("-지 안-→-지 않-", "않았다", cross(["지"], _old.JI_AUX_WRONG))

# ---------------------------------------------------------------- v2 groups
# GREEN entry = (group, note, [(back, target, look, flags)], [ignore (back, target, look)])
# cues that are part of a longer word or a different sense
_V1_IGNORES = {
    "-지 안-→-지 않-": [(b + " ", t, k) for b in ("까지", "단지", "육지", "수지", "둔지", "부지", "편지", "아지", "버지", "거지",
                                             "돼지", "바지", "처지", "미지", "반지", "가지", "기지", "현지", "토지", "휴지")
                      for t, k in (("안지", ""), ("안으", ""), ("안을", ""), ("안고", ""), ("안아", ""), ("안았", ""), ("안는", ""), ("안음", ""), ("안길", ""))
                      if (b, t) != ("가지", "안았")]
                     + [("지 ", "안으", "로")],
    "맞추다→맞히다": [("답을 ", "맞춰", " 보"), ("답을 ", "맞추", "어 보"), ("서로 답을 ", "맞추", ""), ("과 답을 ", "맞추", ""), ("와 답을 ", "맞추", ""),
                 ("와 답을 ", "맞춰", ""), ("과 답을 ", "맞춰", "")],
    "가르치다→가리키다": [(b, t, "") for b in ("자기 손으로 ", "생활 방향을 ", "제 손으로 ", "내 손으로 ")
                  for t in ("가르쳐", "가르친", "가르쳤", "가르치", "가르칠")],
}
GREEN = [(n, fix, [(b, t, "", "") for b, t in ps], _V1_IGNORES.get(n, [])) for n, fix, ps in GREEN]
# "생각이 틀리다" alone can mean "the idea is wrong"; with 서로 it is a comparison
for _i, (_n, _fix, _ps, _ig) in enumerate(GREEN):
    if _n == "틀리다→다르다":
        _more = [(f"서로 {_a}{_j} ", _t, "", "") for _a, _j in (("생각", "이"), ("생각", "은"), ("입장", "이"), ("입장", "은"),
                 ("방식", "이"), ("방식", "은"), ("관점", "이"), ("관점", "은"), ("견해", "가"), ("견해", "는"), ("처지", "가"), ("처지", "는"))
                 for _t in ("틀리", "틀린", "틀렸", "틀릴", "틀려", "틀림", "틀립")]
        GREEN[_i] = (_n, _fix, _ps + _more, _ig)
CLASSES = rules_green.CLASSES
for _name, _rows in rules_green.RULES.items():
    _notes = {}
    for _note, _b, _t, _k, _fl in _rows:
        _notes.setdefault(_note, []).append((_b, _t, _k, _fl))
    for _note, _ps in _notes.items():
        GREEN.append((_name, _note, list(dict.fromkeys(_ps)), rules_green.IGNORES.get(_name, [])))
GREEN_GROUPS = {}
for _n, _, _ps, _ in GREEN:
    GREEN_GROUPS[_n] = GREEN_GROUPS.get(_n, 0) + len(_ps)
