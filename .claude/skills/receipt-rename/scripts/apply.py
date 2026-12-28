"""manifest.json 대로 Raw 영수증을 Output 에 새 이름으로 저장한다.

manifest 항목 형식:
  {"source": "4.jpg", "box": [left, top, right, bottom] 또는 null,
   "user": "홍길동", "date": "261228", "approval": "00987654" 또는 "NA",
   "amount": 41800, "place": "세탁소"}
box 는 이미지 크기 대비 비율(0~1). null 이면 원본을 그대로 복사한다.
"""
import argparse
import json
import re
import shutil
import sys
from pathlib import Path

from PIL import Image

# 파일명에 쓸 수 없는 문자와 공백
INVALID_CHARS = re.compile(r'[\\/:*?"<>|\s]')


def clean(text):
    return INVALID_CHARS.sub("", str(text))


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
    args = parser.parse_args()

    entries = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    raw_dir, out_dir = Path(args.raw), Path(args.out)
    out_dir.mkdir(exist_ok=True)

    # 하나라도 틀리면 아무것도 저장하지 않는다
    problems = []
    for i, e in enumerate(entries):
        if not (raw_dir / e["source"]).is_file():
            problems.append(f"[{i}] {e['source']}: 원본 없음")
        problems += [f"[{i}] {e['source']}: {msg}" for msg in validate(e)]
    if problems:
        print("\n".join(problems), file=sys.stderr)
        sys.exit(1)

    taken = set()
    for e in entries:
        src = raw_dir / e["source"]
        stem = "_".join(clean(e[k]) for k in ("user", "date", "approval", "amount", "place"))
        dest = unique_path(out_dir, stem, src.suffix, taken)
        save(src, dest, e.get("box"))
        print(f"{e['source']}\t-> {dest.name}")


if __name__ == "__main__":
    main()
