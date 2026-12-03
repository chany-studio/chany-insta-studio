"""납품 파일을 재서 규격에 맞는지 표로 보여 준다(파일은 바꾸지 않음).

사용법:
  python3 check_delivery.py 납품폴더/ [--max-mb 30]

종류는 파일 크기·비율로 짐작한다: 9:16 영상=릴스, 4:5=캐러셀, 9:16 사진=썸네일.
"""
import argparse
import json
import os
import subprocess

SKIP = ("contact_sheet", "review", "_120px")
RULES = {
    "릴스": {"size": (1080, 1920), "fps": (24, 60)},
    "캐러셀": {"size": (1080, 1350), "fps": (24, 24), "dur": 8.0},
    "썸네일": {"size": (1080, 1920)},
}


def probe(p):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt:format=duration",
                          "-of", "json", p], capture_output=True, text=True)
    return json.loads(out.stdout or "{}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--max-mb", type=float, default=None, help="휴대폰 전달 등 용량 한도(MB)")
    a = ap.parse_args()

    bad = 0
    for root, _, files in os.walk(a.folder):
        for name in sorted(files):
            if not name.lower().endswith((".mp4", ".mov", ".png", ".jpg", ".jpeg")) or name.startswith("."):
                continue
            if any(k in name for k in SKIP):      # 모아 보기·이어 보기·작은 미리보기는 검수용 보조 파일
                continue
            p = os.path.join(root, name)
            info = probe(p)
            v = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), None)
            if not v:
                continue
            w, h = v.get("width"), v.get("height")
            is_video = name.lower().endswith((".mp4", ".mov"))
            kind = "캐러셀" if (w, h) == (1080, 1350) else ("릴스" if is_video else "썸네일") if h and w and abs(h / w - 16 / 9) < 0.02 else "?"
            mb = os.path.getsize(p) / 1e6
            notes = []
            rule = RULES.get(kind)
            if rule and (w, h) != rule["size"]:
                notes.append(f"크기 {w}×{h} (기준 {rule['size'][0]}×{rule['size'][1]})")
            if kind == "?":
                if not is_video:
                    continue                      # 자막 조각·로고 같은 작업용 그림
                notes.append(f"알 수 없는 비율 {w}×{h}")
            if is_video:
                num, den = (v.get("r_frame_rate") or "0/1").split("/")
                fps = float(num) / float(den or 1)
                dur = float(info.get("format", {}).get("duration", 0))
                if v.get("codec_name") != "h264" or v.get("pix_fmt") != "yuv420p":
                    notes.append(f"코덱 {v.get('codec_name')}/{v.get('pix_fmt')} (기준 h264/yuv420p)")
                if rule and not rule["fps"][0] - 0.1 <= fps <= rule["fps"][1] + 0.1:
                    notes.append(f"초당 {fps:.2f}장")
                if rule and rule.get("dur") and abs(dur - rule["dur"]) > 0.05:
                    notes.append(f"길이 {dur:.2f}초 (기준 {rule['dur']}초)")
                if not any(s.get("codec_type") == "audio" for s in info.get("streams", [])):
                    notes.append("소리 트랙 없음")
                extra = f"{dur:5.1f}초 {fps:4.1f}fps"
            else:
                extra = " " * 15
            if a.max_mb and mb > a.max_mb:
                notes.append(f"용량 {mb:.1f}MB > {a.max_mb}MB")
            bad += bool(notes)
            mark = "확인 필요" if notes else "통과"
            print(f"[{mark:5}] {kind:3} {w}×{h} {extra} {mb:6.1f}MB  {os.path.relpath(p, a.folder)}"
                  + ("\n          - " + "\n          - ".join(notes) if notes else ""))
    print(f"\n확인 필요 {bad}개" if bad else "\n모두 통과")


if __name__ == "__main__":
    main()
