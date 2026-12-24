"""ProofKR rules (fast calt architecture).

RED   = fixed spelling mistakes: (wrong, correction, flags)
        flags: L = must start an eojeol, R = must end an eojeol,
               ^XY = must not be preceded by X/Y, $XY = must not be followed by X/Y
GREEN = context grammar: (name, correction, [(backtrack, marked_target), ...])
        fires only when the marked target is directly preceded (after one space, or
        inside the same eojeol) by one of the backtracks.
"""
import rules_kr as _old

# ---------------------------------------------------------------- RED
_DROP = {
    "어의가",        # 어의(御醫) = royal physician: "어의가 진맥했다" is correct
    "까스",          # 돈까스 is an accepted spelling
    "삼가하", "삼가해",  # keep only the explicit 삼가합니다/삼가하겠 forms
}
_FIXNOTE = {"안되서요": "안 돼서요"}

RED = []
_seen = set()
for w, fix, fl in _old.SPELLING:
    if w in _DROP or w in _seen or w == fix:
        continue
    _seen.add(w)
    RED.append((w, fix, fl))
for extra in [("문안하", "무난하", ""), ("문안한", "무난한", ""), ("문안하게", "무난하게", ""),
              ("문안합니다", "무난합니다", ""), ("않 되", "안 되", "L"), ("않 돼", "안 돼", "L"), ("않 된", "안 된", "L"), ("않 될", "안 될", "L"),
              ("않 됩", "안 됩", "L"), ("않 됐", "안 됐", "L"),
              ("안 돼다", "안 되다", ""), ("안 돼고", "안 되고", ""), ("안 돼면", "안 되면", ""),
              ("희안한", "희한한", ""), ("몇일", "며칠", "")]:
    if extra[0] not in _seen:
        _seen.add(extra[0]); RED.append(extra)
# "것같" -> require eojeol start (이것같이 / 그것같이 are correct)
RED = [(w, f, (fl + "L") if w == "것같" and "L" not in fl else fl) for w, f, fl in RED]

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
    forms(["정답", "문제", "답", "과녁", "퀴즈", "예상", "번호", "범인", "암호", "시험 문제"], obj=True),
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
    ["서로"] + forms(["의견", "성격", "생각", "입장", "관점", "방식", "취향", "스타일", "성향",
                     "견해", "처지", "환경", "문화", "풍습", "습관", "가치관"], subj=True),
    ["틀리", "틀린", "틀렸", "틀릴", "틀려", "틀림", "틀립"]))

# 가르치다 / 가리키다
g("가르치다→가리키다", "가리키다", cross(
    ["손가락으로", "손으로", "검지로", "방향을", "방향은", "방향도", "시계가", "시계는", "바늘이",
     "화살표가", "나침반이", "나침반의 바늘이", "시곗바늘이", "북쪽을", "남쪽을", "그쪽을",
     "이쪽을", "저쪽을"],
    ["가르치", "가르쳐", "가르쳤", "가르친", "가르칠", "가르침", "가르칩"]))

# 로서 / 으로써 : the cue is the noun itself, inside the same eojeol; mark only the suffix
_TAIL = ["", "는", "의", "서", "도", "만"]


def suffix_pairs(words, wrong):
    """wrong = '으로써' (role nouns, should be 로서) or '로서' (means nouns, should be 로써)."""
    out = []
    for w in dict.fromkeys(words):
        j = _jong(w[-1])
        vowel_like = j == 0 or j == 8
        if wrong == "으로써":
            suf = "로써" if vowel_like else "으로써"
        else:
            suf = "로서" if vowel_like else "으로서"
        out += [(w, suf + t) for t in _TAIL]
    return out


g("으로써→로서(자격)", "로서(자격)", suffix_pairs(_old._ROLES, "으로써"))
g("로서→로써(수단)", "로써(수단)", suffix_pairs(_old._MEANS, "로서"))

# -지 않- : auxiliary 않다 written 안 right after an eojeol ending in -지
g("-지 안-→-지 않-", "않았다", cross(["지"], _old.JI_AUX_WRONG))
