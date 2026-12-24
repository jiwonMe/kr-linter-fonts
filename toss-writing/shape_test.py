#!/usr/bin/env python3
"""HarfBuzz shaping tests for TossWriting / TossWritingNotes."""
import json
import sys
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"


class Shaper:
    def __init__(self, path):
        self.font = hb.Font(hb.Face(hb.Blob.from_file_path(str(path))))
        f = TTFont(path)
        self.order = f.getGlyphOrder()
        self.cmap = f.getBestCmap()

    def glyphs(self, text, calt=True):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.font, buf, {"calt": calt})
        return [(self.order[i.codepoint], i.cluster) for i in buf.glyph_infos]

    def marked(self, text, calt=True):
        """Return text with flagged spans in [brackets]."""
        gs = self.glyphs(text, calt)
        out, run = [], ""
        for idx, (n, c) in enumerate(gs):
            nxt = gs[idx + 1][1] if idx + 1 < len(gs) else len(text)
            seg = text[c:nxt] if nxt > c else ""
            if ".flag" in n:
                run += seg
            else:
                if run:
                    out.append("[" + run + "]")
                    run = ""
                out.append(seg)
        if run:
            out.append("[" + run + "]")
        return "".join(out)

    def notes(self, text):
        return [n for n, _ in self.glyphs(text) if ".flag.n" in n]

    def flagged_count(self, text):
        return sum(1 for n, _ in self.glyphs(text) if ".flag" in n)


# (Don't sentence, expected marked span substrings)
DONTS = [
    ("지금 바로 확인해 주세요.", ["지금 바로"]),
    ("바로 지금 신청하세요.", ["바로 지금"]),
    ("보다 더욱 편리한 서비스", ["보다 더욱"]),
    ("더욱 더 쉽게 관리해요", ["더욱 더"]),
    ("간편하게 송금할 수 있어요", ["간편하게"]),
    ("손쉽게 대출을 비교해요", ["손쉽게"]),
    ("다양한 혜택을 받아보세요", ["다양한 혜택"]),
    ("특별한 혜택이 있어요", ["특별한 혜택"]),
    ("최적의 상품을 추천해요", ["최적의"]),
    ("비밀번호를 직접 입력해 주세요", ["직접 입력해"]),
    ("개인정보를 안전하게 보호해요", ["안전하게 보호"]),
    ("미리 사전에 알려드려요", ["미리 사전에"]),
    ("다시 재설정해 주세요", ["다시 재"]),
    ("약 100% 성공했어요", ["약 100%"]),
    ("결제가 성공적으로 완료되었습니다.", ["성공적으로 완료"]),
    ("정상적으로 처리되었습니다.", ["정상적으로 처리"]),
    ("불필요한 단계를 줄였어요", ["불필요한"]),
    ("앞으로 받을 배당금", ["앞으로 받을"]),
    ("잠시만 기다려 주십시오.", ["십시오"]),
    ("확인해 주시기 바랍니다.", ["바랍니다"]),
    ("확인 부탁드립니다.", ["부탁드립니다"]),
    ("해당 계좌는 이체가 불가합니다.", ["불가합니다"]),
    ("지금은 이용이 불가능합니다.", ["불가능합니다"]),
    ("여기서 결제 가능합니다.", ["가능합니다"]),
    ("심사가 진행됩니다.", ["진행됩니다"]),
    ("본인 인증을 진행해 주세요.", ["진행해 주세요"]),
    ("포인트가 제공됩니다.", ["제공됩니다"]),
    ("쿠폰을 제공합니다.", ["제공합니다"]),
    ("오류가 발생했습니다.", ["발생했습니다"]),
    ("세션이 만료되었습니다.", ["만료되었습니다"]),
    ("아래 내용을 확인하시기 바랍니다.", ["확인하시기"]),
    ("앱을 이용하시기 바랍니다.", ["이용하시기"]),
    ("고객센터로 문의하시기 바랍니다.", ["문의하시기"]),
    ("자세한 내용은 도움말을 참조하세요.", ["참조하세요"]),
    ("보안에 유의하세요.", ["유의하세요"]),
    ("서비스 점검 안내드립니다.", ["안내드립니다"]),
    ("결과를 알려드립니다.", ["알려드립니다"]),
    ("잔액이 부족하여 결제가 불가합니다.", ["불가합니다"]),
    ("김토스님은 회원이 되십니다.", ["되십니다"]),
    ("등록된 계좌가 있으십니다.", ["있으십니다"]),
    ("이용 내역이 없으십니다.", ["없으십니다"]),
    ("여기에서 확인하실 수 있습니다.", ["하실 수 있습니다"]),
    ("여기에서 확인하실 수 있어요.", ["하실 수 있어요"]),
    ("보유하신 쿠폰을 확인해요", ["보유하신"]),
    ("선택하신 상품이에요", ["선택하신"]),
    ("입력하신 정보를 확인해요", ["입력하신"]),
    ("등록하신 카드로 결제해요", ["등록하신"]),
    ("신청하신 대출을 확인해요", ["신청하신"]),
    ("결제하신 내역이에요", ["결제하신"]),
    ("화면에 보여지는 금액", ["보여지는"]),
    ("잔액이 보여집니다.", ["보여집니다"]),
    ("문제가 발생되어지는 경우", ["되어지는"]),
    ("새로운 계좌가 만들어지는 과정", ["만들어지는"]),
    ("이 기능은 간편결제라고 불려지는 서비스예요", ["불려지는"]),
    ("자주 쓰여지는 표현", ["쓰여지는"]),
    ("잊혀지는 기억", ["잊혀지는"]),
    ("본인 확인이 필요합니다.", ["확인이 필요"]),
    ("집 주소 입력이 필요합니다.", ["입력이 필요"]),
    ("약관 동의가 필요합니다.", ["동의가 필요"]),
    ("수취인 정보를 입력하세요", ["수취인"]),
    ("송금인 이름을 확인하세요", ["송금인"]),
    ("이름을 기입해 주세요", ["기입해"]),
    ("수수료 관련 고지 사항", ["고지"]),
    ("이 계좌는 이체 불가 상태예요", ["이체 불가"]),
    ("출금 가능 금액을 확인해요", ["출금 가능 금액"]),
    ("잔액 부족으로 결제하지 못했어요", ["잔액 부족"]),
    ("잔액부족", ["잔액부족"]),
    ("결제금액보다 모자라요", ["결제금액보다 모자라"]),
    ("서버 에러가 발생했어요", ["서버 에러"]),
    ("네트워크 오류가 생겼어요", ["네트워크 오류"]),
    ("생체 인증에 실패했어요.", ["인증에 실패"]),
    ("유효하지 않은 계좌번호 입니다.", ["유효하지 않"]),
    ("비밀번호가 일치하지 않아요", ["일치하지 않"]),
    ("요청이 처리되었습니다.", ["처리되었습니다"]),
    ("송금이 완료되었습니다.", ["완료되었습니다"]),
    ("결제에 실패하였습니다.", ["실패하였습니다"]),
    ("알 수 없는 종류의 신분증입니다.", ["알 수 없는 종류"]),
    ("은행명이 올바르지 않습니다.", ["은행명"]),
    ("축하해요!!", ["!!"]),
    ("정말 감사합니다!!!", ["!!!"]),
    ("이게 뭐죠??", ["??"]),
    ("요청한 값이 부족하거나 올바르지 않습니다.", ["습니다"]),
]

# Toss Do rewrites / natural Toss-style copy: must produce zero flags.
DOS = [
    "지금 확인해 주세요.",
    "더 편리한 서비스",
    "쉽게 대출을 비교해요",
    "받을 배당금",
    "금액 직접 입력하기",
    "다음 달 이자 미리 내기",
    "개인정보를 보호해요",
    "1% 이자를 매달 받을 수 있어요.",
    "잠시만 기다려 주세요.",
    "확인해 주세요.",
    "확인 부탁해요.",
    "해당 계좌는 돈을 보낼 수 없어요.",
    "지금은 이용할 수 없어요.",
    "여기서 결제할 수 있어요.",
    "심사하고 있어요.",
    "본인 인증을 해 주세요.",
    "포인트가 쌓여요.",
    "오류가 생겼어요.",
    "기간이 만료된 신분증이에요",
    "자세한 내용은 도움말을 참고하세요.",
    "보안에 주의하세요.",
    "서비스 점검을 알려드려요.",
    "결과를 알려드려요.",
    "김토스님은 회원이에요.",
    "등록된 계좌가 있어요.",
    "이용 내역이 없어요.",
    "여기에서 확인할 수 있어요.",
    "선택한 상품이에요",
    "입력한 정보를 확인해요",
    "등록한 카드로 결제해요",
    "신청한 대출을 확인해요",
    "화면에 보이는 금액",
    "잔액이 보여요.",
    "집 주소를 확인해주세요",
    "계좌번호를 다시 확인해주세요",
    "은행 이름을 다시 확인해주세요",
    "받는 분 정보를 입력하세요",
    "보내는 분 이름을 확인하세요",
    "이름을 입력해 주세요",
    "잔액이 모자라요",
    "잠시 후 다시 시도해 주세요",
    "인터넷 연결을 확인해 주세요",
    "다시 인증해 주세요",
    "비밀번호가 맞지 않아요",
    "송금이 완료됐어요.",
    "결제에 실패했어요.",
    "신용점수는 만 19세 이상부터 확인할 수 있어요.",
    "생체 인증 정보에 문제가 생겼어요",
    "김토스님, 갚느라 고생 많으셨어요! 신용 점수가 달라졌는지 확인해보세요.",
    "지난밤 나스닥 4% 상승한 이유는?",
    "다음에 할까요?",
    "축하해요!",
    "토스증권 계좌는 한도 없이 이자를 매달 받을 수 있어요.",
    "돈이 안전하게 들어왔어요.",
    "전화번호만 취소할 수 있어요",
    "인터넷 연결에 문제가 있어요.",
    "다시 시도",
    "토스는 사용자에게 필요한 정보를 쉽고 친절하게 알려줘요.",
    "계좌번호를 누르면 복사가 돼요.",
    "가능하면 오늘 안에 보내 주세요.",
    "진행 상황을 알려드려요.",
    "광고성 정보가 다시 표시되지 않도록 설정했어요.",
]


def main():
    results = {}
    ok_all = True
    for name in ("TossWriting", "TossWritingNotes"):
        sh = Shaper(DIST / f"{name}.ttf")
        fails = []
        for text, expect in DONTS:
            m = sh.marked(text)
            miss = [e for e in expect if f"[{e}" not in m and not any(
                e in seg for seg in [s.split("]")[0] for s in m.split("[")[1:]])]
            if "[" not in m or miss:
                fails.append((text, m, miss))
        fp = []
        for text in DOS:
            m = sh.marked(text)
            if "[" in m:
                fp.append((text, m))
        off = [t for t, _ in DONTS if "[" in sh.marked(t, calt=False)]
        notes_ok = None
        if name.endswith("Notes"):
            notes_ok = sum(1 for t, _ in DONTS if sh.notes(t))
        results[name] = {
            "dont_cases": len(DONTS),
            "dont_failures": fails,
            "do_cases": len(DOS),
            "do_false_positives": fp,
            "calt_off_marked": off,
            "dont_with_notes": notes_ok,
        }
        ok_all &= not fails and not fp and not off
        print(f"== {name}: Don't {len(DONTS) - len(fails)}/{len(DONTS)} matched, "
              f"Do false positives {len(fp)}/{len(DOS)}, calt-off marked {len(off)}"
              + (f", notes drawn on {notes_ok}/{len(DONTS)} Don'ts" if notes_ok is not None else ""))
        for f in fails:
            print("  MISS", f)
        for f in fp:
            print("  FP  ", f)
        for t, _ in DONTS[:0]:
            pass
    if "-v" in sys.argv:
        sh = Shaper(DIST / "TossWriting.ttf")
        for t, _ in DONTS:
            print("  ", sh.marked(t))
    (ROOT / "shape_results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2))
    print("ALL OK" if ok_all else "FAILURES")


if __name__ == "__main__":
    main()
