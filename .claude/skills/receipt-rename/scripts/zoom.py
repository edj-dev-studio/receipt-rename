"""영수증 이미지의 일부를 잘라 확대 저장한다. 글씨가 작거나 흐릿할 때 읽기용."""
import argparse

from PIL import Image


def main():
    parser = argparse.ArgumentParser(description="이미지 일부를 잘라 확대")
    parser.add_argument("image")
    parser.add_argument("out")
    # 범위는 이미지 크기 대비 비율(0~1)
    parser.add_argument("--top", type=float, default=0.0)
    parser.add_argument("--bottom", type=float, default=1.0)
    parser.add_argument("--left", type=float, default=0.0)
    parser.add_argument("--right", type=float, default=1.0)
    parser.add_argument("--scale", type=float, default=3.0)
    args = parser.parse_args()

    img = Image.open(args.image)
    w, h = img.size
    box = (int(w * args.left), int(h * args.top), int(w * args.right), int(h * args.bottom))
    part = img.crop(box)
    part = part.resize((int(part.width * args.scale), int(part.height * args.scale)), Image.LANCZOS)
    part.convert("RGB").save(args.out)
    print(f"{args.out} {part.size}")


if __name__ == "__main__":
    main()
