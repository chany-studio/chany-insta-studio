# Chany's Insta Studio

인스타그램 협찬·광고 콘텐츠를 만드는 과정을 그대로 담은 Claude Code 플러그인입니다.
실제로 AI 도구 광고 캠페인을 여러 번 제작하면서 다듬은 순서와 검수 기준을, **주제와 디자인만 바꿔서** 누구나 쓸 수 있게 정리했습니다.

```
공지 분석 → 레퍼런스 → 릴스 기획·생성·편집 → 썸네일 → 캐러셀 → 캡션·자동 DM → 검수 → 납품
```

**사용 설명서:** https://chany-studio.github.io/chany-insta-studio/

## 들어 있는 것

| 스킬 | 하는 일 |
|---|---|
| `insta-setup` | 처음 한 번. 계정 주제·계정명·말투·디자인(프리셋·색·글꼴)·고정 CTA 를 질문 카드로 정해 `brand/` 폴더를 만듭니다 |
| `insta-campaign` | 캠페인 하나를 공지 접수부터 납품까지 순서대로 이끌고, 진행 기록과 검수표를 관리합니다 |
| `insta-reel` | 9:16 릴스 — 첫 화면 훅, 대본, 장면 구성, AI 소재 생성, 한 줄 자막 편집 |
| `insta-carousel` | 4:5 캐러셀 7장(표지 → 기능 5장 → CTA)을 잡지 편집 틀로 그립니다. 영상 카드·사진 카드 둘 다 |
| `insta-thumbnail` | 9:16 릴스 커버. 로고 → 한 줄 → 큰 두 줄 훅 → 장면 → 계정명 |
| `insta-caption` | 결과로 시작하는 캡션, 고정 CTA, 해시태그, 프롬프트 원문을 담은 자동 DM |

캐러셀·썸네일·자막은 스크립트가 직접 그립니다. 글이 디자인 틀을 넘치면 글자를 줄이는 대신 멈추고 어느 줄이 넘쳤는지 알려 줍니다.

## 디자인 바꾸기

`insta-setup` 에서 프리셋을 고르고, 원하면 색·글꼴·로고를 덮어씁니다.

| 프리셋 | 느낌 |
|---|---|
| `dark-editorial` | 어두운 표지, 미색 종이, 파란 강조 — 잡지 편집 디자인 |
| `light-magazine` | 흰 종이, 검은 글자, 빨간 강조 — 밝은 생활 잡지 |
| `warm-pastel` | 베이지 종이, 짙은 갈색 글자, 코랄 강조 — 뷰티·푸드·라이프스타일 |

설정은 프로젝트 폴더의 두 파일에 저장됩니다.

```
brand/
  brand.json   계정명, 제호, 색, 글꼴, 로고, CTA, 해시태그
  voice.md     말투, 독자, 피할 표현, 발음 규칙
  logo.png     (있으면)
  fonts/       (따로 쓰고 싶은 글꼴 파일이 있으면)
```

## 설치

Claude Code 에서:

```
/plugin marketplace add chany-studio/chany-insta-studio
/plugin install chany-insta-studio@chany-insta-studio
```

그리고 작업할 폴더에서 이렇게 말하면 시작합니다.

```
인스타 브랜드 설정부터 해 줘
```

### 필요한 것

- Python 3 와 Pillow: `pip3 install pillow`
- ffmpeg: macOS 는 `brew install ffmpeg`
- 글꼴: 기본은 [Wanted Sans](https://github.com/wanteddev/wanted-sans) (무료). 없으면 Pretendard → Noto Sans KR → 시스템 글꼴 순서로 대신 그리고 알려 줍니다.
- AI 소재 생성: 힉스필드(Higgsfield) 연결을 기본으로 안내하고, 없으면 가진 도구(미드저니, 클링, 런웨이 등)로 같은 순서를 따르게 안내합니다.

## 스크립트만 따로 쓰기

```bash
python3 plugins/chany-insta-studio/scripts/render_carousel.py --brand brand/brand.json --spec carousel.json --out out/carousel
python3 plugins/chany-insta-studio/scripts/render_thumbnail.py --brand brand/brand.json --spec thumbnail.json --out out/thumbnail.png
python3 plugins/chany-insta-studio/scripts/make_subtitle.py --brand brand/brand.json --text "자막 한 줄" --out sub.png
python3 plugins/chany-insta-studio/scripts/check_delivery.py delivery/ --max-mb 30
```

입력 예시는 `plugins/chany-insta-studio/templates/` 에 있습니다.

## 라이선스

MIT
