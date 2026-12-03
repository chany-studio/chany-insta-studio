"""9:16 릴스 썸네일(1080×1920)을 그린다.

사용법:
  python3 render_thumbnail.py --brand brand/brand.json --spec thumbnail.json --out out/thumbnail.png

위에서 아래로: 파트너 로고 → 짧은 한 줄 → 큰 두 줄 훅 → 장면 → 계정명.
결과 옆에 작게 줄인 미리보기(_120px.png)도 만든다. 프로필 격자에서 읽히는지 그 파일로 확인하세요.
글자 레이어는 매번 같은 좌표로 그리므로, 배경 사진만 바꿔 다시 그려도 글자 자리는 그대로입니다.
"""
import argparse
import json
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brandkit import asset, die, font, hex_rgb, load_brand  # noqa: E402
from render_carousel import cover_crop, frame_of, text_w  # noqa: E402

W, H = 1080, 1920
SAFE_W = int(W * 0.75)          # 가운데 75% 안에 글자를 둔다(프로필 격자 잘림 대비)
HOOK_SIZES = (132, 120, 108, 96)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--brand", required=True)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    b = load_brand(a.brand)
    C = b["colors"]
    spec_dir = os.path.dirname(os.path.abspath(a.spec))
    s = json.load(open(a.spec, encoding="utf-8"))
    rel = lambda p: p if os.path.isabs(p) else os.path.join(spec_dir, p)  # noqa: E731
    hero = rel(s["hero"])
    if not os.path.exists(hero):
        die(f"장면 파일이 없습니다: {hero}")

    im = cover_crop(frame_of(hero, float(s.get("frame_time", 1.0))), W, H, float(s.get("focus_y", 0.65))).convert("RGBA")
    dark = hex_rgb(C["dark"])
    fade_end = int(s.get("fade_end", 1000))         # 위쪽 어두운 여백이 끝나는 높이
    grad = Image.new("L", (1, H), 0)
    for y in range(H):
        if y < fade_end * 0.45:
            v = 255
        elif y < fade_end:
            v = int(255 * (1 - (y - fade_end * 0.45) / (fade_end * 0.55)) ** 1.6)
        else:
            v = 0
        grad.putpixel((0, y), v)
    top = Image.new("RGBA", (W, H), dark + (255,))
    top.putalpha(grad.resize((W, H)))
    im.alpha_composite(top)
    bottom = Image.new("L", (1, H), 0)               # 아래 계정명 읽히도록 살짝 어둡게
    for y in range(H - 320, H):
        bottom.putpixel((0, y), int(150 * (y - (H - 320)) / 320))
    shade = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    shade.putalpha(bottom.resize((W, H)))
    im.alpha_composite(shade)

    d = ImageDraw.Draw(im)
    y = 150
    logo_path = rel(s["partner_logo"]) if s.get("partner_logo") else asset(b, b.get("logo"))
    if logo_path:
        logo = Image.open(logo_path).convert("RGBA")
        lw = int(s.get("logo_width", 260))
        lh = round(logo.height * lw / logo.width)   # 가로세로 비율 그대로
        im.alpha_composite(logo.resize((lw, lh), Image.LANCZOS), ((W - lw) // 2, y))
        y += lh + 44
    problems = []
    if s.get("line"):
        f = font(b, "semi", 44)
        if text_w(f, s["line"]) > SAFE_W:
            problems.append(f"짧은 한 줄 '{s['line']}' 이 깁니다")
        d.text((W / 2, y), s["line"], font=f, fill=hex_rgb(C["light_text"]), anchor="ma")
        y += 44 + 40

    hook = s["hook"] if isinstance(s["hook"], list) else [s["hook"]]
    if not 1 <= len(hook) <= 2:
        problems.append("훅은 한두 줄이어야 합니다")
    size = next((sz for sz in HOOK_SIZES if all(text_w(font(b, "heavy", sz), t) <= SAFE_W for t in hook)), None)
    if size is None:
        problems.append(f"훅이 가장 작은 크기({HOOK_SIZES[-1]}px)로도 가운데 75% 안에 들어가지 않습니다 → 줄을 줄이세요")
    if problems:
        print("[중단]\n  - " + "\n  - ".join(problems))
        sys.exit(1)

    f = font(b, "heavy", size)
    accent = s.get("accent", "")
    for t in hook:
        x = (W - text_w(f, t)) / 2
        parts = t.split(accent, 1) if accent and accent in t else [t]
        segs = [(parts[0], C["light_text"])] + ([(accent, C["accent"]), (parts[1], C["light_text"])] if len(parts) == 2 else [])
        for part, col in segs:
            d.text((x + 3, y + 5), part, font=f, fill=(0, 0, 0, 120), anchor="la")   # 은은한 그림자
            d.text((x, y), part, font=f, fill=hex_rgb(col), anchor="la")
            x += text_w(f, part)
        y += round(size * 1.16)

    d.text((W / 2, H - 150), b["handle"], font=font(b, "semi", 34), fill=hex_rgb(C["light_sub"]), anchor="md")

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    im.convert("RGB").save(a.out)
    small = im.convert("RGB").resize((120, 213), Image.LANCZOS)
    small.save(os.path.splitext(a.out)[0] + "_120px.png")
    print(f"완료 {a.out} (훅 글자 {size}px)")


if __name__ == "__main__":
    main()
