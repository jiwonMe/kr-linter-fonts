# Korean Linter Fonts

**JavaScript 없이 폰트만으로 동작하는 한국어 린터 폰트 모음** — ProofKR · KarrotWriting · TossWriting

🔗 **Live demo:** https://jiwonme.github.io/kr-linter-fonts/
([ProofKR](https://jiwonme.github.io/kr-linter-fonts/#proof) · [KarrotWriting](https://jiwonme.github.io/kr-linter-fonts/#karrot) · [TossWriting](https://jiwonme.github.io/kr-linter-fonts/#toss))

모든 폰트는 [Pretendard](https://github.com/orioncactus/pretendard) Regular v1.3.9(SIL OFL 1.1)를 바탕으로 하며, OpenType `GSUB calt`(문맥 대체)와 `COLR/CPAL`(컬러 레이어)만으로 규칙에 걸리는 표현에 물결 밑줄을 긋습니다. 각 폰트의 **Notes** 버전은 밑줄 아래에 교정 제안을 폭 0 글리프로 그려 넣어 줄 배치가 밀리지 않습니다.

| 폰트 | 용도 | 밑줄 색 | 규칙 | 파일 (woff2) |
|---|---|---|---|---|
| **ProofKR** / ProofKR Notes | 한국어 맞춤법 + 문맥 문법 | 맞춤법 <span style="color:#DC2626">빨강 #DC2626</span>, 문맥 문법 <span style="color:#15803D">초록 #15803D</span> | 빨강 2,929개(맞춤법 1,150 · 외래어 843 · 띄어쓰기 663 · 이중 피동 273), 초록 67개 그룹 12,072개 문맥 조합(맞추/맞히, 결제/결재, 로서/로써, 에요/예요, 율/률, 열/렬, 되/돼, 든/던, 채/체, 벌리다/벌이다 등) | 910 KB / 1,006 KB |
| **KarrotWriting** / KarrotWriting Notes | 당근 SEED Design UX Writing 가이드 위반 표현 | <span style="color:#FF6F0F">주황 #FF6F0F</span> | 112개 규칙(존칭어, 한자어·딱딱한 표현, 이중피동, 기술·에러, 숫자, 처리·완료, 축약어, 하십시오체, 문장부호, 구간 ~), 교정 제안 81종 | 785 KB / 795 KB |
| **TossWriting** / TossWriting Notes | 토스 UX Writing 원칙 위반 표현 | <span style="color:#0064FF">파랑 #0064FF</span> | 122개 규칙(해요체·하십시오체, 쉬운 금융·IT 용어, 잡초 뽑기, 피동·번역투, 과도한 높임, 문장부호) | 783 KB / 795 KB |

## Screenshots

### ProofKR — 맞춤법(빨강) + 문맥 문법(초록)
![ProofKR preview](docs/images/proof-preview.png)

### KarrotWriting — 당근 SEED UX Writing(주황)
![KarrotWriting preview](docs/images/karrot-preview.png)

### TossWriting — 토스 UX Writing(파랑)
![TossWriting preview](docs/images/toss-preview.png)

## 사용법

### 웹

```css
@font-face {
  font-family: "ProofKRNotes";
  src: url("/fonts/ProofKRNotes.woff2") format("woff2");
  font-display: swap;
}
.editor {
  font-family: "ProofKRNotes", sans-serif;
  font-feature-settings: "calt" 1; /* 기본값 */
  line-height: 2.4;               /* 교정어가 들어갈 아래 여백 */
}
```

`font-feature-settings: "calt" 0;` 으로 밑줄을 끌 수 있습니다. 밑줄만 필요하면 Notes가 붙지 않은 버전(`ProofKR`, `KarrotWriting`, `TossWriting`)을 쓰세요.

### Figma / 데스크톱 앱

[`docs/fonts/`](docs/fonts/)의 `.ttf` 파일을 설치한 뒤 텍스트 레이어의 폰트를 해당 이름으로 바꾸면 됩니다. Notes 버전에서는 교정어가 글자 아래쪽에 그려지므로 줄 간격(line height)을 넉넉하게(약 200% 이상) 주세요.

## 빌드

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cd proof-kr && python build.py && python verify.py          # ProofKR, ProofKRNotes
cd ../karrot-writing && python build.py && python shape_test.py
cd ../toss-writing && python build.py && python shape_test.py
```

빌드 스크립트는 저장소 루트의 `source/`에 Pretendard v1.3.9가 없으면 공식 릴리스 zip에서 자동으로 내려받습니다. 결과물은 각 폴더의 `dist/`에 생성됩니다. 배포용 사본은 `docs/fonts/`에 한 벌만 둡니다.

## 저장소 구조

```
proof-kr/         build.py, rules_proof.py(통합), rules_red.py, rules_green.py,
                  rules_guards.py(예외), rules_kr.py, verify.py, verify_corpus.py
karrot-writing/   build.py, rules_karrot.py, shape_test.py
toss-writing/     build.py, rules_toss.py, shape_test.py
docs/             GitHub Pages 루트
  index.html      통합 데모 (탭: #proof, #karrot, #toss)
  fonts/          6 × .woff2 + 6 × .ttf
  images/         README 미리보기
  OFL.txt
```

## 한계

- 규칙 사전에 들어 있는 표현만 잡습니다. 일반적인 맞춤법 검사기나 문체 교정기를 대체하지 않습니다.
- ProofKR의 문맥 규칙은 앞뒤에 정해진 단서가 있을 때만 동작합니다. 단서가 없거나 뜻을 알아야 하는 오류는 놓칩니다.
- 붙여 써도 되는 표현(`할만하다`, `아는척하다` 등, 한글 맞춤법 제47항)은 표시하지 않습니다.
- `calt`를 지원하지 않거나 끄는 환경에서는 밑줄이 표시되지 않습니다.

## 크레딧 & 고지

- 폰트: [Pretendard](https://github.com/orioncactus/pretendard) © Kil Hyung-jin, SIL Open Font License 1.1 ([docs/OFL.txt](docs/OFL.txt))
- 아이디어·구조 참고: [context-dot-dev/slopsans](https://github.com/context-dot-dev/slopsans), [samschooler/geist-proof](https://github.com/samschooler/geist-proof)
- 가이드 출처: [당근 SEED Design · Writing](https://seed-design.io/foundations/writing), [토스의 8가지 라이팅 원칙들](https://toss.tech/article/8-writing-principles-of-toss)
- 형제 프로젝트: [SlopSans KR](https://github.com/jiwonMe/slopsans-kr) ([데모](https://jiwonme.github.io/slopsans-kr/))
- **KarrotWriting과 TossWriting은 공개 가이드를 참고해 만든 독립적인 실험용 프로토타입이며, 당근(Karrot) 및 토스(Toss)와 제휴·후원·승인 관계가 없습니다.**

## 라이선스

코드·데모: MIT · 폰트 파일: SIL OFL 1.1 (Pretendard 수정본). [LICENSE](LICENSE) 참고.
