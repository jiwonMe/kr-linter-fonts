"""Loads the generated word lists in lexicon/ (see lexicon/README.md for how they were made)."""
from pathlib import Path

DIR = Path(__file__).resolve().parent / "lexicon"

def _items(name):
    for line in (DIR / name).read_text().splitlines():
        if not line.startswith("#"):
            yield from line.split()

def load(name, flags=""):
    out = []
    for item in _items(name):
        body, _, fl = item.partition("/")
        wrong, right = body.split(">")
        out.append((wrong.replace("_", " "), right.replace("_", " "), fl or flags))
    return out

NONSTANDARD = load("nonstandard.txt")
SAISIOT = load("saisiot.txt", "L")
ADVERBS = load("adverbs.txt")
TYPOS = load("typos.txt")
IMPOSSIBLE = sorted({c for x in _items("impossible.txt") for c in x})   # syllables that are always a typo

# syllables that may stand before these letters inside a real word (노을, 바늘 ...), found in the dictionary
JOSA_EXCEPT = {
    "을": "가고규기내녀노니레로루리마매모무미부새서세수아애어에우위유이자저제주지치타태투표화",
    "를": "견길단들량력록름막민벨병블숙약역원육장직행형환활",
    "는": "갉갋감갖갚걷겠겪겯겼곪곯곱굳굶굻굽궂긁긋긷깁깃깎꺾꼲꼽꽂꿇끊끓끗낚남낫낳넘넣녹놓눅눋눕늙늦님닦닫닮닳닺닿덖덮돋돕듣듬딛딪땋뚫뜯릊릍막맞맟맡맺먹멎묵묶묻뭇믿밌및박받밝밞밟밧밭뱉벋벗볶뵙붇붓붙빅빗빚빻뺏뻗뽑뿜삭삶삼석섞속솎솟숙숫식싣쌓썩쏟쑵씹씻안앉않앍앓암앗았얹얻얽업없었엎엮였옥옭옮옵욱웃웇웠읊익읽잃입잇있잊잡잣잦적접젓젖졌좆좇죽준줍짊집짓짖짙짚쫍쫒쫓쭙찍찢찧찾쳤축컫톺핥했홅훑흩",
    "와": "감강객경곤괵국궁금남농독동들망면몽반벽병봉빈산선숙슬신심안앗앙액양언연옥운원일작잠장전정중짐집천청측침한협횡"
}
