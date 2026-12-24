"""Karrot (당근) UX Writing linter rules for the KarrotWriting fonts.

Every rule is a tuple (pattern, note, category, flags):
  pattern   literal text to detect (surface rule, no wildcards)
  note      short Karrot-style suggestion drawn under the phrase (Notes font), 2-8 chars
  category  SEED Writing section the rule comes from
  flags     L = must start an eojeol (not preceded by Hangul/Latin/digit)
            R = must end an eojeol (not followed by Hangul/Latin/digit)
            D = range rule: the '~' must sit between digits (digit '~' digit)

Sources (fetched 2026-12-24):
  https://seed-design.io/llms/foundations/writing.txt
  https://seed-design.io/llms/foundations/voice-and-tone.txt
  https://seed-design.io/llms/foundations/international-design.txt
"""

RULES = [
    # ---- Honorifics: 존칭어 사용을 최소화해요 -------------------------------
    ("등록하실 수 있어요", "할 수 있어요", "honorifics", ""),   # SEED Don't 예시
    ("하실 수 있어요", "할 수 있어요", "honorifics", ""),
    ("하실 수 있습니다", "할 수 있어요", "honorifics", ""),
    ("하실 수 없어요", "할 수 없어요", "honorifics", ""),
    ("하실 수 없습니다", "할 수 없어요", "honorifics", ""),
    ("찾고 계신가요", "찾고 있나요", "honorifics", ""),        # SEED Don't 예시
    ("하고 계신가요", "하고 있나요", "honorifics", ""),
    ("계신가요", "있나요", "honorifics", ""),
    ("계시나요", "있나요", "honorifics", ""),
    ("하고 계세요", "하고 있어요", "honorifics", ""),
    ("고 계세요", "고 있어요", "honorifics", ""),
    ("등록하신", "등록한", "honorifics", ""),                  # SEED Don't 예시
    ("입력하신", "입력한", "honorifics", ""),
    ("선택하신", "선택한", "honorifics", ""),
    ("작성하신", "작성한", "honorifics", ""),
    ("구매하신", "구매한", "honorifics", ""),
    ("신청하신", "신청한", "honorifics", ""),
    ("설정하신", "설정한", "honorifics", ""),
    ("이용해주셔서", "고마워요", "honorifics", ""),
    ("이용해 주셔서", "고마워요", "honorifics", ""),
    ("확인해주시기", "확인해 주세요", "honorifics", ""),
    ("확인해 주시기", "확인해 주세요", "honorifics", ""),
    ("문의하시기", "문의해 주세요", "honorifics", ""),
    ("문의 주시기", "문의해 주세요", "honorifics", ""),
    ("되십니다", "돼요", "honorifics", ""),
    ("있으십니다", "있어요", "honorifics", ""),
    ("없으십니다", "없어요", "honorifics", ""),

    # ---- Familiar: 익숙한 단어, 기술 용어·한자어 지양 -----------------------
    ("대화가 불가능합니다", "대화할 수 없어요", "familiar", ""),  # SEED Don't 예시
    ("불가능합니다", "할 수 없어요", "familiar", ""),
    ("불가능해요", "할 수 없어요", "familiar", ""),
    ("불가합니다", "할 수 없어요", "familiar", ""),
    ("사용 불가", "쓸 수 없어요", "familiar", ""),
    ("이용 불가", "쓸 수 없어요", "familiar", ""),
    ("가능합니다", "할 수 있어요", "familiar", ""),             # SEED Don't 예시
    ("가능한 위치가 아니", "할 수 없는 위치", "familiar", ""),   # SEED Don't 예시
    ("권장합니다", "추천해요", "familiar", ""),
    ("지양해", "피해", "familiar", ""),
    ("기입해", "입력해", "familiar", ""),
    ("기입하", "입력하", "familiar", ""),
    ("존재하지 않", "없어요", "familiar", ""),
    ("유효하지 않", "올바르지 않아요", "familiar", ""),
    ("일치하지 않", "맞지 않아요", "familiar", ""),
    ("발생했습니다", "생겼어요", "familiar", ""),
    ("발생했어요", "생겼어요", "familiar", ""),
    ("오류가 발생", "문제가 생겼어요", "familiar", ""),

    # ---- User Actions: 처리·완료 대신 사용자의 행위 -------------------------
    ("작성을 완료했어요", "보냈어요", "user_actions", ""),       # SEED Don't 예시
    ("작성을 완료", "작성했어요", "user_actions", ""),
    ("등록이 완료", "등록됐어요", "user_actions", ""),
    ("변경이 완료", "바뀌었어요", "user_actions", ""),
    ("삭제가 완료", "삭제됐어요", "user_actions", ""),
    ("완료 처리", "완료", "user_actions", ""),
    ("삭제 처리", "삭제", "user_actions", ""),
    ("숨김 처리", "숨김", "user_actions", "L"),                 # SEED Don't 예시
    ("노출 처리", "노출", "user_actions", ""),

    # ---- 기술 용어·에러 용어 (Familiar / 에러 메시지) ------------------------
    ("서버 에러", "일시적 오류", "tech_error", ""),              # SEED Don't 예시
    ("서버에러", "일시적 오류", "tech_error", ""),
    ("서버 오류", "일시적 오류", "tech_error", ""),
    ("unknown error", "잠시 후 다시 시도", "tech_error", ""),    # SEED Don't 예시
    ("Unknown error", "잠시 후 다시 시도", "tech_error", ""),
    ("Unknown Error", "잠시 후 다시 시도", "tech_error", ""),
    ("네트워크 에러", "인터넷 연결 확인", "tech_error", ""),
    ("네트워크 오류", "인터넷 연결 확인", "tech_error", ""),
    ("시스템 장애", "일시적 오류", "tech_error", ""),
    ("시스템 오류", "일시적 오류", "tech_error", ""),
    ("500 에러", "일시적 오류", "tech_error", ""),
    ("에러 코드", "쉬운 말로", "tech_error", ""),
    ("404", "쉬운 말로", "tech_error", "LR"),

    # ---- Abbreviations: 축약어, 은어, 속어, 유행어 지양 ----------------------
    ("끌올", "끌어올리기", "abbreviations", "L"),                # SEED Don't 예시
    ("중거", "중고거래", "abbreviations", "LR"),
    ("직거", "직거래", "abbreviations", "LR"),
    ("택거", "택배거래", "abbreviations", "LR"),
    ("쿨거", "바로 거래", "abbreviations", "LR"),
    ("네고", "가격 제안", "abbreviations", "L"),
    ("사바사", "사람마다 달라요", "abbreviations", "LR"),
    ("갑분싸", "은어 지양", "abbreviations", "LR"),

    # ---- Active Sentences: 이중피동 ------------------------------------------
    ("보여지는", "보이는", "passive", ""),                      # SEED Don't 예시
    ("보여집니다", "보여요", "passive", ""),
    ("보여져요", "보여요", "passive", ""),
    ("보여졌다", "보였다", "passive", ""),
    ("보여질", "보일", "passive", ""),
    ("되어지는", "되는", "passive", ""),
    ("되어집니다", "돼요", "passive", ""),
    ("되어져요", "돼요", "passive", ""),
    ("만들어지는", "만드는", "passive", ""),
    ("불려지는", "불리는", "passive", ""),
    ("쓰여지는", "쓰이는", "passive", ""),
    ("잊혀지는", "잊히는", "passive", ""),
    ("잊혀진", "잊힌", "passive", ""),
    ("나눠지는", "나뉘는", "passive", ""),

    # ---- Numbers: 아라비아 숫자 ----------------------------------------------
    ("한 개를", "1개를", "numbers", "L"),                       # SEED Don't 예시
    ("한 개가", "1개가", "numbers", "L"),
    ("한 개의", "1개의", "numbers", "L"),
    ("한 개만", "1개만", "numbers", "L"),
    ("두 개", "2개", "numbers", "L"),
    ("세 개", "3개", "numbers", "L"),
    ("네 개", "4개", "numbers", "L"),
    ("하루에", "매일", "numbers", "L"),                         # SEED Don't 예시
    ("이틀", "2일", "numbers", "L"),                            # SEED Don't 예시
    ("사흘", "3일", "numbers", "L"),
    ("나흘", "4일", "numbers", "L"),

    # ---- Exclamation Marks: 반복 느낌표 --------------------------------------
    ("!!!", "느낌표 1개", "punctuation", ""),
    ("!!", "느낌표 1개", "punctuation", ""),
    ("???", "물음표 1개", "punctuation", ""),
    ("??", "물음표 1개", "punctuation", ""),

    # ---- International Design: 구간 표기는 Hyphen(-)으로 통일 ----------------
    ("~", "구간은 -", "range", "D"),

    # ---- 딱딱한 하십시오체 / 명령조 (해요체 권장) ----------------------------
    ("하십시오", "하세요", "formal", ""),
    ("확인 부탁드립니다", "확인해 주세요", "formal", ""),
    ("부탁드립니다", "부탁해요", "formal", ""),
    ("확인 부탁", "확인해 주세요", "formal", ""),
    ("바랍니다", "주세요", "formal", ""),
    ("진행해 주세요", "해 주세요", "formal", ""),
    ("진행해주세요", "해 주세요", "formal", ""),
]

# SEED Writing Do examples (and other natural Karrot copy) that must stay clean.
DO_EXAMPLES = [
    "상대방과 대화할 수 없어요.",
    "동네인증을 할 수 없는 위치예요.",
    "죄송합니다. 일시적으로 서비스를 사용할 수 없어요. 잠시 후 다시 시도해주세요.",
    "최대 2개의 글을 등록할 수 있어요.",
    "혹시 자전거를 찾고 있나요?",
    "보리엄마님, 꿈돌이님과 거래 어떠셨나요?",
    "보리엄마님, 사고 싶은 물품의 키워드를 등록해보세요.",
    "보리엄마님이 당근 1개를 보냈어요.",
    "끌어올리기는 매일 5회까지 할 수 있어요.",
    "보리엄마님이 참외죠아님의 댓글을 좋아해요.",
    "닉네임은 한 달에 한 번만 변경할 수 있어요.",
    "잠깐만요! (보리엄마님에게만 보이는 메시지입니다.)",
    "잠깐만요! (보리엄마님만 보는 메시지입니다.)",
    "거래 후기를 보냈어요.",
    "보리엄마님의 게시글 모두 2일 뒤에 숨겨질 거예요.",
    "채팅으로 거래하기",
    "잠깐만요, 혹시 지금 대화가 불쾌하지는 않으셨나요? 상대방이 거래와 관련 없는 대화를 시도하면, 당근 팀에게 신고해주세요!",
    "거래 약속을 깜박하지는 않으셨나요? 약속을 잘 지키는 따뜻한 이웃이 되어보세요.",
    "주소가 공유되었네요! 당근마켓은 택배거래보다 직거래를 권장해요. 직거래할 때는 누구나 찾기 쉽고 안전한 공공장소가 좋아요",
    "슬기맘님은 지금 첫 거래를 하고 있어요. 당근마켓 이용이 다소 서툴터라도 따뜻하게 환영해주세요.",
    "지금 역삼동 근처 주민들과 중고 직거래를 시작해보세요. 내가 쓰지 않는 물건이 누군가에게는 필요한 물건일 수 있어요!",
    "예약중",
    "거래를 약속하셨나요? \"티슈 케이스..\" 글을 [예약중]으로 바꿔보세요.",
    "예약 중일 때는 채팅할 수 없어요.",
    # extra natural sentences that share letters with rules
    "중고거래로 자전거를 직거래했어요. 택배거래도 가능해요.",
    "이벤트 기간은 1-5일, 시간은 10:00-18:00이에요.",
    "안녕하세요, 당근이에요~ 반가워요~",
    "한 달에 한 번, 한 사람이 한 개씩? 아니요, 1개씩이에요.",
    "숨겨진 게시글은 다시 보일 거예요. 잊힌 물건도 다시 찾아보세요.",
    "가격 제안을 받고 끌어올리기를 했어요.",
]

# SEED Writing Don't examples (must be marked).
DONT_EXAMPLES = [
    "상대방과 대화가 불가능합니다.",
    "동네인증 가능한 위치가 아니에요.",
    "서버 에러 / unknown error 등 [장애상황/기술용어]",
    "최대 2개의 글을 등록하실 수 있어요.",
    "혹시 자전거를 찾고 계신가요?",
    "보리엄마님이 당근 한 개를 보냈어요.",
    "끌올은 사용자마다 하루에 최대 5회까지 가능합니다.",
    "잠깐만요! (보리엄마님에게만 보여지는 메시지입니다.)",
    "거래 후기 작성을 완료했어요.",
    "보리엄마님이 등록하신 게시물은 이틀 후에 숨김 처리돼요.",
]
