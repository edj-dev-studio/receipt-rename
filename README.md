# receipt-rename

영수증 사진을 보고 파일 이름을 영수증 내용으로 바꿔 주는 [Claude Code](https://claude.com/claude-code) 스킬입니다.

`Raw` 폴더에 영수증 사진을 넣고 Claude Code에 "영수증 정리해줘"라고 하면, Claude가 사진을 하나씩 읽어 아래 형식의 이름으로 `Output` 폴더에 저장합니다. 원본은 건드리지 않습니다.

```
사용자_사용일자_승인번호_금액_사용처.jpg

예) 홍길동_261228_00987654_41800_세탁소.jpg
```

## 파일명 규칙

| 칸 | 값 | 없을 때 |
|---|---|---|
| 사용자 | 사진 위에 손글씨나 글자로 덧붙인 이름 | `NoName` |
| 사용일자 | 결제일 `YYMMDD` | — |
| 승인번호 | 카드 승인번호, 숫자만 | `NA` |
| 금액 | 부가세 포함 총 결제금액, 숫자만 | — |
| 사용처 | 업종을 알면 `식당`, `커피숍`, `세탁소` 같은 업종명 | 영수증의 상호명 |

- 사진 한 장에 영수증이 여러 개 있으면 영수증마다 잘라서 따로 저장합니다.
- 이름이 겹치면 뒤에 `_2`, `_3`을 붙입니다.
- 사용처는 상호명보다 구매 품목으로 판단합니다. 예를 들어 상호가 안경원이어도 커피를 샀다면 `커피숍`입니다.

자세한 판단 기준은 [`.claude/skills/receipt-rename/SKILL.md`](.claude/skills/receipt-rename/SKILL.md)에 있습니다.

## 준비물

- Git
- Python 3 + Pillow (`python -m pip install Pillow`)
- Claude Code (Claude 계정 필요)

Git이나 Python이 설치되어 있지 않은 Windows PC라면 [`환경설정_가이드.txt`](환경설정_가이드.txt)를 따라 처음부터 설치하면 됩니다.

## 사용법

```powershell
git clone https://github.com/edj-dev-studio/receipt-rename.git
cd receipt-rename
mkdir Raw, Output    # 처음 한 번만
# Raw 폴더에 영수증 사진(jpg, png)을 넣는다
claude
```

Claude Code가 열리면 이렇게 요청합니다.

```
영수증 정리해줘
```

작업이 끝나면 Claude가 `원본 → 새 이름` 표를 보여 주고, 흐려서 확신하기 어려운 값은 따로 알려 줍니다.

## 구성

```
.claude/skills/receipt-rename/
├── SKILL.md          # 스킬 설명: 파일명 규칙, 판단 기준, 작업 순서
└── scripts/
    ├── apply.py      # manifest.json 대로 Output 에 저장 (값 형식 검사, 영수증 자르기)
    └── zoom.py       # 흐린 글씨를 읽기 위해 이미지 일부를 확대
환경설정_가이드.txt     # Windows 처음 설치 가이드
```

`apply.py`는 저장하기 전에 모든 값의 형식을 검사합니다. 하나라도 틀리면 아무것도 저장하지 않습니다.

## 개인정보

영수증 사진에는 이름, 카드 승인번호, 금액이 들어 있습니다. 그래서 `Raw`, `Output` 폴더는 `.gitignore`로 저장소에서 빠져 있습니다. 이 폴더의 파일은 커밋하지 마세요.
