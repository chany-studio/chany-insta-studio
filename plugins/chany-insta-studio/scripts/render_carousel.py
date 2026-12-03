"""4:5 캐러셀(표지 1 + 기능 카드 + CTA 1)을 그린다.

사용법:
  python3 render_carousel.py --brand brand/brand.json --spec carousel.json --out out/carousel

carousel.json 형식은 templates/carousel.example.json 을 보세요.
- format 이 "video" 면 card_01.mp4 … (카드마다 정확히 duration 초), "image" 면 card_01.png …
- 마지막에 contact_sheet.jpg(한 장에 모아 보기)를 만들고, 영상이면 review.mp4(이어 보기)도 만든다.
- 글자가 안전 여백을 넘으면 그리지 않고 멈춘다. 글자를 줄이지 말고 문장을 줄이세요.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brandkit import asset, die, font, hex_rgb, load_brand  # noqa: E402

W, H = 1080, 1350
SAFE_L, SAFE_R = 72, 1008          # 좌우 안전 여백 70~72px
IMAGE_EXT = (".png", ".jpg", ".jpeg", ".webp")
PROBLEMS = []


# ---------- 글자 도구 ----------
def text_w(f, t):
    return ImageDraw.Draw(Image.new("RGBA", (4, 4))).textlength(t, font=f)


def check_width(label, f, t, x, right=SAFE_R):
    if x + text_w(f, t) > right + 0.5:
        PROBLEMS.append(f"{label}: '{t}' 가 {int(x + text_w(f, t) - right)}px 넘칩니다 → 문장을 줄이세요")


def lines_of(v):
    return [v] if isinstance(v, str) else list(v or [])


def draw_lines(d, xy, lines, f, fill, leading, label, right=SAFE_R, anchor="la"):
    x, y = xy
    for t in lines:
        check_width(label, f, t, x if anchor == "la" else x - text_w(f, t), right)
        d.text((x, y), t, font=f, fill=fill, anchor=anchor)
        y += round(f.size * leading)
    return y


def paste_logo(im, path, x, y, width):
    if not path:
        return
    logo = Image.open(path).convert("RGBA")
    h = round(logo.height * width / logo.width)          # 가로세로 비율 그대로
    im.alpha_composite(logo.resize((width, h), Image.LANCZOS), (x, y))


# ---------- 카드별 글자 레이어(투명 PNG) ----------
def cover_layer(b, c, spec):
    C = b["colors"]
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    grad = Image.new("L", (1, H), 0)                    # y=480 부터 아래로 진해지는 검정
    for y in range(H):
        grad.putpixel((0, y), 0 if y < 480 else min(235, int(235 * ((y - 480) / (H - 560)) ** 1.1)))
    im.alpha_composite(Image.merge("RGBA", [Image.new("L", (W, H), 0)] * 3 + [grad.resize((W, H))]))
    d = ImageDraw.Draw(im)
    d.text((72, 38), b["masthead"], font=font(b, "heavy", 90), fill=hex_rgb(C["light_text"]), anchor="la")
    check_width("표지 제호", font(b, "heavy", 90), b["masthead"], 72)
    issue = lines_of(c.get("issue") or b.get("tagline_en"))
    y = 155
    for t in issue[:2]:
        d.text((1008, y), t, font=font(b, "medium", 28), fill=hex_rgb(C["light_sub"]), anchor="ra")
        y += 36
    paste_logo(im, spec.get("_logo"), SAFE_R - 150, y + 20, 150)   # 영문 줄 바로 아래, 오른쪽 여백에 맞춤
    if c.get("kicker"):
        d.rectangle([72, 790, 78, 831], fill=hex_rgb(C["accent"]))
        f = font(b, "semi", 32)
        check_width("표지 주제", f, c["kicker"], 96)
        d.text((96, 792), c["kicker"], font=f, fill=hex_rgb(C["light_text"]), anchor="la")
    hook = lines_of(c.get("hook"))
    if not 1 <= len(hook) <= 2:
        PROBLEMS.append("표지 훅은 한두 줄이어야 합니다")
    draw_lines(d, (72, 860), hook, font(b, "heavy", 98), hex_rgb(C["light_text"]), 1.13, "표지 훅")
    f = font(b, "semi", 29)
    d.text((W - 40, H - 35), b["handle"], font=f, fill=hex_rgb(C["light_text"]), anchor="rd")
    return im


def feature_layer(b, c, spec, number, double):
    C = b["colors"]
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 790, W, H], fill=hex_rgb(C["paper"]))
    if double:
        d.rectangle([0, 393, W, 396], fill=hex_rgb(C["accent"]))
    d.text((70, 820), f"{number:02d}", font=font(b, "heavy", 40), fill=hex_rgb(C["accent"]), anchor="la")
    title = lines_of(c.get("title"))
    if not 1 <= len(title) <= 2:
        PROBLEMS.append(f"{number:02d}번 카드 제목은 한두 줄이어야 합니다")
    y = draw_lines(d, (130, 820), title, font(b, "heavy", 62), hex_rgb(C["ink"]), 1.18, f"{number:02d} 제목")
    y += 22                                              # 제목 → 선 → 핵심 문장 → 본문을 한 덩어리로 내린다
    d.rectangle([72, y, 1008, y + 2], fill=hex_rgb(C["accent"]))
    y += 28
    if c.get("key"):
        y = draw_lines(d, (72, y), [c["key"]], font(b, "semi", 36), hex_rgb(C["accent"]), 1.25, f"{number:02d} 핵심 문장")
        y += 12
    body = lines_of(c.get("body"))
    if len(body) > 2:
        PROBLEMS.append(f"{number:02d}번 카드 본문은 두 줄까지입니다")
    y = draw_lines(d, (72, y), body, font(b, "medium", 34), hex_rgb(C["body"]), 1.45, f"{number:02d} 본문")
    if y > H - 70:
        PROBLEMS.append(f"{number:02d}번 카드 글이 바닥 여백까지 내려옵니다 → 본문을 줄이세요")
    foot = " / ".join(x for x in [b["masthead"], spec.get("partner")] if x)
    if spec.get("date"):
        foot += f" · {spec['date']}"
    d.text((W / 2, H - 30), foot, font=font(b, "medium", 21), fill=hex_rgb(C["muted"]), anchor="md")
    return im


CTA_BOX = (70, 304, 940, 520)


def cta_layer(b, c, spec):
    C = b["colors"]
    im = Image.new("RGBA", (W, H), hex_rgb(C["paper"], 255))
    d = ImageDraw.Draw(im)
    x, y, w, h = CTA_BOX
    d.rectangle([x - 4, y - 4, x + w + 3, y + h + 3], fill=hex_rgb(C["accent"]))
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=(0, 0, 0, 0))   # 영상이 보일 창
    top = " / ".join(v for v in [b["masthead"], spec.get("partner")] if v)
    d.text((70, 42), top, font=font(b, "heavy", 25), fill=hex_rgb(C["ink"]), anchor="la")
    paste_logo(im, spec.get("_logo"), SAFE_R - 150, 78, 150)
    if c.get("callout"):
        draw_lines(d, (66, 104), [c["callout"]], font(b, "heavy", 101), hex_rgb(C["accent"]), 1.1, "CTA 큰 이름")
    yy = 874
    if c.get("kicker"):
        yy = draw_lines(d, (70, yy), [c["kicker"]], font(b, "semi", 22), hex_rgb(C["secondary"]), 1.3, "CTA 머리글") + 14
    yy = draw_lines(d, (70, yy), lines_of(c.get("headline"))[:2], font(b, "heavy", 57), hex_rgb(C["ink"]), 1.18, "CTA 제목") + 14
    action = c.get("action") or b.get("cta", {}).get("on_screen", "")
    yy = draw_lines(d, (70, yy), [action], font(b, "heavy", 33), hex_rgb(C["accent"]), 1.3, "CTA 행동 문구") + 10
    yy = draw_lines(d, (70, yy), lines_of(c.get("note"))[:2], font(b, "medium", 27), hex_rgb(C["body"]), 1.4, "CTA 안내")
    if yy > H - 40:
        PROBLEMS.append("CTA 글이 바닥 여백까지 내려옵니다 → 안내 문구를 줄이세요")
    return im


# ---------- 영상·사진 합성 ----------
def slots_for(kind, n_media):
    if kind == "cover":
        return [(0, 0, W, H)]
    if kind == "feature":
        return [(0, 0, W, 395), (0, 395, W, 395)] if n_media == 2 else [(0, 0, W, 790)]
    return [CTA_BOX]


def has_audio(p):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                          "-of", "csv=p=0", p], capture_output=True, text=True).stdout.strip()
    return bool(out)


def frame_of(p, t=1.0):
    if p.lower().endswith(IMAGE_EXT):
        return Image.open(p).convert("RGB")
    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False).name
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", p, "-frames:v", "1", tmp], check=True)
    return Image.open(tmp).convert("RGB")


def cover_crop(img, w, h, focus_y=0.5):
    s = max(w / img.width, h / img.height)
    img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    x = (img.width - w) // 2
    y = int((img.height - h) * focus_y)
    return img.crop((x, y, x + w, y + h))


def render_image(layer, media, slots, bg, out):
    base = Image.new("RGBA", (W, H), bg + (255,))
    for p, (x, y, w, h) in zip(media, slots):
        base.paste(cover_crop(frame_of(p), w, h), (x, y))
    base.alpha_composite(layer)
    base.convert("RGB").save(out)


def render_video(layer_png, media, slots, bg, dur, out):
    cmd = ["ffmpeg", "-v", "error", "-y"]
    for p in media:
        cmd += (["-loop", "1"] if p.lower().endswith(IMAGE_EXT) else ["-stream_loop", "-1"]) + ["-i", p]
    cmd += ["-loop", "1", "-i", layer_png, "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
    n = len(media)
    fc = [f"color=c=0x{bg[0]:02x}{bg[1]:02x}{bg[2]:02x}:s={W}x{H}:r=24:d={dur}[b0]"]
    for i, (x, y, w, h) in enumerate(slots):
        fc.append(f"[{i}:v]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1,fps=24[m{i}]")
        fc.append(f"[b{i}][m{i}]overlay={x}:{y}:shortest=0[b{i + 1}]")
    fc.append(f"[b{n}][{n}:v]overlay=0:0,format=yuv420p[v]")
    audio_src = next((f"{i}:a" for i, p in enumerate(media) if not p.lower().endswith(IMAGE_EXT) and has_audio(p)), None)
    if audio_src:
        fc.append(f"[{audio_src}]loudnorm=I=-16:TP=-1.5,aresample=48000[a]")
        amap = "[a]"
    else:
        amap = f"{n + 1}:a"
    cmd += ["-filter_complex", ";".join(fc), "-map", "[v]", "-map", amap, "-t", f"{dur:.2f}",
            "-c:v", "libx264", "-profile:v", "high", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", "24",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)


def contact_sheet(paths, out):
    tw, th, gap = 360, 450, 16
    cols = 4
    rows = (len(paths) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw + (cols + 1) * gap, rows * th + (rows + 1) * gap), (24, 24, 24))
    for i, p in enumerate(paths):
        im = frame_of(p, 1.0).resize((tw, th), Image.LANCZOS)
        sheet.paste(im, (gap + (i % cols) * (tw + gap), gap + (i // cols) * (th + gap)))
    sheet.save(out, quality=92)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--brand", required=True)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    b = load_brand(a.brand)
    spec_dir = os.path.dirname(os.path.abspath(a.spec))
    spec = json.load(open(a.spec, encoding="utf-8"))
    rel = lambda p: p if os.path.isabs(p) else os.path.join(spec_dir, p)  # noqa: E731
    spec["_logo"] = rel(spec["partner_logo"]) if spec.get("partner_logo") else asset(b, b.get("logo"))
    fmt = spec.get("format", "video")
    dur = float(spec.get("duration", 8.0))
    cards = spec["cards"]
    if cards[0].get("type") != "cover" or cards[-1].get("type") != "cta":
        die("첫 카드는 cover, 마지막 카드는 cta 여야 합니다.")

    jobs, number = [], 1
    for c in cards:
        media = [rel(p) for p in lines_of(c.get("media"))]
        for p in media:
            if not os.path.exists(p):
                die(f"소재 파일이 없습니다: {p}")
        kind = c["type"]
        if kind == "cover":
            layer = cover_layer(b, c, spec)
        elif kind == "feature":
            number += 1
            layer = feature_layer(b, c, spec, number, len(media) == 2)
        elif kind == "cta":
            layer = cta_layer(b, c, spec)
        else:
            die(f"알 수 없는 카드 종류: {kind}")
        if not media:
            die(f"{len(jobs) + 1}번 카드에 media(사진·영상)가 없습니다.")
        jobs.append((kind, layer, media))

    if PROBLEMS:
        print("[중단] 글이 디자인 틀을 벗어났습니다. 아래를 고친 뒤 다시 실행하세요.")
        for p in PROBLEMS:
            print("  -", p)
        sys.exit(1)

    os.makedirs(a.out, exist_ok=True)
    bg = hex_rgb(b["colors"]["paper"])
    outs = []
    for i, (kind, layer, media) in enumerate(jobs, 1):
        slots = slots_for(kind, len(media))
        if fmt == "image":
            out = os.path.join(a.out, f"card_{i:02d}.png")
            render_image(layer, media, slots, bg, out)
        else:
            png = os.path.join(a.out, f".layer_{i:02d}.png")
            layer.save(png)
            out = os.path.join(a.out, f"card_{i:02d}.mp4")
            render_video(png, media, slots, bg, dur, out)
            os.remove(png)
        outs.append(out)
        print(f"완료 {os.path.basename(out)}")

    contact_sheet(outs, os.path.join(a.out, "contact_sheet.jpg"))
    if fmt != "image":
        lst = os.path.join(a.out, ".concat.txt")
        with open(lst, "w") as f:
            f.writelines(f"file '{os.path.abspath(p)}'\n" for p in outs)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                        os.path.join(a.out, "review.mp4")], check=True)
        os.remove(lst)
    print(f"끝. 결과 폴더: {os.path.abspath(a.out)}")


if __name__ == "__main__":
    main()
