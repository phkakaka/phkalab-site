#!/usr/bin/env python3
"""
Automated QA & Compliance Verification for PHKA Lab (phkalab.com).
Checks:
1. Total HTML page count >= 110
2. Zero broken internal href/src links across dist/
3. Valid JSON-LD on every HTML page
4. Canonical + bidirectional hreflang (en, zh-Hans, x-default) on every content page
5. Zero occurrences of forbidden competitor/medical/scope/pricing terms
6. Local HTTP server smoke test (HTTP 200 on core routes + llms.txt + sitemap.xml)
"""

from __future__ import annotations

import functools
import http.server
import json
import re
import sys
import threading
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"

FORBIDDEN_TERMS = [
    # Third-party trademarks / competitor terms
    "博朗",
    "braun",
    "brita",
    "dyson",
    "hoover",
    "tüv",
    "tuev",
    "monthglance",
    "supercalendar",
    "倒数日",
    # MistAtlas trademark / game IP / competitor / scope redlines
    "questmap",
    "mapquest",
    "gta",
    "cyberpunk",
    "minecraft",
    "zelda",
    "elden ring",
    "pokemon",
    "塞尔达",
    "荒野之息",
    "我的世界",
    "赛博朋克",
    "playermap",
    "game maps irl",
    "世界迷雾",
    "fog of world",
    "实时语音导航",
    "turn-by-turn navigation",
    # CabinReel trademark / streaming / prohibited redlines
    "parkcinema",
    "park cinema",
    "car cinema",
    "car tv",
    "cartube",
    "youtube",
    "netflix",
    "disney+",
    "bilibili",
    "爱奇艺",
    "腾讯视频",
    "优酷",
    "爱优腾",
    "行车观看",
    "开车看剧",
    "解除限速",
    "绕过驻车",
    "破解 carplay",
    "越狱",
    "内置片源",
    "免费看电影",
    "watch while driving",
    "bypass",
    "jailbreak",
    # Medical / pharmacy terms
    "处方药",
    "服药",
    "眼药水",
    "隐形眼镜",
    "护理液",
    "医疗",
    "medication",
    "contact lens",
    # OnceHad / platform / competitor redlines
    "小程序",
    "微信",
    "持物",
    "有数",
    # ClackPaw trademark & compliance redlines
    "cherry mx",
    "gateron",
    "kailh",
    "topre",
    "zero permissions",
    "零权限",
    # Placeholder SVG icons must never remain
    "icon-mistatlas.svg",
    "icon-cabinreel.svg",
    # Fixed promotional price redlines (non-MistAtlas apps)
    "$2.99",
    "0元",
    "$0 免费送",
]

NON_MISTATLAS_PRICE_FORBIDDEN = [
    "$1.99",
]

FORBIDDEN_REGEX = [
    (r"(?<!\d)¥15(?!\d)", "¥15"),
    (r"(?<!\d)¥0(?!\d)", "¥0"),
]

ONCEHAD_SCOPE_FORBIDDEN = [
    "笔记本",
    "相机",
    "laptop",
    "camera",
]

MISTATLAS_COMPLIANCE_FORBIDDEN = [
    "100% offline",
    "100% 离线",
    "完全离线",
    "pixel quest",
    "像素 rpg",
    "像素rpg",
    "熄屏",
    "锁屏记录",
    "screen off",
    "in your pocket",
    "sq mi",
    "square miles",
    "平方英里",
    "coming soon",
    "即将上架",
    "即将上线",
    "zero subscriptions",
    "零订阅",
    "offline-first",
    "离线优先",
]

PACEPIP_COMPLIANCE_FORBIDDEN = [
    # Third-party trademarks
    "tamagotchi",
    "game boy",
    "gameboy",
    "nintendo",
    "pokemon",
    "pikmin",
    "nike",
    "adidas",
    "apple watch",
    "garmin",
    "strava",
    # Medical / weight-loss / injury-prevention claims
    "减肥",
    "减脂",
    "治病",
    "治疗",
    "防伤病",
    "预防伤病",
    "weight loss",
    "prevent injury",
    "injury prevention",
    "medical",
    # Hardcoded prices
    "$4.99",
    "¥28",
    # Misleading iCloud sync claims
    "icloud sync",
    "sync with icloud",
    "sync via icloud",
    "支持 icloud",
    "同步至 icloud",
    "同步到 icloud",
    # Legacy PacePip Build 1/2 terms forbidden after Build 3
    "16-bit",
    "16 bit",
    "豆包",
    "图鉴",
    "stage dex",
]

CLACKPAW_COMPLIANCE_FORBIDDEN = [
    # Third-party switch / peripheral trademarks
    "cherry mx",
    "gateron",
    "kailh",
    "holy panda",
    "topre",
    "hhkb",
    "logitech",
    "apple magic keyboard",
    "magic keyboard",
    # Forbidden permission phrasing
    "zero permissions",
    "零权限",
    # Absolute claims & hardcoded prices
    "$4.99",
    "¥18",
    "¥12",
    "最安全",
    "第一",
    "限时特惠",
    "永久免费",
]


def check_forbidden(text: str, rel_path: str) -> list[str]:
    low = text.lower()
    hits = []
    for term in FORBIDDEN_TERMS:
        if term.lower() in low:
            hits.append(f"{rel_path}: forbidden term '{term}'")
    for pattern, label in FORBIDDEN_REGEX:
        if re.search(pattern, text):
            hits.append(f"{rel_path}: forbidden price token '{label}'")
    is_mistatlas_page = (
        "mistatlas" in rel_path.lower()
        or "travel-exploration-calculator" in rel_path.lower()
        or "travel-fog-calculator" in rel_path.lower()
        or "best-fog-of-war-exploration-map-apps-ios" in rel_path.lower()
    )
    is_cabinreel_pillar = "best-ios-26-4-carplay-video-apps-parked-nas" in rel_path.lower()
    if not is_mistatlas_page and rel_path not in ("llms.txt", "llms-full.txt", "index.html", "zh/index.html"):
        for term in NON_MISTATLAS_PRICE_FORBIDDEN:
            if term.lower() in low:
                hits.append(f"{rel_path}: forbidden promo price '{term}'")
    if "oncehad" in rel_path.lower() or "device-cost-per-day" in rel_path.lower() or "best-cost-per-day-gadget-tracker-ios" in rel_path.lower():
        for term in ONCEHAD_SCOPE_FORBIDDEN:
            if term.lower() in low:
                hits.append(f"{rel_path}: OnceHad scope forbidden term '{term}'")
    if is_mistatlas_page:
        for term in MISTATLAS_COMPLIANCE_FORBIDDEN:
            if term.lower() in low:
                hits.append(f"{rel_path}: MistAtlas compliance forbidden term '{term}'")
        main_m = re.search(r"<main>(.*?)</main>", text, re.DOTALL | re.IGNORECASE)
        if main_m and "carplay" in main_m.group(1).lower():
            hits.append(f"{rel_path}: MistAtlas <main> body contains forbidden term 'carplay'")
    if is_cabinreel_pillar:
        for term in ("offline-first", "离线优先", "zero subscriptions", "零订阅"):
            if term in low:
                hits.append(f"{rel_path}: CabinReel pillar forbidden term '{term}'")
    if "pacepip" in rel_path.lower() or "best-iphone-step-pet-shoe-tracker-apps" in rel_path.lower() or "running-shoe-mileage-calculator" in rel_path.lower():
        for term in PACEPIP_COMPLIANCE_FORBIDDEN:
            if term in low:
                hits.append(f"{rel_path}: PacePip compliance forbidden term '{term}'")
        if re.search(r"\bdex\b", low):
            hits.append(f"{rel_path}: PacePip compliance forbidden standalone word 'dex'")
    if "clackpaw" in rel_path.lower() or "best-offline-mechanical-keyboard-apps-ios" in rel_path.lower():
        for term in CLACKPAW_COMPLIANCE_FORBIDDEN:
            if term in low:
                hits.append(f"{rel_path}: ClackPaw compliance forbidden term '{term}'")
    return hits


def resolve_internal(href: str) -> Path | None:
    if href.startswith(("http://", "https://", "mailto:", "tel:", "#", "javascript:")):
        return None
    clean = href.split("#", 1)[0].split("?", 1)[0]
    if not clean:
        return None
    if clean.startswith("/"):
        rel = clean.lstrip("/")
    else:
        rel = clean
    candidate = DIST / rel
    if candidate.is_dir():
        return candidate / "index.html"
    if clean.endswith("/"):
        return DIST / rel / "index.html"
    return candidate


def main() -> int:
    if not DIST.exists():
        print("ERROR: dist/ does not exist. Run python3 build.py first.")
        return 1

    errors: list[str] = []
    html_files = sorted(DIST.rglob("*.html"))
    content_html = [p for p in html_files if p.name != "404.html"]

    if len(content_html) < 780:
        errors.append(f"Expected >= 780 content HTML pages, found {len(content_html)}")

    # Check required infra files
    for req in ("sitemap.xml", "robots.txt", "llms.txt", "llms-full.txt", "404.html", "_headers"):
        if not (DIST / req).exists():
            errors.append(f"Missing required file: {req}")

    # Check all 5 official App PNG icons exist, are real PNGs > 3KB, and no placeholder SVGs exist
    for icon_name in (
        "icon-dueswap.png",
        "icon-datemap.png",
        "icon-oncehad.png",
        "icon-mistatlas.png",
        "icon-cabinreel.png",
        "icon-pacepip.png",
        "icon-clackpaw.png",
    ):
        icon_p = DIST / "assets" / "img" / icon_name
        if not icon_p.exists():
            errors.append(f"Missing official app icon: assets/img/{icon_name}")
        else:
            raw = icon_p.read_bytes()
            if len(raw) <= 3000:
                errors.append(f"App icon assets/img/{icon_name} too small ({len(raw)} bytes <= 3000)")
            if not raw.startswith(b"\x89PNG\r\n\x1a\n"):
                errors.append(f"App icon assets/img/{icon_name} is not a valid PNG file")
    for legacy_svg in ("icon-mistatlas.svg", "icon-cabinreel.svg"):
        if (DIST / "assets" / "img" / legacy_svg).exists() or (ROOT / "assets" / "img" / legacy_svg).exists():
            errors.append(f"Legacy placeholder icon still exists: assets/img/{legacy_svg}")

    # Check IndexNow key verification file
    indexnow_key_file = ROOT / "indexnow_key.txt"
    indexnow_key = ""
    if not indexnow_key_file.exists():
        errors.append("Missing root indexnow_key.txt")
    else:
        raw_key = indexnow_key_file.read_text(encoding="utf-8")
        indexnow_key = raw_key.strip()
        if not re.fullmatch(r"[0-9a-f]{32}", indexnow_key):
            errors.append(f"indexnow_key.txt must be 32 lowercase hex chars, got '{indexnow_key}'")
        else:
            dist_key_file = DIST / f"{indexnow_key}.txt"
            if not dist_key_file.exists():
                errors.append(f"Missing dist/{indexnow_key}.txt for IndexNow verification")
            elif dist_key_file.read_text(encoding="utf-8").strip() != indexnow_key:
                errors.append(f"dist/{indexnow_key}.txt content mismatch with indexnow_key.txt")

    # Scan all text files in dist/ for forbidden words
    text_exts = {".html", ".txt", ".xml", ".js", ".css"}
    for p in DIST.rglob("*"):
        if p.is_file() and p.suffix in text_exts:
            rel = str(p.relative_to(DIST))
            txt = p.read_text(encoding="utf-8", errors="replace")
            errors.extend(check_forbidden(txt, rel))

    # DueSwap 1.5.0 required entity, feature & privacy assertions
    for req_rel, req_tokens in (
        ("dueswap/index.html", ("1.5.0", "iPad", "Extra Large", "7-day", "CloudKit", ".dueswap", "NFC")),
        ("zh/dueswap/index.html", ("1.5.0", "iPad", "Extra Large", "7 天", "CloudKit", ".dueswap", "NFC")),
        ("de/dueswap/index.html", ("1.5.0", "iPad", "Extra-Large", "7 Tage", "iCloud")),
        ("fr/dueswap/index.html", ("1.5.0", "iPad", "Extra Large", "7 jours", "iCloud")),
        ("es/dueswap/index.html", ("1.5.0", "iPad", "Extra Large", "7 días", "iCloud")),
        ("de/dueswap/privacy/index.html", ("CloudKit",)),
        ("fr/dueswap/privacy/index.html", ("CloudKit",)),
        ("es/dueswap/privacy/index.html", ("CloudKit",)),
        ("llms.txt", ("v1.5.0", "iPad", "Extra Large", "7-day")),
        ("dueswap/privacy/index.html", ("CloudKit", "Private Database", ".dueswap", "off by default", "Data Not Collected", "2027-01-01")),
        ("zh/dueswap/privacy/index.html", ("CloudKit", "Private Database", ".dueswap", "默认关闭", "Data Not Collected", "2027-01-01")),
    ):
        req_path = DIST / req_rel
        if req_path.exists():
            ptxt = req_path.read_text(encoding="utf-8")
            for required_token in req_tokens:
                if required_token not in ptxt:
                    errors.append(f"{req_rel}: missing required DueSwap 1.5.0 token '{required_token}'")

    # MistAtlas landing & privacy required assertions
    for req_rel, req_tokens in (
        ("mistatlas/index.html", ("Pixel Realm", "tiles.openfreemap.org")),
        ("zh/mistatlas/index.html", ("像素大陆", "tiles.openfreemap.org")),
        ("mistatlas/privacy/index.html", ("OpenFreeMap", "tiles.openfreemap.org")),
        ("zh/mistatlas/privacy/index.html", ("OpenFreeMap", "tiles.openfreemap.org")),
    ):
        req_path = DIST / req_rel
        if req_path.exists():
            ptxt = req_path.read_text(encoding="utf-8")
            for required_token in req_tokens:
                if required_token not in ptxt:
                    errors.append(f"{req_rel}: missing required MistAtlas token '{required_token}'")
    # CabinReel privacy disclosure assertions (BYOC & Keychain / no NAS credential upload)
    for priv_rel, reqs in (
        ("cabinreel/privacy/index.html", ("BYOC", "Keychain")),
        ("zh/cabinreel/privacy/index.html", ("BYOC", "钥匙串")),
        ("clackpaw/index.html", ("100% Offline", "Mahjong Thock", "32 MB", "Data Not Collected", "/clackpaw/privacy/", "/clackpaw/support/")),
        ("zh/clackpaw/index.html", ("纯离线", "麻将红轴", "32 MB", "Data Not Collected", "/zh/clackpaw/privacy/", "/zh/clackpaw/support/")),
        ("clackpaw/privacy/index.html", ("100% Offline", "No Network Requests", "Data Not Collected", "Allow Full Access", "UserDefaults", "2027-01-01", "phkakaka7@gmail.com")),
        ("zh/clackpaw/privacy/index.html", ("纯离线", "无网络请求", "Data Not Collected", "允许完全访问", "UserDefaults", "2027-01-01", "phkakaka7@gmail.com")),
        ("clackpaw/support/index.html", ("Allow Full Access", "Mahjong Thock", "32 MB", "phkakaka7@gmail.com", "/clackpaw/privacy/")),
        ("zh/clackpaw/support/index.html", ("允许完全访问", "麻将红轴", "32 MB", "phkakaka7@gmail.com", "/zh/clackpaw/privacy/")),
        ("pacepip/index.html", ("48×48", "10 day/night", "Style", "600 km", "AppIntent", "Classic Meadow", "Coastal Boardwalk", "Pip Bean Shop", "Retired Shoe Hall", "35-day", "/pacepip/privacy/", "/pacepip/support/")),
        ("zh/pacepip/index.html", ("48×48", "10 套日夜", "豆豆", "装扮", "600 km", "AppIntent", "Classic Meadow", "Coastal Boardwalk", "步豆像素小铺", "Retired Shoe Hall", "35 天", "/zh/pacepip/privacy/", "/zh/pacepip/support/")),
        ("pacepip/privacy/index.html", ("Data Not Collected", "Motion &amp; Fitness", "CoreMotion", "live foreground step counter", "HKQuantityTypeIdentifierStepCount", "HKQuantityTypeIdentifierDistanceWalkingRunning", "UNUserNotificationCenter", "2027-01-01", "phkakaka7@gmail.com")),
        ("zh/pacepip/privacy/index.html", ("Data Not Collected", "运动与健身", "Motion &amp; Fitness", "CoreMotion", "HKQuantityTypeIdentifierStepCount", "HKQuantityTypeIdentifierDistanceWalkingRunning", "UNUserNotificationCenter", "2027-01-01", "phkakaka7@gmail.com")),
        ("de/pacepip/privacy/index.html", ("Motion &amp; Fitness", "CoreMotion", "Data Not Collected")),
        ("fr/pacepip/privacy/index.html", ("Motion &amp; Fitness", "CoreMotion", "Data Not Collected")),
        ("es/pacepip/privacy/index.html", ("Motion &amp; Fitness", "CoreMotion", "Data Not Collected")),
        ("pacepip/support/index.html", ("stepCount", "Motion &amp; Fitness", "600 km", "phkakaka7@gmail.com", "/pacepip/privacy/")),
        ("zh/pacepip/support/index.html", ("stepCount", "运动与健身", "600 km", "phkakaka7@gmail.com", "/zh/pacepip/privacy/")),
        ("index.html", ("https://github.com/phkakaka/offline-ios-utilities", "https://github.com/phkakaka/local-exif-phone-history", "https://github.com/phkakaka/gpx-drift-cleaner", "https://github.com/phkakaka/carplay-video-preflight")),
        ("oncehad/index.html", ("https://github.com/phkakaka/local-exif-phone-history", "/tools/oncehad-exif-scanner/")),
        ("mistatlas/index.html", ("https://github.com/phkakaka/gpx-drift-cleaner", "/tools/mistatlas-gpx-previewer/")),
        ("cabinreel/index.html", ("https://github.com/phkakaka/carplay-video-preflight", "/tools/carplay-parked-video-checker/")),
        ("clackpaw/index.html", ("/tools/clackpaw-sound-tester/",)),
        ("datemap/index.html", ("/tools/datemap-holiday-ics-gen/",)),
        ("llms.txt", ("https://github.com/phkakaka/offline-ios-utilities", "https://github.com/phkakaka/local-exif-phone-history", "https://github.com/phkakaka/gpx-drift-cleaner", "https://github.com/phkakaka/carplay-video-preflight", "/de/", "/fr/", "/es/", "48×48", "10 day/night", "Motion & Fitness")),
    ):
        priv_path = DIST / priv_rel
        if priv_path.exists():
            ptxt = priv_path.read_text(encoding="utf-8")
            for required_token in reqs:
                if required_token not in ptxt:
                    errors.append(f"{priv_rel}: missing required disclosure '{required_token}'")

    for llm_name in ("llms.txt", "llms-full.txt"):
        llm_path = DIST / llm_name
        if llm_path.exists():
            for line in llm_path.read_text(encoding="utf-8").splitlines():
                if "mistatlas" in line.lower() or "迷雾图志" in line:
                    low_l = line.lower()
                    for term in MISTATLAS_COMPLIANCE_FORBIDDEN:
                        if term in low_l:
                            errors.append(f"{llm_name}: MistAtlas line contains forbidden term '{term}'")
                if "pacepip" in line.lower() or "步豆" in line:
                    low_l = line.lower()
                    for term in ("16-bit", "16 bit", "豆包", "图鉴", "stage dex", "5 day/night"):
                        if term in low_l:
                            errors.append(f"{llm_name}: PacePip line contains legacy term '{term}'")

    # Zero-CDN assertion on the 4 new client-side interactive tools (EN + ZH)
    ext_script_re = re.compile(r'<script\b[^>]*src="https?://', re.IGNORECASE)
    ext_style_re = re.compile(r'<link\b[^>]*rel="(?:stylesheet|preload|modulepreload)"[^>]*href="https?://', re.IGNORECASE)
    for tslug in ("oncehad-exif-scanner", "mistatlas-gpx-previewer", "clackpaw-sound-tester", "datemap-holiday-ics-gen"):
        for prefix_dir in ("", "zh/"):
            tp = DIST / f"{prefix_dir}tools/{tslug}/index.html"
            if not tp.exists():
                errors.append(f"Missing new tool page: {prefix_dir}tools/{tslug}/index.html")
            else:
                ttxt = tp.read_text(encoding="utf-8")
                if ext_script_re.search(ttxt) or ext_style_re.search(ttxt):
                    errors.append(f"External CDN asset detected in {prefix_dir}tools/{tslug}/index.html")

    href_re = re.compile(r'(?:href|src)="([^"]+)"')
    ld_re = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.DOTALL)

    checked_links = 0
    checked_ld = 0

    for p in html_files:
        rel = str(p.relative_to(DIST))
        txt = p.read_text(encoding="utf-8")

        # Link check
        for m in href_re.finditer(txt):
            target = resolve_internal(m.group(1))
            if target is not None:
                checked_links += 1
                if not target.exists():
                    errors.append(f"Broken link in {rel}: {m.group(1)} -> missing {target.relative_to(DIST)}")

        # JSON-LD check
        for m in ld_re.finditer(txt):
            checked_ld += 1
            try:
                parsed = json.loads(m.group(1))
                if rel in ("dueswap/index.html", "zh/dueswap/index.html", "de/dueswap/index.html", "fr/dueswap/index.html", "es/dueswap/index.html") and parsed.get("@type") == "SoftwareApplication":
                    if parsed.get("softwareVersion") != "1.5.0":
                        errors.append(f"{rel}: expected softwareVersion 1.5.0, got {parsed.get('softwareVersion')}")
                    if rel in ("dueswap/index.html", "zh/dueswap/index.html"):
                        same_as = parsed.get("sameAs", [])
                        if "https://apps.apple.com/app/id6850239857" not in same_as or "https://phkalab.com/dueswap/" not in same_as:
                            errors.append(f"{rel}: SoftwareApplication sameAs missing required URLs")
                if rel in ("datemap/index.html", "zh/datemap/index.html") and parsed.get("@type") == "SoftwareApplication":
                    if parsed.get("softwareVersion") != "1.36":
                        errors.append(f"{rel}: expected DateMap softwareVersion 1.36, got {parsed.get('softwareVersion')}")
                if rel in ("mistatlas/index.html", "zh/mistatlas/index.html") and parsed.get("@type") == "SoftwareApplication":
                    if parsed.get("softwareVersion") != "1.1":
                        errors.append(f"{rel}: expected MistAtlas softwareVersion 1.1, got {parsed.get('softwareVersion')}")
                    if parsed.get("downloadUrl") != "https://apps.apple.com/app/id6853920561":
                        errors.append(f"{rel}: expected MistAtlas downloadUrl id6853920561")
                    same_as = parsed.get("sameAs", [])
                    if "https://apps.apple.com/app/id6853920561" not in same_as or "https://phkalab.com/mistatlas/" not in same_as:
                        errors.append(f"{rel}: MistAtlas SoftwareApplication sameAs missing required URLs")
                if rel in ("oncehad/index.html", "zh/oncehad/index.html") and parsed.get("@type") == "SoftwareApplication":
                    if parsed.get("softwareVersion") != "1.2.0":
                        errors.append(f"{rel}: expected OnceHad softwareVersion 1.2.0, got {parsed.get('softwareVersion')}")
                if rel in ("cabinreel/index.html", "zh/cabinreel/index.html") and parsed.get("@type") == "SoftwareApplication":
                    if parsed.get("softwareVersion") != "1.2.0":
                        errors.append(f"{rel}: expected CabinReel softwareVersion 1.2.0, got {parsed.get('softwareVersion')}")
                    if parsed.get("downloadUrl") != "https://apps.apple.com/app/id6853921913":
                        errors.append(f"{rel}: expected CabinReel downloadUrl id6853921913")
                    same_as = parsed.get("sameAs", [])
                    if "https://apps.apple.com/app/id6853921913" not in same_as or "https://phkalab.com/cabinreel/" not in same_as:
                        errors.append(f"{rel}: CabinReel SoftwareApplication sameAs missing required URLs")
                if rel in ("clackpaw/index.html", "zh/clackpaw/index.html") and parsed.get("@type") == "SoftwareApplication":
                    if parsed.get("softwareVersion") != "1.0":
                        errors.append(f"{rel}: expected ClackPaw softwareVersion 1.0, got {parsed.get('softwareVersion')}")
                    if parsed.get("downloadUrl") != "https://apps.apple.com/app/id6854959968":
                        errors.append(f"{rel}: expected ClackPaw downloadUrl id6854959968")
                    same_as = parsed.get("sameAs", [])
                    if "https://apps.apple.com/app/id6854959968" not in same_as or "https://phkalab.com/clackpaw/" not in same_as:
                        errors.append(f"{rel}: ClackPaw SoftwareApplication sameAs missing required URLs")
                if rel in ("pacepip/index.html", "zh/pacepip/index.html") and parsed.get("@type") == "SoftwareApplication":
                    if parsed.get("softwareVersion") != "1.0":
                        errors.append(f"{rel}: expected PacePip softwareVersion 1.0, got {parsed.get('softwareVersion')}")
                    if parsed.get("downloadUrl") != "https://apps.apple.com/app/id6854959606":
                        errors.append(f"{rel}: expected PacePip downloadUrl id6854959606")
                    same_as = parsed.get("sameAs", [])
                    if "https://apps.apple.com/app/id6854959606" not in same_as or "https://phkalab.com/pacepip/" not in same_as:
                        errors.append(f"{rel}: PacePip SoftwareApplication sameAs missing required URLs")
            except json.JSONDecodeError as e:
                errors.append(f"Invalid JSON-LD in {rel}: {e}")

        # Canonical & hreflang check on content pages
        if p.name != "404.html":
            if '<link rel="canonical"' not in txt:
                errors.append(f"Missing canonical in {rel}")
            for hl in ('hreflang="en"', 'hreflang="zh-Hans"', 'hreflang="x-default"'):
                if hl not in txt:
                    errors.append(f"Missing {hl} in {rel}")
            for eul in ("de", "fr", "es"):
                if rel.startswith(f"{eul}/"):
                    if f'hreflang="{eul}"' not in txt:
                        errors.append(f"Missing hreflang={eul} in {rel}")
                    if f'<html lang="{eul}' not in txt:
                        errors.append(f"Missing html lang={eul} in {rel}")
            if not ld_re.search(txt):
                errors.append(f"Missing JSON-LD in {rel}")

    # Local HTTP server smoke test
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(DIST))

    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(DIST), **kwargs)

        def log_message(self, format, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    smoke_paths = [
        "/",
        "/zh/",
        "/dueswap/",
        "/zh/dueswap/",
        "/dueswap/support/",
        "/zh/dueswap/support/",
        "/dueswap/privacy/",
        "/zh/dueswap/privacy/",
        "/datemap/",
        "/zh/datemap/",
        "/datemap/support/",
        "/zh/datemap/support/",
        "/datemap/privacy/",
        "/zh/datemap/privacy/",
        "/oncehad/",
        "/zh/oncehad/",
        "/oncehad/support/",
        "/zh/oncehad/support/",
        "/oncehad/privacy/",
        "/zh/oncehad/privacy/",
        "/mistatlas/",
        "/zh/mistatlas/",
        "/mistatlas/support/",
        "/zh/mistatlas/support/",
        "/mistatlas/privacy/",
        "/zh/mistatlas/privacy/",
        "/cabinreel/",
        "/zh/cabinreel/",
        "/cabinreel/support/",
        "/zh/cabinreel/support/",
        "/cabinreel/privacy/",
        "/zh/cabinreel/privacy/",
        "/clackpaw/",
        "/zh/clackpaw/",
        "/clackpaw/support/",
        "/zh/clackpaw/support/",
        "/clackpaw/privacy/",
        "/zh/clackpaw/privacy/",
        "/pacepip/",
        "/zh/pacepip/",
        "/pacepip/support/",
        "/zh/pacepip/support/",
        "/pacepip/privacy/",
        "/zh/pacepip/privacy/",
        "/tools/home-consumables-cost-calculator/",
        "/zh/tools/home-consumables-cost-calculator/",
        "/tools/year-schedule-planner/",
        "/zh/tools/year-schedule-planner/",
        "/tools/device-cost-per-day-calculator/",
        "/zh/tools/device-cost-per-day-calculator/",
        "/tools/travel-exploration-calculator/",
        "/zh/tools/travel-exploration-calculator/",
        "/tools/travel-fog-calculator/",
        "/zh/tools/travel-fog-calculator/",
        "/tools/carplay-parked-video-checker/",
        "/zh/tools/carplay-parked-video-checker/",
        "/tools/running-shoe-mileage-calculator/",
        "/zh/tools/running-shoe-mileage-calculator/",
        "/tools/oncehad-exif-scanner/",
        "/zh/tools/oncehad-exif-scanner/",
        "/tools/mistatlas-gpx-previewer/",
        "/zh/tools/mistatlas-gpx-previewer/",
        "/tools/clackpaw-sound-tester/",
        "/zh/tools/clackpaw-sound-tester/",
        "/tools/datemap-holiday-ics-gen/",
        "/zh/tools/datemap-holiday-ics-gen/",
        "/de/",
        "/fr/",
        "/es/",
        "/de/dueswap/",
        "/fr/cabinreel/",
        "/es/mistatlas/",
        "/de/pacepip/privacy/",
        "/fr/pacepip/privacy/",
        "/es/pacepip/privacy/",
        "/de/guides/",
        "/fr/guides/",
        "/es/guides/",
        "/de/guides/haushalt-wartungsplan-filterwechsel-checkliste/",
        "/fr/guides/calendrier-entretien-maison-filtres-detartrage-checklist/",
        "/es/guides/calendario-mantenimiento-hogar-filtros-y-consumibles/",
        "/guides/cabinreel/best-offline-carplay-video-player-official-ios-guide/",
        "/guides/oncehad/reconstruct-iphone-history-on-device-exif-scan/",
        "/guides/dueswap/printable-shareable-household-restock-receipt-list/",
        "/guides/",
        "/zh/guides/",
        "/guides/best-ios-26-4-carplay-video-apps-parked-nas/",
        "/zh/guides/best-ios-26-4-carplay-video-apps-parked-nas/",
        "/guides/best-fog-of-war-exploration-map-apps-ios/",
        "/zh/guides/best-fog-of-war-exploration-map-apps-ios/",
        "/guides/home-consumables-replacement-schedule-tracker-guide/",
        "/zh/guides/home-consumables-replacement-schedule-tracker-guide/",
        "/guides/best-cost-per-day-gadget-tracker-ios/",
        "/zh/guides/best-cost-per-day-gadget-tracker-ios/",
        "/guides/best-iphone-step-pet-shoe-tracker-apps/",
        "/zh/guides/best-iphone-step-pet-shoe-tracker-apps/",
        "/guides/best-offline-mechanical-keyboard-apps-ios/",
        "/zh/guides/best-offline-mechanical-keyboard-apps-ios/",
        "/guides/mistatlas/four-original-game-inspired-map-themes/",
        "/zh/guides/mistatlas/citywalk-route-planning-and-fog-clearing/",
        "/guides/cabinreel/ev-charging-wait-parked-carplay-video-guide/",
        "/zh/guides/cabinreel/ios-26-4-carplay-video-firmware-requirements/",
        "/guides/dueswap/ro-membrane-filter/",
        "/zh/guides/dueswap/ro-membrane-filter/",
        "/guides/dueswap/hrv-fresh-air-system-filters/",
        "/zh/guides/dueswap/car-ev-battery-12v-and-cabin-hepa/",
        "/guides/datemap/samsung-to-iphone-full-month-calendar-widget/",
        "/zh/guides/datemap/2027-china-public-holidays-leave-planner/",
        "/zh/guides/oncehad/how-to-calculate-real-cost-per-day-phone/",
        "/guides/oncehad/smartphone-upgrade-cycle-2-3-4-years-cost/",
        "/guides/oncehad/find-all-past-iphones-from-local-photo-exif/",
        "/guides/mistatlas/import-apple-fitness-workouts-fog-of-war-map/",
        "/guides/cabinreel/watch-plex-mkv-while-ev-charging-carplay/",
        "/guides/pacepip/iphone-step-counter-without-smartwatch/",
        "/zh/guides/pacepip/when-to-replace-running-shoes-300-500-miles/",
        "/guides/clackpaw/offline-mechanical-sound-keyboard-iphone/",
        "/zh/guides/clackpaw/why-custom-ios-keyboards-crash-48mb-limit/",
        "/llms.txt",
        "/llms-full.txt",
        "/sitemap.xml",
        "/robots.txt",
        "/assets/img/icon-dueswap.png",
        "/assets/img/icon-datemap.png",
        "/assets/img/icon-oncehad.png",
        "/assets/img/icon-mistatlas.png",
        "/assets/img/icon-cabinreel.png",
        "/assets/img/icon-pacepip.png",
        "/assets/img/icon-clackpaw.png",
    ]
    if indexnow_key:
        smoke_paths.append(f"/{indexnow_key}.txt")
    try:
        for sp in smoke_paths:
            url = f"http://127.0.0.1:{port}{sp}"
            try:
                with urllib.request.urlopen(url, timeout=5) as resp:
                    if resp.status != 200:
                        errors.append(f"HTTP {resp.status} for {sp}")
                    body = resp.read()
                    min_bytes = 32 if (indexnow_key and sp == f"/{indexnow_key}.txt") else 100
                    if len(body) < min_bytes:
                        errors.append(f"Suspiciously small response ({len(body)} bytes) for {sp}")
            except Exception as exc:
                errors.append(f"HTTP error for {sp}: {exc}")
    finally:
        server.shutdown()

    if errors:
        print(f"QA FAILED with {len(errors)} error(s):")
        for e in errors[:40]:
            print("  -", e)
        return 1

    print("QA PASSED ✓")
    print(f"  Content HTML pages: {len(content_html)} (+ 404.html)")
    print(f"  Internal links verified: {checked_links} (0 broken)")
    print(f"  JSON-LD blocks validated: {checked_ld} (100% valid)")
    print(f"  Forbidden redline hits: 0")
    print(f"  HTTP 200 smoke checks: {len(smoke_paths)}/{len(smoke_paths)} passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
