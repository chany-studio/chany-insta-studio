"""릴스 자막 한 줄을 투명 PNG 로 만든다. 상자 없이 글자 + 얇은 테두리 + 부드러운 그림자.

사용법:
  python3 make_subtitle.py --brand brand/brand.json --text "이 장면이 30초 만에" --out sub_01.png [--accent "30초"] [--size 72]

- 한 줄만 만든다. 폭(가로 960px)을 넘으면 멈춘다 → 줄바꿈하지 말고 자막을 두 개로 나누세요.
- 편집할 때는 1080×1920 화면에서 자막 가운데가 늘 같은 높이에 오도록 올리세요(장면마다 위아래로 옮기지 않기).
"""
import argparse
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brandkit import font, hex_rgb, load_brand  # noqa: E402

MAX_W = 960


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--brand", required=True)
    ap.add_argument("--text", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--accent", default="")
    ap.add_argument("--size", type=int, default=72)
    a = ap.parse_args()

    if "\n" in a.text:
        sys.exit("[중단] 자막은 한 줄만 만듭니다. 두 개의 자막으로 나누세요.")
    b = load_brand(a.brand)
    f = font(b, "heavy", a.size)
    tw = ImageDraw.Draw(Image.new("RGBA", (4, 4))).textlength(a.text, font=f)
    if tw > MAX_W:
        sys.exit(f"[중단] 자막이 {int(tw)}px 로 너무 깁니다(최대 {MAX_W}px). 자막을 둘로 나누세요.")
    m = 30
    w, h = int(tw) + m * 2, int(a.size * 1.3) + m * 2
    stroke = max(2, round(a.size * 0.045))
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).text((m, m + round(a.size * 0.06)), a.text, font=f, fill=(0, 0, 0, 215),
                                stroke_width=stroke + 2, stroke_fill=(0, 0, 0, 215))
    txt = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(txt)
    white, acc, edge = hex_rgb(b["colors"]["light_text"]), hex_rgb(b["colors"]["accent"]), (8, 10, 16, 235)
    parts = a.text.split(a.accent, 1) if a.accent and a.accent in a.text else [a.text]
    segs = [(parts[0], white)] + ([(a.accent, acc), (parts[1], white)] if len(parts) == 2 else [])
    x = m
    for part, col in segs:
        d.text((x, m), part, font=f, fill=col, stroke_width=stroke, stroke_fill=edge)
        x += d.textlength(part, font=f)
    Image.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(9)), txt).save(a.out)
    print(f"완료 {a.out} ({w}×{h})")


if __name__ == "__main__":
    main()
