"""manifest.json 대로 Raw 영수증을 Output 에 새 이름으로 저장한다.

manifest 항목 형식:
  {"source": "4.jpg", "box": [left, top, right, bottom] 또는 null,
   "user": "홍길동" 또는 "NoName", "card": "1111-2222-****-987*" 또는 null,
   "date": "261228", "approval": "00987654" 또는 "NA",
   "amount": 41800, "place": "세탁소"}
box 는 이미지 크기 대비 비율(0~1). null 이면 원본을 그대로 복사한다.
user 는 사진 위에 사람이 덧붙인 이름만 쓴다. 없으면 NoName.
card 는 영수증에 찍힌 카드번호를 가린 글자(*) 까지 그대로 쓴다.

사용자 결정 순서:
  1. user 가 NoName 이 아니면 그 이름 (카드 매핑 이름과 다르면 알림)
  2. NoName 이면 cards.csv 에서 card 로 찾은 이름
  3. 둘 다 없으면 NoName

cards.csv: 첫 줄 card,name. card 는 카드번호 뒤 8자리.
엑셀에서 앞자리 0 이 빠졌어도 8자리로 채워 비교한다.
영수증의 가려진 자리(*)는 건너뛰고, 보이는 숫자가 MIN_KNOWN 자리 이상
모두 같을 때만 같은 카드로 본다.
"""
import argparse
import csv
import json
import re
import shutil
import sys
from pathlib import Path

from PIL import Image

# 파일명에 쓸 수 없는 문자와 공백
INVALID_CHARS = re.compile(r'[\\/:*?"<>|\s]')
# 카드번호 비교에 쓰는 뒤 자리 수와, 그중 최소한 보여야 하는 숫자 수
CARD_DIGITS = 8
MIN_KNOWN = 3


def clean(text):
    return INVALID_CHARS.sub("", str(text))


def card_tail(text):
    """영수증 카드번호에서 뒤 8자리를 뽑는다. 가려진 자리는 '*'."""
    chars = re.sub(r"[^0-9*xX●]", "", str(text))
    chars = re.sub(r"[xX●]", "*", chars)
    return chars[-CARD_DIGITS:].rjust(CARD_DIGITS, "*")


def load_cards(path):
    """cards.csv 를 {뒤8자리: 이름} 으로 읽는다. 파일이 없으면 None."""
    if not path.is_file():
        return None
    for encoding in ("utf-8-sig", "cp949"):
        try:
            text = path.read_text(encoding=encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        sys.exit(f"{path}: UTF-8 이나 CP949 로 읽을 수 없음")

    cards, problems = {}, []
    for n, row in enumerate(csv.DictReader(text.splitlines()), start=2):
        card = re.sub(r"\D", "", row.get("card") or "")
        name = clean(row.get("name") or "")
        if not card and not name:
            continue  # 빈 줄
        if not card or len(card) > CARD_DIGITS or not name:
            problems.append(f"{path.name} {n}행: card 는 숫자 {CARD_DIGITS}자리 이하, name 필수")
            continue
        card = card.zfill(CARD_DIGITS)  # 엑셀이 떼어낸 앞자리 0 복구
        if card in cards and cards[card] != name:
            problems.append(f"{path.name} {n}행: {card} 가 {cards[card]} 와 {name} 에 중복")
        cards[card] = name
    if problems:
        sys.exit("\n".join(problems))
    return cards


def match_card(tail, cards):
    """가려진 자리를 빼고 보이는 숫자가 모두 같은 카드의 이름 목록."""
    known = [(i, c) for i, c in enumerate(tail) if c.isdigit()]
    if len(known) < MIN_KNOWN:
        return []
    names = {name for card, name in cards.items() if all(card[i] == c for i, c in known)}
    return sorted(names)


def resolve_user(entry, cards):
    """최종 사용자 이름과, 사용자에게 알릴 말을 돌려준다."""
    user = clean(entry.get("user") or "NoName")
    card = entry.get("card")
    if not card or cards is None:
        return user, None

    tail = card_tail(card)
    if sum(c.isdigit() for c in tail) < MIN_KNOWN:
        return user, f"카드 {tail} 는 보이는 숫자가 {MIN_KNOWN}자리 미만이라 찾지 않음 → {user}"
    names = match_card(tail, cards)
    if len(names) > 1:
        return user, f"카드 {tail} 와 맞는 사람이 여럿({', '.join(names)}) → {user}"
    if not names:
        if user == "NoName":
            return user, f"카드 {tail} 를 cards.csv 에서 못 찾음 → NoName"
        return user, None
    if user == "NoName":
        return names[0], f"카드 {tail} → {names[0]}"
    if names[0] != user:
        return user, f"손글씨 이름({user})과 카드 주인({names[0]})이 다름 → {user}"
    return user, None


def validate(entry):
    """항목 값이 규칙에 맞는지 확인하고, 틀린 점 목록을 돌려준다."""
    errors = []
    if not re.fullmatch(r"\d{6}", str(entry.get("date", ""))):
        errors.append("date 는 YYMMDD 6자리 숫자")
    if not re.fullmatch(r"\d+|NA", str(entry.get("approval", ""))):
        errors.append("approval 은 숫자 또는 NA")
    if not re.fullmatch(r"\d+", str(entry.get("amount", ""))):
        errors.append("amount 는 숫자만")
    if not clean(entry.get("user", "")):
        errors.append("user 비어 있음 (없으면 NoName)")
    if not clean(entry.get("place", "")):
        errors.append("place 비어 있음")
    card = entry.get("card")
    if card is not None and not re.search(r"\d", str(card)):
        errors.append("card 에 숫자가 없음 (안 보이면 null)")
    return errors


def unique_path(out_dir, stem, ext, taken):
    """같은 이름이 있으면 _2, _3 을 붙인다."""
    candidate = out_dir / f"{stem}{ext}"
    n = 2
    while candidate.exists() or candidate.name in taken:
        candidate = out_dir / f"{stem}_{n}{ext}"
        n += 1
    taken.add(candidate.name)
    return candidate


def save(src, dest, box):
    if box is None:
        shutil.copy2(src, dest)
        return
    img = Image.open(src)
    w, h = img.size
    left, top, right, bottom = box
    part = img.crop((int(w * left), int(h * top), int(w * right), int(h * bottom)))
    if dest.suffix.lower() in (".jpg", ".jpeg"):
        part.convert("RGB").save(dest, quality=95)
    else:
        part.save(dest)


def main():
    parser = argparse.ArgumentParser(description="manifest 대로 영수증 저장")
    parser.add_argument("manifest")
    parser.add_argument("--raw", default="Raw")
    parser.add_argument("--out", default="Output")
    parser.add_argument("--cards", default="cards.csv", help="카드 뒤 8자리-이름 매핑 CSV")
    args = parser.parse_args()

    entries = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    raw_dir, out_dir = Path(args.raw), Path(args.out)

    # 하나라도 틀리면 아무것도 저장하지 않는다
    problems = []
    for i, e in enumerate(entries):
        if not (raw_dir / e["source"]).is_file():
            problems.append(f"[{i}] {e['source']}: 원본 없음")
        problems += [f"[{i}] {e['source']}: {msg}" for msg in validate(e)]
    if problems:
        print("\n".join(problems), file=sys.stderr)
        sys.exit(1)

    cards = load_cards(Path(args.cards))
    if cards is None and any(e.get("card") for e in entries):
        print(f"알림: {args.cards} 가 없어 카드번호로 사용자를 찾지 않음")

    out_dir.mkdir(exist_ok=True)
    taken = set()
    for e in entries:
        src = raw_dir / e["source"]
        user, note = resolve_user(e, cards)
        values = [user] + [clean(e[k]) for k in ("date", "approval", "amount", "place")]
        dest = unique_path(out_dir, "_".join(values), src.suffix, taken)
        save(src, dest, e.get("box"))
        print(f"{e['source']}\t-> {dest.name}" + (f"\t({note})" if note else ""))


if __name__ == "__main__":
    main()
