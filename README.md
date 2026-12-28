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
| 사용자 | 사진 위에 손글씨나 글자로 덧붙인 이름. 없으면 카드번호로 [`cards.csv`](#카드-주인-목록-cardscsv)에서 찾은 이름 | `NoName` |
| 사용일자 | 결제일 `YYMMDD` | — |
| 승인번호 | 카드 승인번호, 숫자만 | `NA` |
| 금액 | 부가세 포함 총 결제금액, 숫자만 | — |
| 사용처 | 업종을 알면 `식당`, `커피숍`, `세탁소` 같은 업종명 | 영수증의 상호명 |

- 사진 한 장에 영수증이 여러 개 있으면 영수증마다 잘라서 따로 저장합니다.
- 단, 승인번호가 같은 전표들은 결제 1건으로 보고 금액을 합쳐 파일 하나로 저장합니다. 배달의민족(우아한형제들)처럼 음식값과 배달팁 전표가 따로 나오는 경우입니다.
- 이름이 겹치면 뒤에 `_2`, `_3`을 붙입니다.
- 사용처는 상호명보다 구매 품목으로 판단합니다. 예를 들어 상호가 안경원이어도 커피를 샀다면 `커피숍`입니다.

## 카드 주인 목록 (cards.csv)

영수증에 이름이 안 적혀 있으면 결제한 카드번호로 사용자를 찾습니다. 프로젝트 폴더에 `cards.csv`를 만들어 두세요.

```powershell
copy cards.sample.csv cards.csv
```

```csv
card,name
00229877,홍길동
```

- `card`는 카드번호 **뒤 8자리**, `name`은 파일명에 쓸 이름입니다.
- 영수증 카드번호는 `1111-2222-****-987*`처럼 일부가 가려져 있습니다. 가려진 자리는 빼고, 보이는 숫자(3자리 이상)가 모두 같을 때만 같은 카드로 봅니다.
- 맞는 사람이 여럿이거나 없으면 `NoName`으로 두고, 결과에서 따로 알려 줍니다.
- 사진 위에 쓴 이름과 카드 주인이 다르면 사진 위 이름을 씁니다.
- 엑셀이 앞자리 0을 떼어 내도(`229877`) 8자리로 채워 비교합니다.
- 이 파일은 Claude가 직접 읽지 않고 스크립트(`apply.py`)가 읽습니다. 사람이 많아져도 토큰이 더 들지 않습니다.

`cards.csv`에는 카드번호와 이름이 들어 있어서 `.gitignore`로 저장소에서 빠져 있습니다. 저장소에는 양식 파일 `cards.sample.csv`만 있습니다.

## 자세한 규칙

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
copy cards.sample.csv cards.csv   # 처음 한 번만, 카드 주인 목록 작성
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
    ├── apply.py      # manifest.json 대로 Output 에 저장 (값 형식 검사, 영수증 자르기, 카드번호로 사용자 찾기)
    └── zoom.py       # 흐린 글씨를 읽기 위해 이미지 일부를 확대
cards.sample.csv       # 카드 주인 목록 양식 (복사해서 cards.csv 로 사용)
환경설정_가이드.txt     # Windows 처음 설치 가이드
```

`apply.py`는 저장하기 전에 모든 값의 형식을 검사합니다. 하나라도 틀리면 아무것도 저장하지 않습니다.

## 개인정보

영수증 사진에는 이름, 카드 승인번호, 금액이 들어 있습니다. 그래서 `Raw`, `Output` 폴더와 `cards.csv`는 `.gitignore`로 저장소에서 빠져 있습니다. 이 파일들은 커밋하지 마세요.
