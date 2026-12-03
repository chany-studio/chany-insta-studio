"""브랜드 설정(brand.json)과 디자인 프리셋을 읽고, 글꼴 파일을 찾아 주는 공용 도구.

다른 스크립트가 `from brandkit import load_brand, font, hex_rgb` 로 쓴다.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PRESETS = os.path.join(os.path.dirname(HERE), "presets")

FONT_DIRS = [
    "~/Library/Fonts", "/Library/Fonts", "/System/Library/Fonts", "/System/Library/Fonts/Supplemental",
    "~/.local/share/fonts", "~/.fonts", "/usr/share/fonts", "/usr/local/share/fonts", "C:/Windows/Fonts",
]
FONT_EXT = (".otf", ".ttf", ".ttc")


def die(msg):
    sys.exit(f"[중단] {msg}")


def _merge(base, over):
    out = dict(base)
    for k, v in (over or {}).items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def load_brand(path):
    """brand.json 을 읽고, 지정한 프리셋 값 위에 덮어써서 돌려준다."""
    if not os.path.exists(path):
        die(f"브랜드 설정 파일이 없습니다: {path}\n먼저 /chany-insta-studio:insta-setup 으로 만들어 주세요.")
    brand = json.load(open(path, encoding="utf-8"))
    preset_name = brand.get("preset", "dark-editorial")
    preset_path = os.path.join(PRESETS, f"{preset_name}.json")
    if not os.path.exists(preset_path):
        die(f"프리셋 '{preset_name}' 이 없습니다. 쓸 수 있는 것: {', '.join(list_presets())}")
    preset = json.load(open(preset_path, encoding="utf-8"))
    merged = _merge(preset, brand)
    merged["_dir"] = os.path.dirname(os.path.abspath(path))
    for key in ("name", "handle", "masthead"):
        if not merged.get(key):
            die(f"brand.json 에 '{key}' 값이 비어 있습니다.")
    return merged


def list_presets():
    return sorted(f[:-5] for f in os.listdir(PRESETS) if f.endswith(".json"))


def hex_rgb(h, alpha=None):
    h = h.lstrip("#")
    rgb = tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    return rgb + (alpha,) if alpha is not None else rgb


def _font_index(brand_dir):
    dirs = [os.path.join(brand_dir, "fonts")] + [os.path.expanduser(d) for d in FONT_DIRS]
    found = {}
    for d in dirs:
        if not os.path.isdir(d):
            continue
        for root, _, files in os.walk(d):
            for f in files:
                if f.lower().endswith(FONT_EXT):
                    found.setdefault(os.path.splitext(f)[0].lower(), os.path.join(root, f))
    return found


_INDEX = {}
_WARNED = set()


def font_path(brand, role):
    """role: heavy / semi / medium. brand['fonts'][role] 후보 목록에서 처음 찾은 파일을 쓴다."""
    from_dir = brand["_dir"]
    if from_dir not in _INDEX:
        _INDEX[from_dir] = _font_index(from_dir)
    index = _INDEX[from_dir]
    names = brand["fonts"][role]
    names = [names] if isinstance(names, str) else names
    for i, name in enumerate(names):
        p = index.get(name.lower())
        if p:
            if i > 0 and (role, name) not in _WARNED:
                _WARNED.add((role, name))
                print(f"[알림] '{names[0]}' 글꼴이 없어 '{name}' 으로 대신 그립니다. 디자인을 맞추려면 원래 글꼴을 설치하세요.")
            return p
    die(f"{role} 글꼴을 찾지 못했습니다(후보: {', '.join(names)}).\n"
        "Wanted Sans 를 설치하거나(https://github.com/wanteddev/wanted-sans) brand/fonts 폴더에 글꼴 파일을 넣어 주세요.")


def font(brand, role, size):
    from PIL import ImageFont
    return ImageFont.truetype(font_path(brand, role), size)


def asset(brand, rel):
    """brand.json 기준 상대 경로를 절대 경로로."""
    if not rel:
        return None
    p = rel if os.path.isabs(rel) else os.path.join(brand["_dir"], rel)
    p = os.path.expanduser(p)
    if not os.path.exists(p):
        die(f"파일이 없습니다: {p}")
    return p
