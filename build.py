#!/usr/bin/env python3
"""
PHKA Lab (phkalab.com) — Zero-dependency Python 3 Static Site Generator.
Build command (Cloudflare Pages): python3 build.py
Output directory: dist
"""

from __future__ import annotations

import html
import json
import shutil
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
ASSETS_DIR = ROOT / "assets"
DIST_DIR = ROOT / "dist"


SCENE_LABELS = {
    "water": {"en": "Water Filtration", "zh": "净水过滤"},
    "kitchen": {"en": "Kitchen", "zh": "厨房清洁"},
    "personal_care": {"en": "Personal Care", "zh": "个护日用"},
    "bath": {"en": "Bath & Bedding", "zh": "卫浴床品"},
    "appliances": {"en": "Home Appliances", "zh": "家用电器"},
    "pets": {"en": "Pets", "zh": "养宠日用"},
    "auto": {"en": "Auto Maintenance", "zh": "爱车保养"},
    "safety": {"en": "Power & Safety", "zh": "电池安防"},
}


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def write_text(rel_path: str, content: str) -> None:
    target = DIST_DIR / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")


def gauge_bar_html(filled: int = 16, mode: str = "green") -> str:
    cls = f"g-{mode}"
    segs = []
    for i in range(20):
        segs.append(f'<span class="gauge-seg {cls if i < filled else ""}"></span>')
    return f'<div class="gauge-bar" aria-hidden="true">{"".join(segs)}</div>'


def route_pair(en_path: str) -> tuple[str, str]:
    """Return (en_path, zh_path) ensuring leading and trailing slashes."""
    if not en_path.startswith("/"):
        en_path = "/" + en_path
    if not en_path.endswith("/"):
        en_path = en_path + "/"
    zh_path = "/zh/" if en_path == "/" else "/zh" + en_path
    return en_path, zh_path


def json_ld_script(objs: list[dict[str, Any]]) -> str:
    blocks = []
    for obj in objs:
        dumped = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
        dumped = dumped.replace("</", "<\\/")
        blocks.append(f'<script type="application/ld+json">{dumped}</script>')
    return "\n  ".join(blocks)


OSS_REPOS = {
    "hub": {
        "name": "phkakaka/offline-ios-utilities",
        "url": "https://github.com/phkakaka/offline-ios-utilities",
        "en_desc": "Curated index of privacy-first, offline-capable iOS utilities & zero-dependency companion scripts by PHKA Lab.",
        "zh_desc": "PHKA Lab 隐私优先、本地运行 iOS 工具与零依赖配套脚本总览索引仓库。",
    },
    "oncehad": {
        "name": "phkakaka/local-exif-phone-history",
        "url": "https://github.com/phkakaka/local-exif-phone-history",
        "en_desc": "Zero-dependency Python CLI + offline HTML viewer to reconstruct your owned phone history from local JPEG/TIFF EXIF headers.",
        "zh_desc": "零依赖 Python CLI + 单文件离线 HTML 查看器，纯本机读取 JPEG/TIFF EXIF 生成历代手机时间线。",
    },
    "mistatlas": {
        "name": "phkakaka/gpx-drift-cleaner",
        "url": "https://github.com/phkakaka/gpx-drift-cleaner",
        "en_desc": "Zero-dependency Python CLI to filter high-speed GPS drift spikes and compute clean Haversine distance before fog-map import.",
        "zh_desc": "零依赖 Python CLI，基于速度与跳变阈值剔除 GPS 高速漂移尖刺点并输出干净 GPX 轨迹。",
    },
    "cabinreel": {
        "name": "phkakaka/carplay-video-preflight",
        "url": "https://github.com/phkakaka/carplay-video-preflight",
        "en_desc": "Zero-dependency Python CLI wrapping ffprobe to audit MKV/MP4 codecs & subtitles for parked CarPlay playback and generate lossless remux commands.",
        "zh_desc": "零依赖 Python CLI（封装 ffprobe），预检本地 MKV/MP4 编码与字幕轨道并生成无损重封装命令。",
    },
}

EU_HREFLANG_ROUTES = {
    "/",
    "/dueswap/", "/dueswap/privacy/", "/dueswap/support/",
    "/datemap/", "/datemap/privacy/", "/datemap/support/",
    "/oncehad/", "/oncehad/privacy/", "/oncehad/support/",
    "/mistatlas/", "/mistatlas/privacy/", "/mistatlas/support/",
    "/cabinreel/", "/cabinreel/privacy/", "/cabinreel/support/",
    "/pacepip/", "/pacepip/privacy/", "/pacepip/support/",
    "/clackpaw/", "/clackpaw/privacy/", "/clackpaw/support/",
    "/guides/",
}


def render_page(
    *,
    site: dict[str, Any],
    lang: str,
    en_path: str,
    title: str,
    description: str,
    body_html: str,
    active_nav: str,
    json_ld: list[dict[str, Any]],
    og_image: str = "/assets/img/dueswap-header.jpg",
    include_tools_js: bool = True,
) -> str:
    domain = site["domain"].rstrip("/")
    en_route, zh_route = route_pair(en_path)
    cur_route = zh_route if lang == "zh" else en_route
    alt_route = en_route if lang == "zh" else zh_route
    canonical = domain + cur_route
    en_url = domain + en_route
    zh_url = domain + zh_route
    og_img_url = domain + og_image
    html_lang = "zh-Hans" if lang == "zh" else "en"
    og_locale = "zh_CN" if lang == "zh" else "en_US"

    eu_hreflangs = ""
    eu_switch_links = ""
    if en_route in EU_HREFLANG_ROUTES:
        for eul in ("de", "fr", "es"):
            eu_route = f"/{eul}/" if en_route == "/" else f"/{eul}{en_route}"
            eu_hreflangs += f'\n  <link rel="alternate" hreflang="{eul}" href="{esc(domain + eu_route)}">'
            eu_switch_links += f'<a class="lang-switch" href="{eu_route}" title="{eul.upper()}" style="margin-left:4px;">{eul.upper()}</a>'

    if lang == "zh":
        nav_items = [
            ("home", "/zh/", "首页"),
            ("dueswap", "/zh/dueswap/", "换新记"),
            ("datemap", "/zh/datemap/", "月览日历"),
            ("oncehad", "/zh/oncehad/", "数码收藏盒"),
            ("mistatlas", "/zh/mistatlas/", "迷雾图志"),
            ("cabinreel", "/zh/cabinreel/", "驻车影院"),
            ("tools", "/zh/tools/", "免费工具"),
            ("guides", "/zh/guides/", "指南库"),
        ]
        lang_btn_label = "EN"
        lang_btn_title = "Switch to English"
        footer_tagline = "PHKA Lab · 隐私优先独立 iOS 工作室。打造本地优先、克制耐用的原生 iPhone 工具，零广告追踪。"
        footer_apps = "产品矩阵"
        footer_tools = "免费工具与指南"
        footer_links = "资源与索引"
        menu_label = "菜单"
        copyright_line = f"© 2026 {site['studio_name']} · 隐私优先独立 iOS 工作室 · 联系：{site['contact_email']}"
    else:
        nav_items = [
            ("home", "/", "Home"),
            ("dueswap", "/dueswap/", "DueSwap"),
            ("datemap", "/datemap/", "DateMap"),
            ("oncehad", "/oncehad/", "OnceHad"),
            ("mistatlas", "/mistatlas/", "MistAtlas"),
            ("cabinreel", "/cabinreel/", "CabinReel"),
            ("tools", "/tools/", "Free Tools"),
            ("guides", "/guides/", "Guides"),
        ]
        lang_btn_label = "中文"
        lang_btn_title = "切换到简体中文"
        footer_tagline = "PHKA Lab · Privacy-First Independent iOS Studio crafting calm, local-first iPhone utilities with zero ad tracking."
        footer_apps = "Apps"
        footer_tools = "Tools & Guides"
        footer_links = "Resources"
        menu_label = "Menu"
        copyright_line = f"© 2026 {site['studio_name']} · Privacy-First Independent iOS Studio · Contact: {site['contact_email']}"

    nav_html = "".join(
        f'<a href="{href}" class="{"active" if key == active_nav else ""}">{esc(label)}</a>'
        for key, href, label in nav_items
    )

    tools_prefix = "/zh" if lang == "zh" else ""
    t_home_calc = "全屋耗材年花费计算器" if lang == "zh" else "Home Consumables Calculator"
    t_dev_calc = "数码产品日均成本计算器" if lang == "zh" else "Device Cost-Per-Day Calculator"
    t_year_plan = "全年视觉月历排期规划器" if lang == "zh" else "Year Visual Schedule Planner"
    t_explore_calc = "旅行探索面积计算器" if lang == "zh" else "Travel Exploration Calculator"
    t_cp_checker = "CarPlay 驻车视频自查工具" if lang == "zh" else "CarPlay Video Checker"
    t_shoe_calc = "跑鞋里程寿命计算器" if lang == "zh" else "Running Shoe Mileage Calculator"
    t_exif_scan = "照片 EXIF 历代手机扫描器" if lang == "zh" else "Photo EXIF Phone Scanner"
    t_gpx_prev = "GPX/KML 迷雾轨迹预览器" if lang == "zh" else "GPX/KML Fog Previewer"
    t_clack_test = "机械键音在线试音器" if lang == "zh" else "Mechanical Key Sound Tester"
    t_holiday_ics = "国际节假日 .ics 生成器" if lang == "zh" else "Holiday & ISO Week .ics Generator"
    t_guides = "全部指南库" if lang == "zh" else "All Guides"
    t_sitemap = "站点地图 (XML)" if lang == "zh" else "Sitemap (XML)"

    js_tag = '<script src="/assets/js/tools.js" defer></script>' if include_tools_js else ""

    return f"""<!DOCTYPE html>
<html lang="{html_lang}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}">
  <link rel="canonical" href="{esc(canonical)}">
  <link rel="alternate" hreflang="en" href="{esc(en_url)}">
  <link rel="alternate" hreflang="zh-Hans" href="{esc(zh_url)}">{eu_hreflangs}
  <link rel="alternate" hreflang="x-default" href="{esc(en_url)}">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="{esc(site['studio_name'])}">
  <meta property="og:locale" content="{og_locale}">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(description)}">
  <meta property="og:url" content="{esc(canonical)}">
  <meta property="og:image" content="{esc(og_img_url)}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{esc(title)}">
  <meta name="twitter:description" content="{esc(description)}">
  <meta name="twitter:image" content="{esc(og_img_url)}">
  <link rel="icon" type="image/png" href="/assets/img/icon-dueswap.png?v=20261231">
  <link rel="stylesheet" href="/assets/css/style.css?v=20261231">
  {json_ld_script(json_ld)}
</head>
<body>
  <header class="site-header">
    <div class="container header-inner">
      <a class="brand" href="{tools_prefix}/">
        <span class="brand-mark">P</span>
        <span>PHKA Lab</span>
      </a>
      <button type="button" class="nav-toggle" aria-expanded="false" aria-label="{esc(menu_label)}">{esc(menu_label)}</button>
      <nav class="nav-links" aria-label="Main navigation">
        {nav_html}
        <a class="lang-switch" href="{alt_route}" title="{esc(lang_btn_title)}">{esc(lang_btn_label)}</a>{eu_switch_links}
      </nav>
    </div>
  </header>

  <main>
    {body_html}
  </main>

  <footer class="site-footer">
    <div class="container">
      <div class="footer-grid">
        <div class="footer-col">
          <a class="brand" href="{tools_prefix}/">
            <span class="brand-mark">P</span>
            <span>PHKA Lab</span>
          </a>
          <p style="margin:12px 0 0;max-width:340px;">{esc(footer_tagline)}</p>
        </div>
        <div class="footer-col">
          <h4>{esc(footer_apps)}</h4>
          <ul>
            <li><a href="{tools_prefix}/dueswap/">{esc(site['apps']['dueswap'][lang]['name'])}</a> · <a href="{tools_prefix}/dueswap/support/">{'支持' if lang == 'zh' else 'Support'}</a> / <a href="{tools_prefix}/dueswap/privacy/">{'隐私' if lang == 'zh' else 'Privacy'}</a></li>
            <li><a href="{tools_prefix}/datemap/">{esc(site['apps']['datemap'][lang]['name'])}</a> · <a href="{tools_prefix}/datemap/support/">{'支持' if lang == 'zh' else 'Support'}</a> / <a href="{tools_prefix}/datemap/privacy/">{'隐私' if lang == 'zh' else 'Privacy'}</a></li>
            <li><a href="{tools_prefix}/oncehad/">{esc(site['apps']['oncehad'][lang]['name'])}</a> · <a href="{tools_prefix}/oncehad/support/">{'支持' if lang == 'zh' else 'Support'}</a> / <a href="{tools_prefix}/oncehad/privacy/">{'隐私' if lang == 'zh' else 'Privacy'}</a></li>
            <li><a href="{tools_prefix}/mistatlas/">{esc(site['apps']['mistatlas'][lang]['name'])}</a> · <a href="{tools_prefix}/mistatlas/support/">{'支持' if lang == 'zh' else 'Support'}</a> / <a href="{tools_prefix}/mistatlas/privacy/">{'隐私' if lang == 'zh' else 'Privacy'}</a></li>
            <li><a href="{tools_prefix}/cabinreel/">{esc(site['apps']['cabinreel'][lang]['name'])}</a> · <a href="{tools_prefix}/cabinreel/support/">{'支持' if lang == 'zh' else 'Support'}</a> / <a href="{tools_prefix}/cabinreel/privacy/">{'隐私' if lang == 'zh' else 'Privacy'}</a></li>
            <li><a href="{tools_prefix}/pacepip/">{esc(site['apps']['pacepip'][lang]['name'])}</a> · <a href="{tools_prefix}/pacepip/support/">{'支持' if lang == 'zh' else 'Support'}</a> / <a href="{tools_prefix}/pacepip/privacy/">{'隐私' if lang == 'zh' else 'Privacy'}</a></li>
            <li><a href="{tools_prefix}/clackpaw/">{esc(site['apps']['clackpaw'][lang]['name'])}</a> · <a href="{tools_prefix}/clackpaw/support/">{'支持' if lang == 'zh' else 'Support'}</a> / <a href="{tools_prefix}/clackpaw/privacy/">{'隐私' if lang == 'zh' else 'Privacy'}</a></li>
          </ul>
        </div>
        <div class="footer-col">
          <h4>{esc(footer_tools)}</h4>
          <ul>
            <li><a href="{tools_prefix}/tools/home-consumables-cost-calculator/">{esc(t_home_calc)}</a></li>
            <li><a href="{tools_prefix}/tools/year-schedule-planner/">{esc(t_year_plan)}</a></li>
            <li><a href="{tools_prefix}/tools/device-cost-per-day-calculator/">{esc(t_dev_calc)}</a></li>
            <li><a href="{tools_prefix}/tools/travel-exploration-calculator/">{esc(t_explore_calc)}</a></li>
            <li><a href="{tools_prefix}/tools/carplay-parked-video-checker/">{esc(t_cp_checker)}</a></li>
            <li><a href="{tools_prefix}/tools/running-shoe-mileage-calculator/">{esc(t_shoe_calc)}</a></li>
            <li><a href="{tools_prefix}/tools/oncehad-exif-scanner/">{esc(t_exif_scan)}</a></li>
            <li><a href="{tools_prefix}/tools/mistatlas-gpx-previewer/">{esc(t_gpx_prev)}</a></li>
            <li><a href="{tools_prefix}/tools/clackpaw-sound-tester/">{esc(t_clack_test)}</a></li>
            <li><a href="{tools_prefix}/tools/datemap-holiday-ics-gen/">{esc(t_holiday_ics)}</a></li>
            <li><a href="{tools_prefix}/guides/">{esc(t_guides)}</a></li>
          </ul>
        </div>
        <div class="footer-col">
          <h4>{esc(footer_links)}</h4>
          <ul>
            <li><a href="/de/">Deutsch (DE)</a> · <a href="/fr/">Français (FR)</a> · <a href="/es/">Español (ES)</a></li>
            <li><a href="{OSS_REPOS['hub']['url']}" target="_blank" rel="noopener">GitHub Open-Source Utilities</a></li>
            <li><a href="/llms.txt">llms.txt</a></li>
            <li><a href="/llms-full.txt">llms-full.txt</a></li>
            <li><a href="/sitemap.xml">{esc(t_sitemap)}</a></li>
            <li><a href="mailto:{esc(site['contact_email'])}">{esc(site['contact_email'])}</a></li>
          </ul>
        </div>
      </div>
      <div class="footer-bottom">
        <span>{esc(copyright_line)}</span>
        <a href="{alt_route}">{esc(lang_btn_title)}</a>
      </div>
    </div>
  </footer>
  {js_tag}
</body>
</html>
"""


def breadcrumb_html_and_ld(domain: str, items: list[tuple[str, str]]) -> tuple[str, dict[str, Any]]:
    parts = []
    ld_items = []
    for idx, (label, path) in enumerate(items, start=1):
        if idx > 1:
            parts.append('<span class="sep">/</span>')
        if idx < len(items):
            parts.append(f'<a href="{path}">{esc(label)}</a>')
        else:
            parts.append(f'<span>{esc(label)}</span>')
        ld_items.append({
            "@type": "ListItem",
            "position": idx,
            "name": label,
            "item": domain + path,
        })
    html_str = f'<nav class="breadcrumb" aria-label="Breadcrumb">{"".join(parts)}</nav>'
    ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": ld_items,
    }
    return html_str, ld


def faq_html_and_ld(faqs: list[dict[str, str]], heading: str) -> tuple[str, dict[str, Any]]:
    items_html = []
    ld_entities = []
    for i, item in enumerate(faqs):
        open_attr = " open" if i == 0 else ""
        items_html.append(
            f'<details class="faq-item"{open_attr}><summary>{esc(item["q"])}</summary><p>{esc(item["a"])}</p></details>'
        )
        ld_entities.append({
            "@type": "Question",
            "name": item["q"],
            "acceptedAnswer": {"@type": "Answer", "text": item["a"]},
        })
    block = f'<section><h2>{esc(heading)}</h2><div class="faq-list">{"".join(items_html)}</div></section>'
    ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": ld_entities,
    }
    return block, ld


def app_store_action_btn(app: dict[str, Any], lang: str, prefix: str, small: bool = False) -> str:
    is_zh = lang == "zh"
    sz = " btn-sm" if small else ""
    if app.get("coming_soon"):
        label = "即将上线 App Store" if is_zh else "Coming Soon on the App Store"
        if app.get("app_store_url"):
            return f'<a class="btn btn-dark{sz}" href="{app["app_store_url"]}" target="_blank" rel="noopener">{esc(label)}</a>'
        return f'<a class="btn btn-dark{sz}" href="{prefix}/{app["id"]}/support/">{esc(label)}</a>'
    if not app.get("app_store_url"):
        label = "即将上线 App Store" if is_zh else "Coming Soon on the App Store"
        return f'<a class="btn btn-dark{sz}" href="{prefix}/{app["id"]}/support/">{esc(label)}</a>'
    if app.get("id") == "mistatlas":
        label = ("App Store (iOS 1.0)" if small else "前往 App Store（iOS 1.0）") if is_zh else ("App Store (iOS 1.0)" if small else "View on App Store (iOS 1.0)")
        return f'<a class="btn btn-primary{sz}" href="{app["app_store_url"]}" target="_blank" rel="noopener">{esc(label)}</a>'
    label = ("App Store 下载" if small else "前往 App Store 下载") if is_zh else ("App Store" if small else "Download on the App Store")
    return f'<a class="btn btn-primary{sz}" href="{app["app_store_url"]}" target="_blank" rel="noopener">{esc(label)}</a>'


def app_cta_box(site: dict[str, Any], app_key: str, lang: str, extra_link: tuple[str, str] | None = None) -> str:
    app = site["apps"][app_key]
    loc = app[lang]
    prefix = "/zh" if lang == "zh" else ""
    learn_label = "了解详情" if lang == "zh" else "Explore App"
    extra_btn = ""
    if extra_link:
        extra_btn = f'<a class="btn btn-secondary btn-sm" href="{extra_link[1]}">{esc(extra_link[0])}</a>'
    return f"""
    <aside class="cta-box">
      <div class="cta-left">
        <img class="app-icon" src="{app['icon']}" alt="{esc(loc['name'])} icon" width="58" height="58" loading="lazy">
        <div>
          <h3>{esc(loc['full_name'])}</h3>
          <p>{esc(loc['short_desc'])}</p>
          <p style="margin-top:6px;font-size:12px;color:var(--text-light);">{esc(loc['pricing_note'])}</p>
        </div>
      </div>
      <div class="hero-actions">
        {app_store_action_btn(app, lang, prefix, small=True)}
        <a class="btn btn-secondary btn-sm" href="{prefix}/{app_key}/">{esc(learn_label)}</a>
        {extra_btn}
      </div>
    </aside>
    """


def build_home_pages(site: dict[str, Any], dueswap_guides: list[dict[str, Any]], dueswap_deep_guides: list[dict[str, Any]], datemap_guides: list[dict[str, Any]], oncehad_guides: list[dict[str, Any]], mistatlas_guides: list[dict[str, Any]], cabinreel_guides: list[dict[str, Any]], pacepip_guides: list[dict[str, Any]], clackpaw_guides: list[dict[str, Any]], pillar_guides: list[dict[str, Any]], sitemap_urls: list[str]) -> None:
    domain = site["domain"].rstrip("/")
    for lang in ("en", "zh"):
        is_zh = lang == "zh"
        prefix = "/zh" if is_zh else ""
        en_path = "/"
        title = (
            "PHKA Lab — 本地优先、克制耐用的独立 iOS 工具工作室"
            if is_zh
            else "PHKA Lab — Local-First, Privacy-Focused Indie iOS Utilities"
        )
        desc = (
            "PHKA Lab 独立 iOS 工具工作室官网：换新记 DueSwap、月览日历 DateMap、数码收藏盒 OnceHad、迷雾图志 MistAtlas、驻车影院 CabinReel、步豆 PacePip 与咔哒爪 ClackPaw，附 10 款免费在线交互工具、4 个开源工具仓与双语实用指南库。"
            if is_zh
            else "PHKA Lab builds privacy-focused, ad-free iOS utilities: DueSwap, DateMap, OnceHad, MistAtlas, CabinReel, PacePip, and ClackPaw — plus 10 free client-side web tools, 4 MIT open-source repos, and practical guides."
        )

        app_cards = []
        for idx, key in enumerate(("dueswap", "datemap", "oncehad", "mistatlas", "cabinreel", "pacepip", "clackpaw")):
            app = site["apps"][key]
            loc = app[lang]
            gauge = gauge_bar_html([17, 14, 19, 12, 15, 16, 18][idx], ["green", "amber", "green", "amber", "green", "green", "green"][idx])
            if key in ("mistatlas", "cabinreel"):
                pricing_pill = "试用订阅 / 终身买断" if is_zh else "Trial Sub / Lifetime"
            elif key == "dueswap":
                pricing_pill = "7 天免绑卡体验 · 买断无订阅" if is_zh else "7-Day No-Card Trial · One-Time"
            else:
                pricing_pill = "一次性买断无订阅" if is_zh else "One-Time Unlock"
            if key == "mistatlas":
                privacy_pill = "本机存储 · 零上传" if is_zh else "On-Device Storage"
            elif key == "cabinreel":
                privacy_pill = "纯自有片源 · P 档驻车" if is_zh else "BYOC · Park-Only"
            elif key == "dueswap":
                privacy_pill = "默认纯本机 · 可选 iCloud" if is_zh else "Local-First · Opt-In iCloud"
            elif key == "pacepip":
                privacy_pill = "纯本机 · 健康只读" if is_zh else "100% On-Device"
            elif key == "clackpaw":
                privacy_pill = "纯离线 · 无网络请求" if is_zh else "100% Offline · No Network"
            else:
                privacy_pill = "纯本机离线" if is_zh else "100% Offline"
            app_cards.append(f"""
            <article class="card">
              <div class="app-card-head">
                <img class="app-icon" src="{app['icon']}" alt="{esc(loc['name'])} icon" width="58" height="58">
                <div>
                  <h3 class="app-name">{esc(loc['name'])}</h3>
                  <p class="app-tagline">{esc(loc['tagline'])}</p>
                </div>
              </div>
              {gauge}
              <p style="margin:0;color:var(--text-muted);font-size:15px;">{esc(loc['short_desc'])}</p>
              <div class="pill-list">
                <span class="pill">{'iPhone & iPad' if key == 'dueswap' else 'iOS'}</span>
                <span class="pill">{privacy_pill}</span>
                <span class="pill pill-accent">{pricing_pill}</span>
              </div>
              <div class="hero-actions" style="margin-top:auto;padding-top:6px;">
                {app_store_action_btn(app, lang, prefix, small=True)}
                <a class="btn btn-secondary btn-sm" href="{prefix}/{key}/">{'产品详情' if is_zh else 'Learn More'}</a>
              </div>
            </article>
            """)

        featured_guides = [
            (dueswap_guides[0], "dueswap"),
            (datemap_guides[0], "datemap"),
            (oncehad_guides[0], "oncehad"),
        ]
        guide_cards = []
        for pg in pillar_guides:
            gl = pg[lang]
            url = f"{prefix}/guides/{pg['slug']}/"
            guide_cards.append(f"""
            <a class="related-card" href="{url}">
              <span class="pill pill-accent" style="margin-bottom:8px;display:inline-block;">{esc(gl['badge'])}</span>
              <strong>{esc(gl['title'])}</strong>
              <span>{esc(gl['tldr'][:110])}…</span>
            </a>
            """)
        for g, app_k in featured_guides:
            gl = g[lang]
            url = f"{prefix}/guides/{app_k}/{g['slug']}/"
            tag = site["apps"][app_k][lang]["name"]
            guide_cards.append(f"""
            <a class="related-card" href="{url}">
              <span class="pill" style="margin-bottom:8px;display:inline-block;">{esc(tag)}</span>
              <strong>{esc(gl['title'])}</strong>
              <span>{esc(gl['tldr'][:110])}…</span>
            </a>
            """)

        total_guides = len(dueswap_guides) + len(dueswap_deep_guides) + len(datemap_guides) + len(oncehad_guides) + len(mistatlas_guides) + len(cabinreel_guides) + len(pacepip_guides) + len(clackpaw_guides) + len(pillar_guides)
        oss_cards_html = "".join(
            f'<article class="card"><span class="pill" style="align-self:flex-start;">MIT Open Source · GitHub</span>'
            f'<h3 style="margin:0;font-size:17px;">{esc(r["name"])}</h3>'
            f'<p style="margin:0;color:var(--text-muted);font-size:14px;">{esc(r["zh_desc" if is_zh else "en_desc"])}</p>'
            f'<a class="btn btn-secondary btn-sm" style="align-self:flex-start;margin-top:auto;" href="{r["url"]}" target="_blank" rel="noopener">{"查看 GitHub 仓库 →" if is_zh else "View on GitHub →"}</a></article>'
            for r in (OSS_REPOS["hub"], OSS_REPOS["oncehad"], OSS_REPOS["mistatlas"], OSS_REPOS["cabinreel"])
        )
        matrix_html = (
            """
            <section class="section">
              <div class="container">
                <div class="section-head">
                  <div>
                    <h2>7 款 iOS 应用隐私架构与商业模式速览表</h2>
                    <p class="section-sub">全部 7 款应用零广告、零账号、零开发者服务器收集，并均配备专属零上传浏览器小工具。</p>
                  </div>
                </div>
                <div class="table-wrap">
                  <table class="spec-table">
                    <thead><tr><th>应用</th><th>数据与隐私架构</th><th>解锁模式</th><th>专属免费在线工具</th></tr></thead>
                    <tbody>
                      <tr><td><a href="/zh/dueswap/"><strong>换新记 DueSwap v1.5.0</strong></a></td><td>iPhone &amp; iPad 原生 · 默认纯本机 · 可选个人 iCloud 私有同步 · Data Not Collected</td><td>免绑卡 7 天全功能体验 + 一次买断 0 订阅</td><td><a href="/zh/tools/home-consumables-cost-calculator/">耗材年花费计算器</a></td></tr>
                      <tr><td><a href="/zh/datemap/"><strong>月览日历 DateMap v1.36</strong></a></td><td>原生 EventKit 双向同步 · 端侧照片 OCR 零上传</td><td>免费基础版 + 一次性 Pro 买断</td><td><a href="/zh/tools/datemap-holiday-ics-gen/">国际节假日 .ics 生成器</a></td></tr>
                      <tr><td><a href="/zh/oncehad/"><strong>数码收藏盒 OnceHad v1.2.0</strong></a></td><td>纯本机 EXIF 扫描零上传 · 可选 iCloud 私有文档备份</td><td>免费基础版 + 一次性 Pro 买断</td><td><a href="/zh/tools/oncehad-exif-scanner/">本地照片 EXIF 扫描器</a></td></tr>
                      <tr><td><a href="/zh/mistatlas/"><strong>迷雾图志 MistAtlas v1.1</strong></a></td><td>本机足迹存储 · 可选个人 iCloud 同步 · OpenFreeMap 矢量底图</td><td>免费像素大陆 + Pro 试用订阅 / 终身买断</td><td><a href="/zh/tools/mistatlas-gpx-previewer/">GPX/KML 迷雾轨迹预览器</a></td></tr>
                      <tr><td><a href="/zh/cabinreel/"><strong>驻车影院 CabinReel v1.2.0</strong></a></td><td>纯自有片源 BYOC · P 档驻车安全 · Keychain 本机加密凭据</td><td>免费本地播放 + Pro 试用订阅 / 终身买断</td><td><a href="/zh/tools/carplay-parked-video-checker/">CarPlay 驻车视频自查</a></td></tr>
                      <tr><td><a href="/zh/pacepip/"><strong>步豆 PacePip v1.0</strong></a></td><td>纯本机只读 Apple 健康 + 可选运动与健身 · 不写 iCloud · Data Not Collected</td><td>免费经典草地 + 一次性 Pro 买断</td><td><a href="/zh/tools/running-shoe-mileage-calculator/">跑鞋里程寿命计算器</a></td></tr>
                      <tr><td><a href="/zh/clackpaw/"><strong>咔哒爪 ClackPaw v1.0</strong></a></td><td>纯离线零联网请求 · 10 套本地 WAV 声包 · 约 32 MB 内存</td><td>一次性买断无订阅</td><td><a href="/zh/tools/clackpaw-sound-tester/">机械键音在线试音器</a></td></tr>
                    </tbody>
                  </table>
                </div>
              </div>
            </section>
            """
            if is_zh
            else """
            <section class="section">
              <div class="container">
                <div class="section-head">
                  <div>
                    <h2>7-App Privacy, Storage &amp; Pricing Matrix</h2>
                    <p class="section-sub">Every PHKA Lab iOS app ships with zero ads, zero developer accounts, and a free client-side companion web tool.</p>
                  </div>
                </div>
                <div class="table-wrap">
                  <table class="spec-table">
                    <thead><tr><th>App</th><th>Storage &amp; Privacy Model</th><th>Unlock Model</th><th>Free Companion Tool</th></tr></thead>
                    <tbody>
                      <tr><td><a href="/dueswap/"><strong>DueSwap v1.5.0</strong></a></td><td>Native iPhone &amp; iPad · Local-first default · Opt-in Apple CloudKit private sync · Data Not Collected</td><td>7-day no-card full trial + One-time Pro unlock</td><td><a href="/tools/home-consumables-cost-calculator/">Consumables Cost Calculator</a></td></tr>
                      <tr><td><a href="/datemap/"><strong>DateMap v1.36</strong></a></td><td>Two-way native EventKit sync · On-device photo OCR</td><td>Free core + One-time Pro unlock</td><td><a href="/tools/datemap-holiday-ics-gen/">Holiday &amp; ISO Week .ics Generator</a></td></tr>
                      <tr><td><a href="/oncehad/"><strong>OnceHad v1.2.0</strong></a></td><td>On-device photo EXIF scan (zero uploads) · Opt-in private iCloud backup</td><td>Free core + One-time Pro unlock</td><td><a href="/tools/oncehad-exif-scanner/">Local EXIF Phone Scanner</a></td></tr>
                      <tr><td><a href="/mistatlas/"><strong>MistAtlas v1.1</strong></a></td><td>On-device GPS footprints · Opt-in private iCloud sync · OpenFreeMap vector tiles</td><td>Free Pixel Realm + Trial Sub or Lifetime Pro</td><td><a href="/tools/mistatlas-gpx-previewer/">GPX/KML Fog Previewer</a></td></tr>
                      <tr><td><a href="/cabinreel/"><strong>CabinReel v1.2.0</strong></a></td><td>Bring Your Own Content (BYOC) · Park-only CarPlay · iOS Keychain credentials</td><td>Free local playback + Trial Sub or Lifetime Pro</td><td><a href="/tools/carplay-parked-video-checker/">CarPlay Parked Video Checker</a></td></tr>
                      <tr><td><a href="/pacepip/"><strong>PacePip v1.0</strong></a></td><td>100% on-device read-only Apple Health + optional Motion &amp; Fitness · Never written to iCloud · Data Not Collected</td><td>Free Classic Meadow + One-time Pro unlock</td><td><a href="/tools/running-shoe-mileage-calculator/">Running Shoe Mileage Calculator</a></td></tr>
                      <tr><td><a href="/clackpaw/"><strong>ClackPaw v1.0</strong></a></td><td>100% offline, zero network requests · 10 bundled WAV packs · ~32 MB RAM</td><td>One-time purchase, no subscription</td><td><a href="/tools/clackpaw-sound-tester/">Mechanical Key Sound Tester</a></td></tr>
                    </tbody>
                  </table>
                </div>
              </div>
            </section>
            """
        )
        if is_zh:
            body = f"""
            <section class="hero">
              <div class="container">
                <span class="hero-eyebrow">PHKA LAB · 独立 iOS 精密工具工作室</span>
                <h1>本地优先、克制耐用的日常 iPhone 精密工具</h1>
                <p class="hero-lead">我们把高频生活、探索与驻车场景做成打开即用的原生 iOS 工具，零账号、零广告、零开发者后台收集，提供透明的买断制方案。</p>
                <div class="hero-actions">
                  <a class="btn btn-primary" href="#apps">浏览 7 款 iOS App</a>
                  <a class="btn btn-secondary" href="/zh/tools/">打开 10 款免费在线工具</a>
                  <a class="btn btn-secondary" href="/zh/guides/">阅读 {total_guides} 篇实用指南</a>
                </div>
                <div class="principles">
                  <div class="principle-item"><strong>本地优先隐私</strong><span>免注册、无开发者后台上传、零广告追踪。</span></div>
                  <div class="principle-item"><strong>透明商业模式</strong><span>支持一次性买断选项，绝无暗箱扣费。</span></div>
                  <div class="principle-item"><strong>工业仪表美学</strong><span>高对比度等宽数字与直观进度条，一眼读懂状态。</span></div>
                  <div class="principle-item"><strong>原生系统融合</strong><span>深度适配小组件、EventKit 与 CarPlay 驻车规范。</span></div>
                </div>
              </div>
            </section>

            <section id="apps" class="section">
              <div class="container">
                <div class="section-head">
                  <div>
                    <h2>7 款独立 iOS 应用</h2>
                    <p class="section-sub">覆盖全屋耗材寿命、整月日程网格、个人数码档案、迷雾探索地图、P 档驻车影院、复古像素计步小宠与奶油机械风像素猫键盘。</p>
                  </div>
                </div>
                <div class="grid-2">{"".join(app_cards)}</div>
              </div>
            </section>

            <section class="section">
              <div class="container">
                <div class="section-head">
                  <div>
                    <h2>10 款免费在线实用工具（覆盖全部 7 款 App）</h2>
                    <p class="section-sub">无需登录、纯浏览器本机运行零上传：耗材年花费、全年视觉排期、国际节假日 .ics、数码日均成本、照片 EXIF 手机扫描、探索面积、GPX 迷雾预览、CarPlay 驻车自查、跑鞋寿命与机械键音试音器。</p>
                  </div>
                  <a class="btn btn-secondary btn-sm" href="/zh/tools/">查看全部 10 款工具 →</a>
                </div>
                <div class="grid-2">
                  <div class="card">
                    <span class="pill pill-accent" style="align-self:flex-start;">换新记配套工具</span>
                    <h3 style="margin:0;">全屋耗材年花费 & 下次换新计算器</h3>
                    <p style="margin:0;color:var(--text-muted);font-size:15px;">内置 16 款常见耗材预设，自由修改单价与周期，实时算出日均/月均/年化开销与最近到期日。</p>
                    <a class="btn btn-dark btn-sm" style="align-self:flex-start;margin-top:auto;" href="/zh/tools/home-consumables-cost-calculator/">立即计算 →</a>
                  </div>
                  <div class="card">
                    <span class="pill pill-accent" style="align-self:flex-start;">月览日历配套工具</span>
                    <h3 style="margin:0;">全年视觉月历与重要节点排期规划器</h3>
                    <p style="margin:0;color:var(--text-muted);font-size:15px;">添加考试、项目、假期与纪念日单日/跨天区间，实时渲染 12 个月色带总览并一键导出标准 .ics 导入 iPhone。</p>
                    <a class="btn btn-dark btn-sm" style="align-self:flex-start;margin-top:auto;" href="/zh/tools/year-schedule-planner/">开始排期 →</a>
                  </div>
                  <div class="card">
                    <span class="pill pill-accent" style="align-self:flex-start;">数码收藏盒配套工具</span>
                    <h3 style="margin:0;">手机 / 耳机 / 手表日均持有成本计算器</h3>
                    <p style="margin:0;color:var(--text-muted);font-size:15px;">输入入手日期、实际入手价与可选二手残值，即时算出已服役天数、真实日均持有成本与回本进度条。</p>
                    <a class="btn btn-dark btn-sm" style="align-self:flex-start;margin-top:auto;" href="/zh/tools/device-cost-per-day-calculator/">立即计算 →</a>
                  </div>
                  <div class="card">
                    <span class="pill pill-accent" style="align-self:flex-start;">迷雾图志配套工具</span>
                    <h3 style="margin:0;">旅行探索面积与城市迷雾覆盖率计算器</h3>
                    <p style="margin:0;color:var(--text-muted);font-size:15px;">输入步行/骑行公里数与探索城市，实时算出已点亮面积（km²）、折合足球场数及城市城区占比。</p>
                    <a class="btn btn-dark btn-sm" style="align-self:flex-start;margin-top:auto;" href="/zh/tools/travel-exploration-calculator/">开始测算 →</a>
                  </div>
                  <div class="card">
                    <span class="pill pill-accent" style="align-self:flex-start;">驻车影院配套工具</span>
                    <h3 style="margin:0;">CarPlay 驻车视频兼容性与 NAS 协议自查工具</h3>
                    <p style="margin:0;color:var(--text-muted);font-size:15px;">选择 iOS 版本、车机固件与片源类型（本地 MP4/MOV、WebDAV、SMB、Emby、M3U），一键自查兼容性与 NAS 接入清单。</p>
                    <a class="btn btn-dark btn-sm" style="align-self:flex-start;margin-top:auto;" href="/zh/tools/carplay-parked-video-checker/">立即自查 →</a>
                  </div>
                  <div class="card">
                    <span class="pill pill-accent" style="align-self:flex-start;">步豆配套工具</span>
                    <h3 style="margin:0;">跑鞋里程寿命与退役日期计算器</h3>
                    <p style="margin:0;color:var(--text-muted);font-size:15px;">支持公里/英里切换，按跑鞋类型、周跑量、路面与已跑里程即时算出剩余寿命%、预计退役日期与单公里折旧。</p>
                    <a class="btn btn-dark btn-sm" style="align-self:flex-start;margin-top:auto;" href="/zh/tools/running-shoe-mileage-calculator/">立即测算 →</a>
                  </div>
                  <div class="card">
                    <span class="pill pill-accent" style="align-self:flex-start;">数码收藏盒配套工具</span>
                    <h3 style="margin:0;">本地照片 EXIF 历代手机历史扫描器</h3>
                    <p style="margin:0;color:var(--text-muted);font-size:15px;">拖拽本地 JPEG/HEIC/TIFF 照片，零上传在浏览器内存中解析历代用过的手机型号与时间线。</p>
                    <a class="btn btn-dark btn-sm" style="align-self:flex-start;margin-top:auto;" href="/zh/tools/oncehad-exif-scanner/">开始本地扫描 →</a>
                  </div>
                  <div class="card">
                    <span class="pill pill-accent" style="align-self:flex-start;">迷雾图志配套工具</span>
                    <h3 style="margin:0;">本地 GPX / KML 迷雾轨迹预览与面积估算器</h3>
                    <p style="margin:0;color:var(--text-muted);font-size:15px;">纯本机解析 GPX/KML 轨迹文件，估算点亮面积（km²）、总里程并识别异常 GPS 漂移尖刺点。</p>
                    <a class="btn btn-dark btn-sm" style="align-self:flex-start;margin-top:auto;" href="/zh/tools/mistatlas-gpx-previewer/">预览 GPX 轨迹 →</a>
                  </div>
                  <div class="card">
                    <span class="pill pill-accent" style="align-self:flex-start;">咔哒爪配套工具</span>
                    <h3 style="margin:0;">机械键音在线试音器 &amp; 48 MB 内存安全指南</h3>
                    <p style="margin:0;color:var(--text-muted);font-size:15px;">浏览器内置 Web Audio 合成器实时试听多种机械轴体敲击音，并直观拆解 iOS 第三方键盘 48 MB 内存红线。</p>
                    <a class="btn btn-dark btn-sm" style="align-self:flex-start;margin-top:auto;" href="/zh/tools/clackpaw-sound-tester/">在线试音 →</a>
                  </div>
                  <div class="card">
                    <span class="pill pill-accent" style="align-self:flex-start;">月览日历配套工具</span>
                    <h3 style="margin:0;">国际节假日与 ISO 周数全年 .ics 日历生成器</h3>
                    <p style="margin:0;color:var(--text-muted);font-size:15px;">一键勾选欧美及多国法定节假日与 ISO 周数，离线生成标准 .ics 文件直接导入 iPhone 日历与月览日历。</p>
                    <a class="btn btn-dark btn-sm" style="align-self:flex-start;margin-top:auto;" href="/zh/tools/datemap-holiday-ics-gen/">生成 .ics 文件 →</a>
                  </div>
                </div>
              </div>
            </section>

            {matrix_html}

            <section class="section">
              <div class="container">
                <div class="section-head">
                  <div>
                    <h2>开源离线工具仓库（GitHub · MIT 协议）</h2>
                    <p class="section-sub">全部零第三方 Python 依赖、纯本地运行，可配合 PHKA Lab 原生 iOS 工具或独立在终端使用。</p>
                  </div>
                </div>
                <div class="grid-2">{oss_cards_html}</div>
              </div>
            </section>

            <section class="section">
              <div class="container">
                <div class="section-head">
                  <div>
                    <h2>精选权威指南库</h2>
                    <p class="section-sub">涵盖 {len(dueswap_guides) + len(dueswap_deep_guides)} 篇耗材指南、{len(datemap_guides)} 篇月历指南、{len(oncehad_guides)} 篇数码指南、{len(mistatlas_guides)} 篇迷雾探索指南、{len(cabinreel_guides)} 篇 CarPlay 指南、{len(pacepip_guides)} 篇计步跑鞋指南与 {len(clackpaw_guides)} 篇离线键盘指南。</p>
                  </div>
                  <a class="btn btn-secondary btn-sm" href="/zh/guides/">浏览全部 {total_guides} 篇指南 →</a>
                </div>
                <div class="related-grid">{"".join(guide_cards)}</div>
              </div>
            </section>
            """
        else:
            body = f"""
            <section class="hero">
              <div class="container">
                <span class="hero-eyebrow">PHKA LAB · INDEPENDENT iOS UTILITY STUDIO</span>
                <h1>Local-first iPhone instruments built to last — with zero ads.</h1>
                <p class="hero-lead">We craft calm, tactile native iOS utilities that keep your data on your iPhone, respect your attention with zero ad trackers, and offer transparent lifetime unlock options.</p>
                <div class="hero-actions">
                  <a class="btn btn-primary" href="#apps">Explore Our 7 Apps</a>
                  <a class="btn btn-secondary" href="/tools/">Try 10 Free Web Tools</a>
                  <a class="btn btn-secondary" href="/guides/">Read {total_guides} Practical Guides</a>
                </div>
                <div class="principles">
                  <div class="principle-item"><strong>Local-First Privacy</strong><span>No accounts, no third-party tracking SDKs, zero developer server uploads.</span></div>
                  <div class="principle-item"><strong>Fair Pricing</strong><span>One-time lifetime unlock options across our apps, zero ad banners.</span></div>
                  <div class="principle-item"><strong>Precision Instrument UI</strong><span>Tabular numbers, crisp gauges, original map skins, and zero visual noise.</span></div>
                  <div class="principle-item"><strong>Deep iOS Integration</strong><span>Native WidgetKit widgets, EventKit sync, and official CarPlay Video support.</span></div>
                </div>
              </div>
            </section>

            <section id="apps" class="section">
              <div class="container">
                <div class="section-head">
                  <div>
                    <h2>Seven Focused iOS Utilities</h2>
                    <p class="section-sub">Household consumables, whole-month calendar widgets, personal device archives, fog exploration maps, parked CarPlay BYOC video, retro pixel step companions, and offline pixel-cat keyboards.</p>
                  </div>
                </div>
                <div class="grid-2">{"".join(app_cards)}</div>
              </div>
            </section>

            <section class="section">
              <div class="container">
                <div class="section-head">
                  <div>
                    <h2>10 Free Interactive Web Tools (Every App Covered)</h2>
                    <p class="section-sub">100% client-side, zero uploads, zero sign-up. Covers consumables spend, .ics planners &amp; holidays, device cost &amp; EXIF scanning, fog &amp; GPX previewing, CarPlay checks, running shoe mileage, and mechanical key sound testing.</p>
                  </div>
                  <a class="btn btn-secondary btn-sm" href="/tools/">All 10 Tools →</a>
                </div>
                <div class="grid-2">
                  <div class="card">
                    <span class="pill pill-accent" style="align-self:flex-start;">DueSwap Companion</span>
                    <h3 style="margin:0;">Home Consumables Annual Cost Calculator</h3>
                    <p style="margin:0;color:var(--text-muted);font-size:15px;">Toggle 16 home & auto presets, customize prices and swap cycles, and see daily/monthly/annual upkeep totals plus next swap dates.</p>
                    <a class="btn btn-dark btn-sm" style="align-self:flex-start;margin-top:auto;" href="/tools/home-consumables-cost-calculator/">Open Calculator →</a>
                  </div>
                  <div class="card">
                    <span class="pill pill-accent" style="align-self:flex-start;">DateMap Companion</span>
                    <h3 style="margin:0;">Year Visual Schedule & Milestone Planner</h3>
                    <p style="margin:0;color:var(--text-muted);font-size:15px;">Plot exams, project sprints, holidays, and anniversaries across 12 visual color strips and export a standard .ics calendar straight to iPhone.</p>
                    <a class="btn btn-dark btn-sm" style="align-self:flex-start;margin-top:auto;" href="/tools/year-schedule-planner/">Open Planner →</a>
                  </div>
                  <div class="card">
                    <span class="pill pill-accent" style="align-self:flex-start;">OnceHad Companion</span>
                    <h3 style="margin:0;">Phone, Earbuds & Watch Cost-Per-Day</h3>
                    <p style="margin:0;color:var(--text-muted);font-size:15px;">Enter purchase date, price paid, and optional resale value to calculate active service days, real cost per day, and target lifespan progress.</p>
                    <a class="btn btn-dark btn-sm" style="align-self:flex-start;margin-top:auto;" href="/tools/device-cost-per-day-calculator/">Open Calculator →</a>
                  </div>
                  <div class="card">
                    <span class="pill pill-accent" style="align-self:flex-start;">MistAtlas Companion</span>
                    <h3 style="margin:0;">Travel Exploration Area & Fog Coverage Calculator</h3>
                    <p style="margin:0;color:var(--text-muted);font-size:15px;">Convert walking/cycling kilometers and daily radius into cleared km², equivalent soccer pitches, city coverage percentage, and explorer rank.</p>
                    <a class="btn btn-dark btn-sm" style="align-self:flex-start;margin-top:auto;" href="/tools/travel-exploration-calculator/">Open Calculator →</a>
                  </div>
                  <div class="card">
                    <span class="pill pill-accent" style="align-self:flex-start;">CabinReel Companion</span>
                    <h3 style="margin:0;">CarPlay Parked Video & NAS Compatibility Checker</h3>
                    <p style="margin:0;color:var(--text-muted);font-size:15px;">Check iOS 26.4+ and head-unit MFi video compatibility, audio fallback behavior, and private NAS (WebDAV/SMB/Emby) setup checklist.</p>
                    <a class="btn btn-dark btn-sm" style="align-self:flex-start;margin-top:auto;" href="/tools/carplay-parked-video-checker/">Open Checker →</a>
                  </div>
                  <div class="card">
                    <span class="pill pill-accent" style="align-self:flex-start;">PacePip Companion</span>
                    <h3 style="margin:0;">Running Shoe Mileage &amp; Retirement Calculator</h3>
                    <p style="margin:0;color:var(--text-muted);font-size:15px;">Switch miles or km, pick shoe type, surface, weekly mileage &amp; current distance to estimate remaining %, retirement date, and cost per mile/km.</p>
                    <a class="btn btn-dark btn-sm" style="align-self:flex-start;margin-top:auto;" href="/tools/running-shoe-mileage-calculator/">Open Calculator →</a>
                  </div>
                  <div class="card">
                    <span class="pill pill-accent" style="align-self:flex-start;">OnceHad Companion</span>
                    <h3 style="margin:0;">Local Photo EXIF Phone History Scanner</h3>
                    <p style="margin:0;color:var(--text-muted);font-size:15px;">Drop local JPEG, HEIC, or TIFF photos to inspect EXIF Make, Model, and DateTimeOriginal directly in browser memory — zero bytes uploaded.</p>
                    <a class="btn btn-dark btn-sm" style="align-self:flex-start;margin-top:auto;" href="/tools/oncehad-exif-scanner/">Scan Local Photos →</a>
                  </div>
                  <div class="card">
                    <span class="pill pill-accent" style="align-self:flex-start;">MistAtlas Companion</span>
                    <h3 style="margin:0;">Local GPX / KML Fog Previewer &amp; Footprint Estimator</h3>
                    <p style="margin:0;color:var(--text-muted);font-size:15px;">Parse local GPX/KML tracks privately in your browser to preview cleared fog footprints (km²), total distance, and GPS drift spike diagnostics.</p>
                    <a class="btn btn-dark btn-sm" style="align-self:flex-start;margin-top:auto;" href="/tools/mistatlas-gpx-previewer/">Preview GPX Track →</a>
                  </div>
                  <div class="card">
                    <span class="pill pill-accent" style="align-self:flex-start;">ClackPaw Companion</span>
                    <h3 style="margin:0;">Mechanical Key Sound Tester &amp; 48 MB iOS Safety Guide</h3>
                    <p style="margin:0;color:var(--text-muted);font-size:15px;">Audition tactile mechanical key acoustics via Web Audio with zero audio CDN downloads, plus an interactive breakdown of iOS keyboard RAM safety.</p>
                    <a class="btn btn-dark btn-sm" style="align-self:flex-start;margin-top:auto;" href="/tools/clackpaw-sound-tester/">Test Key Sounds →</a>
                  </div>
                  <div class="card">
                    <span class="pill pill-accent" style="align-self:flex-start;">DateMap Companion</span>
                    <h3 style="margin:0;">International Holiday &amp; ISO Week .ics Generator</h3>
                    <p style="margin:0;color:var(--text-muted);font-size:15px;">Generate clean, offline-built .ics calendars for US/EU/global public holidays and ISO week numbers ready for one-tap Apple Calendar &amp; DateMap import.</p>
                    <a class="btn btn-dark btn-sm" style="align-self:flex-start;margin-top:auto;" href="/tools/datemap-holiday-ics-gen/">Generate .ics →</a>
                  </div>
                </div>
              </div>
            </section>

            {matrix_html}

            <section class="section">
              <div class="container">
                <div class="section-head">
                  <div>
                    <h2>Open-Source Companion Repositories (MIT · GitHub)</h2>
                    <p class="section-sub">Zero-dependency Python CLIs &amp; offline HTML utilities you can audit and run locally alongside PHKA Lab iOS apps.</p>
                  </div>
                </div>
                <div class="grid-2">{oss_cards_html}</div>
              </div>
            </section>

            <section class="section">
              <div class="container">
                <div class="section-head">
                  <div>
                    <h2>Featured Reference Guides</h2>
                    <p class="section-sub">{len(dueswap_guides) + len(dueswap_deep_guides)} swap guides, {len(datemap_guides)} calendar guides, {len(oncehad_guides)} device archive guides, {len(mistatlas_guides)} fog exploration guides, {len(cabinreel_guides)} CarPlay guides, {len(pacepip_guides)} step/shoe guides, and {len(clackpaw_guides)} offline keyboard guides.</p>
                  </div>
                  <a class="btn btn-secondary btn-sm" href="/guides/">Browse All {total_guides} Guides →</a>
                </div>
                <div class="related-grid">{"".join(guide_cards)}</div>
              </div>
            </section>
            """

        ld = [
            {
                "@context": "https://schema.org",
                "@type": "Organization",
                "name": site["studio_name"],
                "url": domain + "/",
                "email": site["contact_email"],
                "founder": {"@type": "Person", "name": site["founder"]},
                "sameAs": [
                    OSS_REPOS["hub"]["url"],
                    OSS_REPOS["oncehad"]["url"],
                    OSS_REPOS["mistatlas"]["url"],
                    OSS_REPOS["cabinreel"]["url"],
                ],
            },
            {
                "@context": "https://schema.org",
                "@type": "WebSite",
                "name": site["studio_name"],
                "url": domain + (prefix + "/" if prefix else "/"),
                "inLanguage": "zh-Hans" if is_zh else "en",
            },
        ]
        html_out = render_page(
            site=site,
            lang=lang,
            en_path=en_path,
            title=title,
            description=desc,
            body_html=body,
            active_nav="home",
            json_ld=ld,
        )
        rel = "zh/index.html" if is_zh else "index.html"
        write_text(rel, html_out)
        sitemap_urls.append(domain + ("/zh/" if is_zh else "/"))


def build_app_pages(
    site: dict[str, Any],
    dueswap_guides: list[dict[str, Any]],
    dueswap_deep_guides: list[dict[str, Any]],
    datemap_guides: list[dict[str, Any]],
    oncehad_guides: list[dict[str, Any]],
    mistatlas_guides: list[dict[str, Any]],
    cabinreel_guides: list[dict[str, Any]],
    pacepip_guides: list[dict[str, Any]],
    clackpaw_guides: list[dict[str, Any]],
    pillar_guides: list[dict[str, Any]],
    sitemap_urls: list[str],
) -> None:
    domain = site["domain"].rstrip("/")
    pillar_by_app = {pg["app_key"]: pg for pg in pillar_guides}
    guides_map = {
        "dueswap": dueswap_deep_guides[:3] + dueswap_guides[:3],
        "datemap": datemap_guides[:6],
        "oncehad": oncehad_guides[:6],
        "mistatlas": mistatlas_guides[:6],
        "cabinreel": cabinreel_guides[:6],
        "pacepip": pacepip_guides[:6],
        "clackpaw": clackpaw_guides[:6],
    }
    tool_links = {
        "dueswap": [("全屋耗材年花费计算器", "Home Consumables Calculator", "/tools/home-consumables-cost-calculator/")],
        "datemap": [
            ("国际节假日 .ics 生成器", "Holiday & ISO Week .ics Generator", "/tools/datemap-holiday-ics-gen/"),
            ("全年视觉月历排期规划器", "Year Visual Schedule Planner", "/tools/year-schedule-planner/"),
        ],
        "oncehad": [
            ("本地照片 EXIF 手机扫描器", "Local Photo EXIF Phone Scanner", "/tools/oncehad-exif-scanner/"),
            ("数码产品日均成本计算器", "Device Cost-Per-Day Calculator", "/tools/device-cost-per-day-calculator/"),
        ],
        "mistatlas": [
            ("GPX/KML 迷雾轨迹预览器", "GPX/KML Fog Previewer", "/tools/mistatlas-gpx-previewer/"),
            ("旅行探索面积计算器", "Travel Exploration Calculator", "/tools/travel-exploration-calculator/"),
        ],
        "cabinreel": [("CarPlay 驻车视频自查工具", "CarPlay Video Checker", "/tools/carplay-parked-video-checker/")],
        "pacepip": [("跑鞋里程寿命计算器", "Running Shoe Mileage Calculator", "/tools/running-shoe-mileage-calculator/")],
        "clackpaw": [("机械键音在线试音器", "Mechanical Key Sound Tester", "/tools/clackpaw-sound-tester/")],
    }

    for app_key in ("dueswap", "datemap", "oncehad", "mistatlas", "cabinreel", "pacepip", "clackpaw"):
        app = site["apps"][app_key]
        for lang in ("en", "zh"):
            is_zh = lang == "zh"
            prefix = "/zh" if is_zh else ""
            loc = app[lang]
            en_path = f"/{app_key}/"
            bc_html, bc_ld = breadcrumb_html_and_ld(
                domain,
                [("首页" if is_zh else "Home", f"{prefix}/"), (loc["name"], f"{prefix}/{app_key}/")],
            )
            faq_block, faq_ld = faq_html_and_ld(loc["faqs"], "常见问题" if is_zh else "Frequently Asked Questions")

            highlights_li = "".join(f"<li>{esc(h)}</li>" for h in loc["highlights"])
            shots_html = "".join(
                f'<figure class="shot-card" style="margin:0;"><img src="{s["src"]}" alt="{esc(s["caption"])}" loading="lazy"><figcaption class="shot-cap">{esc(s["caption"])}</figcaption></figure>'
                for s in loc["screenshots"]
            )
            related_cards_list = []
            if app_key in pillar_by_app:
                pg = pillar_by_app[app_key]
                pgl = pg[lang]
                related_cards_list.append(
                    f'<a class="related-card" href="{prefix}/guides/{pg["slug"]}/">'
                    f'<span class="pill pill-accent" style="margin-bottom:6px;display:inline-block;">{esc(pgl["badge"])}</span>'
                    f'<strong>{esc(pgl["title"])}</strong><span>{esc(pgl["tldr"][:95])}…</span></a>'
                )
            for g in guides_map.get(app_key, []):
                related_cards_list.append(
                    f'<a class="related-card" href="{prefix}/guides/{app_key}/{g["slug"]}/"><strong>{esc(g[lang]["title"])}</strong><span>{esc(g[lang]["tldr"][:95])}…</span></a>'
                )
            related_html = "".join(related_cards_list)

            banner_html = ""
            if app_key in ("dueswap", "mistatlas", "cabinreel"):
                banner_html = f'<div class="hero-banner"><img src="{app["header_image"]}" alt="{esc(loc["full_name"])}"></div>'

            tool_btn = ""
            if app_key in tool_links:
                tool_btn = "".join(
                    f'<a class="btn btn-secondary" href="{prefix}{t_path}">{esc(zh_l if is_zh else en_l)}</a>'
                    for zh_l, en_l, t_path in tool_links[app_key]
                )

            oss_box_html = ""
            if app_key in OSS_REPOS:
                repo = OSS_REPOS[app_key]
                oss_box_html = f"""
              <section class="section">
                <div class="card">
                  <span class="pill pill-accent" style="align-self:flex-start;">{'MIT 开源配套命令行工具 · GitHub' if is_zh else 'MIT OPEN-SOURCE COMPANION CLI · GITHUB'}</span>
                  <h2 style="margin:8px 0 6px;font-size:20px;">{esc(repo['name'])}</h2>
                  <p style="margin:0 0 14px;color:var(--text-muted);font-size:15px;">{esc(repo['zh_desc' if is_zh else 'en_desc'])}</p>
                  <div class="hero-actions" style="margin:0;">
                    <a class="btn btn-dark btn-sm" href="{repo['url']}" target="_blank" rel="noopener">{'查看 GitHub 开源仓 →' if is_zh else 'View Repository on GitHub →'}</a>
                    <a class="btn btn-secondary btn-sm" href="{OSS_REPOS['hub']['url']}" target="_blank" rel="noopener">{'全部 PHKA Lab 开源工具' if is_zh else 'All PHKA Lab Open-Source Utilities'}</a>
                  </div>
                </div>
              </section>"""

            if app_key == "cabinreel":
                eyebrow_text = "iOS 26.4+ · P 档驻车安全 · 纯自有片源 BYOC" if is_zh else "iOS 26.4+ · PARK-ONLY CARPLAY · BYOC"
            elif app_key == "mistatlas":
                eyebrow_text = "iOS 1.1 · 本机足迹与可选 iCloud 同步 · 灵活 Pro" if is_zh else "iOS 1.1 · ON-DEVICE FOOTPRINTS & OPT-IN iCLOUD · FLEXIBLE PRO"
            elif app_key == "dueswap":
                eyebrow_text = "iOS / iPadOS 1.5.0 · 默认纯本机 · 免绑卡 7 天全功能体验" if is_zh else "iOS / iPadOS 1.5.0 · LOCAL-FIRST · 7-DAY NO-CARD TRIAL"
            elif app_key == "pacepip":
                eyebrow_text = "iOS 17+ · 纯本机离线 · 交互式像素宠小组件" if is_zh else "iOS 17+ · 100% ON-DEVICE · INTERACTIVE PIXEL PET WIDGET"
            elif app_key == "clackpaw":
                eyebrow_text = "iOS · 纯离线 · 无网络请求 · 像素猫机械风键盘" if is_zh else "iOS · 100% OFFLINE · NO NETWORK REQUESTS · PIXEL CAT KEYBOARD"
            elif app.get("coming_soon"):
                eyebrow_text = "iOS · 即将上线 · 本地优先" if is_zh else "iOS · COMING SOON · LOCAL-FIRST"
            else:
                eyebrow_text = "iOS · 离线无订阅" if is_zh else "iOS · OFFLINE · NO SUBSCRIPTION"

            related_section_html = ""
            if related_html:
                related_section_html = f"""
              <section class="section">
                <div class="section-head">
                  <h2>{'精选实用指南' if is_zh else 'Related Practical Guides'}</h2>
                  <a class="btn btn-secondary btn-sm" href="{prefix}/guides/">{'全部指南 →' if is_zh else 'All Guides →'}</a>
                </div>
                <div class="related-grid">{related_html}</div>
              </section>"""

            body = f"""
            <div class="container">
              {bc_html}
              <section class="hero" style="padding-top:20px;">
                <div class="app-card-head" style="margin-bottom:18px;">
                  <img class="app-icon app-icon-lg" src="{app['icon']}" alt="{esc(loc['name'])} icon" width="76" height="76">
                  <div>
                    <span class="hero-eyebrow" style="margin-bottom:6px;">{eyebrow_text}</span>
                    <h1 style="margin:0;">{esc(loc['full_name'])}</h1>
                  </div>
                </div>
                <p class="hero-lead">{esc(loc['hero_desc'])}</p>
                <p style="font-size:14px;color:var(--text-light);margin:-12px 0 24px;">{esc(loc['pricing_note'])}</p>
                <div class="hero-actions">
                  {app_store_action_btn(app, lang, prefix, small=False)}
                  {tool_btn}
                  <a class="btn btn-secondary" href="{prefix}/guides/">{'查看相关指南' if is_zh else 'Browse Guides'}</a>
                  <a class="btn btn-secondary btn-sm" href="{prefix}/{app_key}/support/">{'官方支持' if is_zh else 'Support'}</a>
                  <a class="btn btn-secondary btn-sm" href="{prefix}/{app_key}/privacy/">{'隐私政策' if is_zh else 'Privacy Policy'}</a>
                </div>
                {banner_html}
              </section>

              <section class="section">
                <div class="section-head">
                  <h2>{'核心特性' if is_zh else 'Key Capabilities'}</h2>
                </div>
                <div class="card prose">
                  <ul style="margin:0;">{highlights_li}</ul>
                </div>
              </section>

              <section class="section">
                <div class="section-head">
                  <h2>{'视觉与界面预览' if is_zh else 'Visual Preview'}</h2>
                </div>
                <div class="shot-grid">{shots_html}</div>
              </section>
              {oss_box_html}
              <section class="section">
                {faq_block}
              </section>
              {related_section_html}
            </div>
            """

            app_category = "UtilitiesApplication"
            if app_key == "mistatlas":
                app_category = "TravelApplication"
            elif app_key == "cabinreel":
                app_category = "EntertainmentApplication"
            elif app_key == "pacepip":
                app_category = "HealthAndFitnessApplication"

            soft_ld: dict[str, Any] = {
                "@context": "https://schema.org",
                "@type": "SoftwareApplication",
                "name": loc["full_name"],
                "softwareVersion": app.get("software_version", "1.0"),
                "operatingSystem": "iOS, iPadOS" if app_key == "dueswap" else "iOS",
                "applicationCategory": app_category,
                "url": domain + f"{prefix}/{app_key}/",
                "description": loc["short_desc"],
                "author": {"@type": "Organization", "name": site["studio_name"]},
                "offers": {
                    "@type": "Offer",
                    "price": "0",
                    "priceCurrency": "USD",
                    "description": loc["pricing_note"],
                },
            }
            if app.get("app_store_url"):
                soft_ld["downloadUrl"] = app["app_store_url"]
                soft_ld["sameAs"] = [app["app_store_url"], f"{domain}/{app_key}/"]
            else:
                soft_ld["sameAs"] = [f"{domain}/{app_key}/"]
            if app_key in OSS_REPOS:
                soft_ld["sameAs"].append(OSS_REPOS[app_key]["url"])

            html_out = render_page(
                site=site,
                lang=lang,
                en_path=en_path,
                title=f"{loc['full_name']} | PHKA Lab",
                description=loc["short_desc"],
                body_html=body,
                active_nav=app_key,
                json_ld=[soft_ld, faq_ld, bc_ld],
                og_image=app["header_image"],
            )
            rel = f"zh/{app_key}/index.html" if is_zh else f"{app_key}/index.html"
            write_text(rel, html_out)
            sitemap_urls.append(domain + f"{prefix}/{app_key}/")


def build_support_and_privacy_pages(site: dict[str, Any], sitemap_urls: list[str]) -> None:
    domain = site["domain"].rstrip("/")
    effective_date = site["lastmod"]
    support_email = site.get("support_email", site["contact_email"])

    tool_links = {
        "dueswap": ("全屋耗材年花费计算器", "Home Consumables Calculator", "/tools/home-consumables-cost-calculator/"),
        "datemap": ("全年视觉月历排期规划器", "Year Visual Schedule Planner", "/tools/year-schedule-planner/"),
        "oncehad": ("数码产品日均成本计算器", "Device Cost-Per-Day Calculator", "/tools/device-cost-per-day-calculator/"),
        "mistatlas": ("旅行探索面积计算器", "Travel Exploration Calculator", "/tools/travel-exploration-calculator/"),
        "cabinreel": ("CarPlay 驻车视频自查工具", "CarPlay Video Checker", "/tools/carplay-parked-video-checker/"),
        "pacepip": ("跑鞋里程寿命计算器", "Running Shoe Mileage Calculator", "/tools/running-shoe-mileage-calculator/"),
    }

    privacy_specific = {
        "dueswap": {
            "en": "By default, all tracked consumables, custom model numbers, spare stock counts, part photos, swap history, and cost ledgers stay strictly on your iPhone or iPad with zero accounts and zero network traffic. Apple native iCloud private sync (Pro) is off by default; only when you manually enable it does DueSwap sync across your iPhone and iPad via Apple CloudKit Private Database inside your own personal iCloud storage, where the developer can never read, access, or collect your data. Local backup exports a self-contained .dueswap ZIP archive including part photos (100% compatible with legacy plain JSON backups), and local notification permission is requested only if you turn on swap reminders.",
            "zh": "换新记（DueSwap）默认采用纯本机存储（支持 iPhone 与 iPad）、无需注册账号，Apple iCloud 私有同步默认关闭，关闭状态下零任何网络访问。仅在你手动开启 Pro 权益的「iCloud 私有同步」开关后，耗材清单、换新历史、设置与实物照片才会通过 Apple CloudKit Private Database 加密存储于你个人的 Apple iCloud 私有空间，在你的 iPhone 与 iPad 间私有同步，开发者无法读取、收集、访问、分析或共享任何用户数据（符合 App Store Data Not Collected 口径）。本地打包备份已升级为含实物照片的 .dueswap ZIP 归档文件（同时 100% 兼容历史纯 JSON 备份），完全由你自行保管迁移；仅在你主动开启提醒时申请本地通知权限。",
        },
        "datemap": {
            "en": "DateMap reads and writes Apple Calendar events and Apple Reminders strictly on-device via Apple's native EventKit framework only after you explicitly grant permission. If you optionally grant location permission (e.g., for local calendar context), it is processed locally on-device and is never transmitted to any developer server.",
            "zh": "月览日历（DateMap）仅在你明确授权后，通过苹果原生框架在设备本地读写系统日历、提醒事项及可选的定位信息，绝不上传至任何开发者服务器，也无需注册或登录任何第三方账号。",
        },
        "oncehad": {
            "en": "Your entire personal archive of phones, earbuds, and smartwatches — including purchase dates, prices, resale values, and personal notes — stays locally on your iPhone. Local Photo EXIF scanning reads device model tags strictly on-device with zero photo uploads. OnceHad v1.2.0 includes offline local backup file export and optional private iCloud document backup under your own Apple Account, with zero developer servers.",
            "zh": "你的全部手机、耳机与电子手表个人档案（含入手日期、购买价格、二手残值与备注）均保存在你的 iPhone 本地。本地照片 EXIF 扫描仅在设备端读取设备机型元数据，绝不上传原图。数码收藏盒 v1.2.0 支持纯本机离线备份文件导出与可选个人 iCloud 私有文档备份，零开发者服务器。",
        },
        "mistatlas": {
            "en": "MistAtlas v1.1 accesses device GPS location (standard WGS-84 coordinates) strictly to clear your personal exploration fog and compute explored area, distance, and regional achievements on your iPhone — supporting foreground tracking as well as optional user-enabled background fog clearing and Live Activities. Personal footprints stay on your iPhone with optional private iCloud sync under your own Apple Account, zero developer accounts, zero developer servers, and zero ad tracking. Base vector map tiles load on demand from OpenFreeMap (tiles.openfreemap.org) without transmitting your GPS history.",
            "zh": "迷雾图志（MistAtlas）v1.1 仅在你授权后读取设备 GPS 定位（标准 WGS-84 坐标），用于在本地实时点亮探索迷雾并统计探索面积、里程与区域成就，支持前台记录及可选开启的后台持续除雾与灵动岛/实时活动状态展示。全部个人足迹保存在本机，支持可选个人 iCloud 私有同步，无开发者账号、无开发者服务器、无广告追踪；底图矢量瓦片按需向公共服务 OpenFreeMap（tiles.openfreemap.org）加载，绝不上传个人 GPS 历史轨迹。",
        },
        "cabinreel": {
            "en": "CabinReel operates strictly as a Bring Your Own Content (BYOC) media player: it plays local MP4/MOV videos you import from iPhone Files or Photos and connects directly from your iPhone to your own private LAN/NAS servers (WebDAV, SMB, Emby) or personal M3U URLs. Zero built-in third-party movies or broadcast feeds, zero user accounts, zero ads, zero developer servers, and zero uploads of your videos, playlists, or NAS credentials. All NAS credentials are stored exclusively inside encrypted iOS Keychain on your device.",
            "zh": "驻车影院（CabinReel）严格坚持纯自有片源（BYOC）架构：仅播放你从 iPhone「文件」或相册导入的本地视频，或由你的 iPhone 直连你自有的局域网/私有 NAS（WebDAV / SMB / Emby）及你自行填入的个人 M3U 地址。应用绝不内置任何第三方影视或直播源，零账号、零广告、零第三方追踪、零开发者服务器，绝不上传你的视频文件、播放列表或 NAS 凭据；全部 NAS 登录凭据仅加密保存在 iOS 本机安全存储 / 钥匙串中。",
        },
        "pacepip": {
            "en": "Only after you explicitly grant permission, PacePip requests strictly read-only Apple Health (HealthKit) access on your iPhone for Step Count (stepCount), running Workouts, and optional Walking + Running Distance (distanceWalkingRunning), plus optional on-device Motion & Fitness (CoreMotion coprocessor) access for a live foreground step counter. Real-time motion readings stay strictly in on-device memory for live display only, are never uploaded to any server, and are never written to or synced to iCloud / CloudKit. Optional local reminder notifications request system notification permission only if you manually enable reminders. All data stays 100% on-device inside your iPhone's local App Group container (shared solely between PacePip and its own Home Screen widgets) — zero accounts, zero cloud servers, never written to iCloud or CloudKit, zero third-party SDKs or ad trackers, never sold or shared (App Store Privacy Label: Data Not Collected), and uninstalling PacePip permanently erases all local app data.",
            "zh": "仅在你主动明确授权后，步豆（PacePip）会在你的 iPhone 本机申请严格只读的 Apple 健康（HealthKit）权限：步数（stepCount）、跑步体能训练（running Workouts）及可选只读步行/跑步距离（distanceWalkingRunning），以及可选仅本机读取「运动与健身」（Motion & Fitness / CoreMotion 协处理器）用于前台实时计步（live foreground step counter）。前台实时计步数据仅在设备内存中即时展示，绝不上传任何服务器，也绝不写入 iCloud / CloudKit 或向 iCloud 同步。可选的本地提醒通知仅在你手动开启提醒时才向系统申请通知权限。全部数据 100% 纯本机处理并留存在 iPhone 本地 App Group 容器（仅在步豆主 App 与步豆自有桌面小组件间本机共享），零账号、零云端服务器、绝不写入 iCloud / CloudKit、零第三方统计或广告追踪 SDK、不出售或共享数据（App Store 隐私标签：Data Not Collected），卸载 App 即彻底清空本机全部应用数据。",
        },
        "clackpaw": {
            "en": "ClackPaw operates 100% Offline with No Network Requests (App Store Privacy Label: Data Not Collected). All 4 60fps pixel companions (Orange Tabby, Shiba Inu, Capybara, Tuxedo Cat), 4 dual-mode sculpted keycap themes, native English autocorrect, custom phrases, language-pure kaomoji, and standard iOS key clicks work without enabling Allow Full Access. Enabling optional Allow Full Access is required solely by iOS so the keyboard extension can play its 10 locally bundled WAV sound packs — even with Allow Full Access enabled, ClackPaw makes zero network connections, logs zero keystrokes, and stores preferences strictly inside local on-device UserDefaults / App Group.",
            "zh": "咔哒爪（ClackPaw）严格坚持「纯离线 · 无网络请求」（App Store 隐私标签：Data Not Collected）。4 只 60fps 像素桌宠（橘猫、柴犬、卡皮巴拉、奶牛猫）、4 套明暗双模立体键帽主题、原生英文纠错、自定义短语、语言纯净颜文字与系统键音无需开启「允许完全访问」即可完整使用；可选开启完全访问仅用于让 iOS 允许键盘扩展播放本机内置的 10 套 WAV 音效包，开启后依然零联网、零击键记录、零上传、零追踪，全部偏好仅保存于本机 UserDefaults / App Group 容器中。",
        },
    }

    support_faqs = {
        "dueswap": {
            "en": [
                {"q": "How do I restore my one-time Pro purchase on a new iPhone?", "a": "Open DueSwap → Settings → tap 'Restore Purchases' while signed into the same Apple Account used for the original one-time purchase. No subscription or re-payment is required."},
                {"q": "How do I back up and transfer my DueSwap data (including part photos) or use iCloud private sync?", "a": "Go to Settings → Local Backup to export a .dueswap ZIP archive (with items, history, and part photos; 100% compatible with legacy plain JSON backups) via iOS Files or AirDrop. Pro users can also manually enable optional Apple iCloud private sync (off by default, powered by Apple CloudKit Private Database) and can disable sync or delete the cloud copy anytime while keeping local data."},
                {"q": "My Home Screen or Lock Screen widget did not update right away — what should I do?", "a": "Tap the widget once to open DueSwap and trigger an immediate WidgetKit timeline refresh. Also make sure Low Power Mode is not pausing background refreshes."},
                {"q": "Why am I not receiving evening swap reminders or long-press actions?", "a": "Check iPhone Settings → Notifications → DueSwap and enable Allow Notifications, Time-Sensitive / Alerts, and Sounds. Inside DueSwap, verify your preferred reminder hour, same-day bundling, and optional weekend follow-ups are enabled."},
            ],
            "zh": [
                {"q": "换新 iPhone 后如何恢复已买断的 Pro 权限？", "a": "使用原先购买过换新记 Pro 的同一个 Apple Account 登录 App Store，打开换新记 → 设置 → 点击「恢复购买」即可免费恢复，无需重复付费或订阅。"},
                {"q": "如何连同实物照片一起备份迁移数据，或开启可选 iCloud 私有同步？", "a": "在换新记「设置」中选择本地打包备份，即可导出含实物照片的 .dueswap ZIP 归档文件（同时 100% 兼容历史纯 JSON 备份），存入系统「文件」App 或隔空投送至新手机即可无损恢复；Pro 用户也可在设置中手动开启可选 Apple 原生 iCloud 私有同步（默认关闭，随时可关闭或清除云端副本同时保留本地数据）。"},
                {"q": "桌面小组件或锁屏小组件偶尔没有立刻刷新怎么办？", "a": "轻点小组件进入一次 App 即可触发 iOS WidgetKit 即时刷新；若开启了低电量模式，系统可能会延迟小组件后台更新，关闭低电量模式或重新添加组件即可恢复。"},
                {"q": "收不到晚间换新提醒或长按通知操作怎么排查？", "a": "请前往 iPhone「设置 → 通知 → 换新记」，确认已开启「允许通知」、横幅与声音，并在 App 内确认提醒时段、同日合并与周末复提醒开关已开启，同时检查专注模式是否屏蔽了通知。"},
            ],
        },
        "datemap": {
            "en": [
                {"q": "How do I restore DateMap Pro on a new iPhone?", "a": "Sign into the App Store with the same Apple Account you originally used, then open DateMap → Settings → tap 'Restore Purchases'."},
                {"q": "How are my calendar events and reminders backed up?", "a": "DateMap reads and writes directly to Apple Calendar and Apple Reminders on-device via EventKit, so your standard iCloud sync and iPhone backups protect your entire schedule automatically."},
                {"q": "What if my Home Screen monthly widget appears blank or stale?", "a": "Open iPhone Settings → Privacy & Security → Calendars (and Reminders) and confirm Full Access is granted to DateMap, then open DateMap once to refresh WidgetKit."},
                {"q": "Strong alarm or event notifications did not alert me — how do I check?", "a": "Open iPhone Settings → Notifications → DateMap and verify Allow Notifications, Sounds, and Banners are enabled, and check that Focus / Do Not Disturb is not silencing DateMap."},
            ],
            "zh": [
                {"q": "换新手机后如何恢复已买断的月览日历 Pro？", "a": "使用原购买时的同一个 Apple Account 登录 App Store，打开月览日历 → 设置 → 点击「恢复购买」即可无损恢复。"},
                {"q": "月览日历的数据需要手动导出备份吗？", "a": "不需要。月览日历通过系统原生 EventKit 本机直连 Apple 日历与 Apple 提醒事项，开启 iCloud 日历与提醒事项同步后即可自动跨设备备份迁移。"},
                {"q": "主屏整月小组件显示空白或未及时更新怎么解决？", "a": "前往 iPhone「设置 → 隐私与安全性 → 日历 / 提醒事项」，确认已给月览日历开启「完全访问」权限，再打开一次 App 即可触发桌面组件立即刷新。"},
                {"q": "重要日程强闹钟或提醒未响铃如何排查？", "a": "请检查 iPhone「设置 → 通知 → 月览日历」确保允许通知与声音已打开，并在「专注模式 / 勿扰模式」中允许月览日历通知穿透。"},
            ],
        },
        "oncehad": {
            "en": [
                {"q": "How do I restore OnceHad Pro after reinstalling or upgrading my iPhone?", "a": "Sign into the App Store with the same Apple Account, open OnceHad → Settings → tap 'Restore Purchases' to unlock Pro immediately."},
                {"q": "How do I back up and migrate my phone, earbuds, and watch archive?", "a": "Open OnceHad → Settings → Local Backup & Export to save your offline backup file to iOS Files or iCloud Drive, then import that file on your new iPhone."},
                {"q": "My Home Screen widget is not refreshing days in service — what should I do?", "a": "Open OnceHad once to trigger a WidgetKit refresh, or remove and re-add the widget after an iOS update."},
                {"q": "A rare vintage phone, earbud, or watch model is missing from the 3,400+ catalog — what can I do?", "a": "Use Custom Entry to log any classic or region-specific model with your own specs, purchase date, and notes — or email phkakaka7@gmail.com to suggest adding it to the offline catalog."},
            ],
            "zh": [
                {"q": "重装或换新 iPhone 后如何恢复数码收藏盒 Pro？", "a": "登录原先买断时使用的 Apple Account，进入数码收藏盒 → 设置 → 点击「恢复购买」即可立刻恢复全部 Pro 功能。"},
                {"q": "如何备份和迁移我的手机、耳机与手表档案？", "a": "在数码收藏盒「设置」中使用本地备份导出功能，将备份文件存至系统「文件」App 或隔空投送至新手机，再一键导入恢复即可。"},
                {"q": "桌面小组件里的现役设备服役天数没及时刷新怎么办？", "a": "轻点小组件打开一次 App 即可刷新时间线；若刚升级完 iOS 大版本，移除并重新添加小组件即可恢复正常。"},
                {"q": "3,400+ 离线库里找不到某款冷门老手机/耳机/手表怎么办？", "a": "可使用自定义录入功能自由填写型号、参数与入手信息，也欢迎发邮件至 phkakaka7@gmail.com 提交机型建议。"},
            ],
        },
        "mistatlas": {
            "en": [
                {"q": "Which iOS Location permissions does MistAtlas v1.1 support?", "a": "MistAtlas v1.1 supports standard foreground 'While Using the App' tracking by default, plus optional background fog clearing ('Always') with Live Activities / Dynamic Island progress and auto-sleep battery protection when stationary."},
                {"q": "How do I backfill past trips from Apple Fitness, GPX/KML, or Photos?", "a": "Open the Import hub in MistAtlas v1.1 to read past Apple Fitness workouts, GPX/KML tracks, or local photo GPS metadata completely on-device with zero uploads, and use Fog Eraser or dirty-track deletion anytime to clean up flight lines or GPS jumps."},
                {"q": "Where are my exploration footprints stored in MistAtlas v1.1?", "a": "All personal footprints, cleared fog areas (km²), distance (km), 16 pixel badges, and memory pins stay on your iPhone with optional private iCloud sync under your own Apple Account — zero developer servers. Base vector map tiles load on demand from OpenFreeMap (tiles.openfreemap.org) without transmitting your GPS history, and offline map packs support zero-signal trails."},
                {"q": "Which skins are free and how do I restore MistAtlas Pro?", "a": "Pixel Realm is free by default; MistAtlas Pro unlocks Parchment Atlas, Cyber Neon, and Ink Scroll via Monthly ($1.99/mo), Annual ($12.99/yr with 7-day free trial), or Lifetime ($24.99 one-time) purchase. To restore Pro, sign into the same Apple Account and tap 'Restore Purchases' in Settings."},
            ],
            "zh": [
                {"q": "迷雾图志 v1.1 支持哪些 iOS 定位权限？", "a": "迷雾图志 v1.1 默认支持前台「使用 App 期间」定位除雾，同时新增可选「始终」后台持续除雾与灵动岛 / Live Activities 实时进度，静止时自动进入省电休眠。"},
                {"q": "如何从 Apple 健身、GPX/KML 或照片补录历史足迹？", "a": "在迷雾图志 v1.1 导入入口即可纯本机零上传导入 Apple 健身历史体能训练、GPX/KML 轨迹或本地相册 GPS 坐标；遇到飞机直线或漂移噪点，可随时使用脏轨迹删除与迷雾橡皮擦手动清理。"},
                {"q": "迷雾图志 v1.1 的足迹与探索记录保存在哪里？", "a": "个人足迹、点亮面积（km²）、里程（km）、16 枚像素徽章与回忆图钉保存在 iPhone 本地，并支持可选个人 iCloud 私有同步，零开发者服务器；底图矢量瓦片按需向公共服务 OpenFreeMap（tiles.openfreemap.org）加载，绝不上传个人轨迹，徒步无网环境也可提前下载离线地图包。"},
                {"q": "4 套皮肤如何分层？如何恢复 MistAtlas Pro 权限？", "a": "免费版默认开放像素大陆（Pixel Realm）；MistAtlas Pro 解锁羊皮纸图志、赛博霓虹、水墨长卷三套典藏皮肤（月付 $1.99、年付 $12.99 含 7 天免费试用或一次性终身买断 $24.99，以 App Store 当地实际显示为准）。使用原 Apple Account 在设置中点击「恢复购买」即可恢复。"},
            ],
        },
        "cabinreel": {
            "en": [
                {"q": "What iOS version and car firmware are required for CarPlay parked video?", "a": "Official CarPlay parked video requires BOTH iOS 26.4+ on your iPhone AND a factory head unit or compatible CarPlay adapter whose firmware implements Apple's MFi video protocol. Older or audio-only head units automatically fall back smoothly to CarPlay Now Playing audio."},
                {"q": "What happens when I shift out of Park (P) while watching a video?", "a": "CabinReel enforces Apple's Park-only safety gate: dashboard video stops automatically the moment you leave Park (P) and playback transitions smoothly to CarPlay audio-only Now Playing."},
                {"q": "How do I connect my Synology, ZSpace, or home NAS via WebDAV, SMB, or Emby?", "a": "Enable WebDAV (HTTPS recommended for 5G), SMBv2/v3 (local LAN or private VPN), or Emby on your NAS with a dedicated read-only user account, then enter your server URL and credentials in CabinReel Pro. Credentials stay encrypted solely inside iOS Keychain on your iPhone."},
                {"q": "What M3U format is supported and how do I restore Pro purchases?", "a": "Use standard UTF-8 #EXTM3U playlists pointing strictly to your own personal media URLs (CabinReel includes zero built-in media). To restore Pro on another iPhone, sign into the same Apple Account and tap 'Restore Purchases' in Settings."},
            ],
            "zh": [
                {"q": "使用 CarPlay 驻车视频需要满足哪些系统与车机固件条件？", "a": "官方 CarPlay 驻车视频必须同时满足两项条件：① iPhone 运行 iOS 26.4 及以上；② 车机原厂固件或兼容 CarPlay 互联盒支持 Apple MFi 视频协议。暂不支持视频协议的老车机将自动平滑降级为 CarPlay 纯音频 Now Playing 播放。"},
                {"q": "正在看片时切出 P 档行驶会怎样？", "a": "驻车影院严格遵守苹果官方 P 档驻车安全规范：车辆切出 P 档瞬间自动关闭车机视频画面，平滑降级为 CarPlay 纯音频 Now Playing，方向盘按键即可控播。"},
                {"q": "如何接入极空间、群晖等家庭私有 NAS（WebDAV / SMB / Emby）？", "a": "在极空间、群晖或自建 NAS 开启 WebDAV（外网 5G 建议配 HTTPS）、SMBv2/v3（局域网/私有组网）或 Emby，并建立只读观看子账号后填入驻车影院 Pro 即可直连。全部 NAS 凭据仅加密存于 iOS 本机钥匙串。"},
                {"q": "个人 M3U 播放列表有什么格式要求？换机如何恢复 Pro？", "a": "请使用标准 UTF-8 编码的 #EXTM3U 列表且仅填入个人合法自有媒体链接（应用零内置第三方片源）。换新手机登录同一 Apple Account，在设置中点击「恢复购买」即可恢复 Pro 权限。"},
            ],
        },
        "pacepip": {
            "en": [
                {"q": "How do I connect Apple Health and optional Motion & Fitness for live foreground steps?", "a": "Tap the sync status pill next to the PacePip title at the top-left of the home screen, tap Connect Apple Health, and allow read-only access to Steps (stepCount), Workouts, and Walking + Running Distance (distanceWalkingRunning). You can also grant optional on-device Motion & Fitness (CoreMotion coprocessor) access for a live foreground step counter — real-time readings stay strictly in device memory and are never uploaded or written to iCloud."},
                {"q": "How do I add the interactive Home Screen widget and customize stages in the Style Tab?", "a": "Long-press an empty area on your iPhone Home Screen, tap '+', search for PacePip, and add the Small or Medium widget (iOS 17+). Tap Feed or Pet directly on the widget without opening the app; switching among 10 day/night pixel stages and 4 retro handheld shells in the Style Tab automatically syncs your widget appearance."},
                {"q": "How do I customize my daily step goal, 8-bit audio, and optional local reminders?", "a": "Open Settings to adjust your daily step goal (3,000–20,000 steps) driving your 7-day pixel streak bar and transparent Pip Bean earning guide, toggle 8-bit haptics and sound effects (which automatically respect your iPhone mute state), or enable optional on-device evening check-in and shoe durability reminders (off by default)."},
                {"q": "How do I set starting mileage, include walking distance, or log a manual run for my 600 km shoes?", "a": "Open the Shoes tab and tap Edit on any pair (such as Daily Trainer, Carbon Racer, or Trail Pair) to enter initial mileage already on the shoe, adjust the 600 km mileage limit, or toggle daily walking distance inclusion. You can also log a manual distance entry anytime alongside automatic Apple Health workout capture."},
                {"q": "How do I restore PacePip Lifetime Pro on a new iPhone?", "a": "Sign into the App Store with the same Apple Account used for the original one-time purchase, then open PacePip → Settings (or the Pro upgrade sheet) and tap Restore Purchases. No subscription or second payment is required."},
            ],
            "zh": [
                {"q": "如何连接 Apple 健康与可选「运动与健身」实现前台实时计步？", "a": "点击主屏左上角「步豆」标题旁的同步状态胶囊，点击「连接 Apple 健康」并允许只读「步数（stepCount）」「体能训练」与「步行+跑步距离（distanceWalkingRunning）」即可。也可按需授权本机「运动与健身」（Motion & Fitness / CoreMotion 协处理器）用于前台实时计步，实时数据仅在设备内存展示，绝不上传云端、绝不写入 iCloud。"},
                {"q": "如何把 48×48 像素小宠「豆豆」放到主屏幕直接喂豆摸头，并在「装扮」Tab 换装？", "a": "长按 iPhone 主屏幕空白处，轻点左上角「+」，搜索「步豆」或「PacePip」，添加小号或中号桌面小组件（iOS 17+）即可。无需打开 App，在桌面轻点「喂豆」或「摸头」即可即时互动；在「装扮」（Style）Tab 切换 10 套日夜像素场景舞台与复古掌机外壳后，桌面小组件也会同步换装。"},
                {"q": "如何自定义每日步数目标、8-bit 音效与本地提醒？", "a": "进入「设置」即可自由调整每日步数目标（3,000–20,000 步）以驱动 7 天像素连击灯带与透明步豆获取引导，随时开关 8-bit 复古触感与音效（遵循系统静音键），或按需开启纯本机调度的晚间打卡提醒与跑鞋耐久提醒（默认关闭）。"},
                {"q": "已有旧跑鞋如何填写初始里程、计入日常步行或手动补录（600 km）？", "a": "在「跑鞋」页点击对应跑鞋（如日常慢跑鞋、竞速训练鞋、越野鞋）的「编辑」，即可录入初始已跑里程、调整 600 km 寿命上限，或开启「计入日常步行里程」；同时支持在页面内随时手动补录距离，与 Apple 健康自动捕获无缝衔接。"},
                {"q": "换新 iPhone 后如何恢复已买断的终身 Pro？", "a": "使用原先购买时所用的同一个 Apple 账户登录 App Store，打开步豆 → 设置（或 Pro 升级弹窗）点击「恢复购买」即可免费恢复，无需再次付费，也绝无自动续订。"},
            ],
        },
        "clackpaw": {
            "en": [
                {"q": "How do I enable ClackPaw on my iPhone?", "a": "Open iPhone Settings → General → Keyboard → Keyboards → Add New Keyboard → select ClackPaw. Then tap the globe icon in any app to switch to ClackPaw."},
                {"q": "Why does iOS ask about Allow Full Access for custom WAV sounds?", "a": "Pixel cat animations, Cream Desk themes, local dictionary suggestions, and standard iOS key clicks work without Allow Full Access. iOS requires optional Allow Full Access solely to let a third-party keyboard play its locally bundled WAV sound files (Mahjong Thock, Blue Clicky, Soft Purr). ClackPaw remains 100% Offline · No Network Requests either way."},
                {"q": "How do I switch between the 3 sound profiles while typing?", "a": "Tap the top-left capsule button directly on the ClackPaw keyboard to cycle cleanly through Mahjong Thock, Blue Clicky, and Soft Purr without leaving your current app."},
                {"q": "How do I keep the keyboard fast and responsive without iOS switching back?", "a": "ClackPaw is engineered around a lean ~32 MB memory footprint to resist iOS keyboard jetsam limits. If a system update ever resets third-party keyboards, simply tap the globe icon once to switch back."},
                {"q": "How do I restore my one-time purchase on a new iPhone?", "a": "Sign into the App Store with the same Apple Account used for your original purchase and re-download ClackPaw (or tap Restore Purchases in the companion app). No subscription or repeat charge."},
            ],
            "zh": [
                {"q": "如何在 iPhone 上启用咔哒爪键盘？", "a": "前往 iPhone「设置 → 通用 → 键盘 → 键盘 → 添加新键盘」，选择「咔哒爪 / ClackPaw」；之后在任意输入框轻点左下角地球键即可切换使用。"},
                {"q": "为什么播放 3 档本地 WAV 音效需要可选开启「允许完全访问」？", "a": "像素橘猫动画、Cream Desk 双主题、本地词典联想与系统键音无需开启完全访问即可完整使用；可选开启完全访问仅因 iOS 系统限制，用于允许键盘扩展播放本机内置的 3 档 WAV 音效（麻将红轴 / 机械青轴 / 猫呼噜）。开启后依然坚持纯离线 · 无网络请求，零上传、零追踪。"},
                {"q": "打字时怎么快速切换 3 档音效？", "a": "直接轻点键盘左上角的音效胶囊即可在麻将红轴（Mahjong Thock）、机械青轴（Blue Clicky）与猫呼噜（Soft Purr）之间一键切换，无需离开当前聊天或笔记应用。"},
                {"q": "如何避免第三方键盘在 iOS 上闪退回系统键盘？", "a": "咔哒爪专门将键盘扩展内存控制在约 32 MB 轻快水位以防止被系统强杀；若系统升级后偶发切回默认键盘，轻点地球键切回即可。"},
                {"q": "换新 iPhone 后如何恢复已购买的咔哒爪？", "a": "使用原购买时的同一个 Apple 账户登录 App Store 重新下载即可免费恢复，一次性买断、无订阅无二次收费。"},
            ],
        },
    }

    for app_key in ("dueswap", "datemap", "oncehad", "mistatlas", "cabinreel", "pacepip", "clackpaw"):
        app = site["apps"][app_key]
        app_effective_date = "2027-01-01" if app_key in ("pacepip", "clackpaw") else effective_date
        tool_entry = tool_links.get(app_key)
        zh_t, en_t, t_path = tool_entry if tool_entry else ("浏览免费工具", "Free Web Tools", "/tools/")

        for lang in ("en", "zh"):
            is_zh = lang == "zh"
            prefix = "/zh" if is_zh else ""
            loc = app[lang]

            # --- 1. Support Page ---
            sup_en_path = f"/{app_key}/support/"
            bc_s_html, bc_s_ld = breadcrumb_html_and_ld(
                domain,
                [
                    ("首页" if is_zh else "Home", f"{prefix}/"),
                    (loc["name"], f"{prefix}/{app_key}/"),
                    ("技术支持" if is_zh else "Support", f"{prefix}{sup_en_path}"),
                ],
            )
            faq_block, faq_ld = faq_html_and_ld(
                support_faqs[app_key][lang],
                "常见支持与排查问题" if is_zh else "Troubleshooting & Support FAQ",
            )
            sup_title = f"{loc['name']} 官方支持与常见问题 | PHKA Lab" if is_zh else f"{loc['name']} Official Support & FAQ | PHKA Lab"
            sup_desc = (
                f"{loc['full_name']} 官方技术支持页面：恢复购买、本地数据备份迁移、小组件刷新、通知排查与开发者联系邮箱 {support_email}。"
                if is_zh
                else f"Official support for {loc['full_name']}: restore purchases, local backup & migration, widget refresh, notification troubleshooting, and direct email {support_email}."
            )
            sup_body = f"""
            <div class="container-narrow">
              {bc_s_html}
              <article>
                <header class="article-header">
                  <div class="app-card-head" style="margin-bottom:14px;">
                    <img class="app-icon" src="{app['icon']}" alt="{esc(loc['name'])} icon" width="58" height="58">
                    <div>
                      <span class="pill pill-accent">{'官方技术支持 · SUPPORT' if is_zh else 'OFFICIAL SUPPORT'}</span>
                      <h1 style="margin:6px 0 0;font-size:clamp(24px,3.6vw,34px);">{esc(loc['name'])} {'官方支持中心' if is_zh else 'Support Center'}</h1>
                    </div>
                  </div>
                  <p class="hero-lead" style="margin:0;">{'遇到使用疑问、恢复购买或数据迁移问题？先查看下方高频解答，或直接邮件联系独立开发者。' if is_zh else 'Need help with restoring purchases, local backups, widgets, or notifications? Browse the troubleshooting answers below or email the developer directly.'}</p>
                </header>

                <section class="summary-box">
                  <div class="summary-box-title">{'快速支持入口 · QUICK CONTACT' if is_zh else 'DIRECT DEVELOPER CONTACT'}</div>
                  <p class="summary-tldr">{'官方支持邮箱：' if is_zh else 'Official Support Email: '}<a href="mailto:{esc(support_email)}"><strong>{esc(support_email)}</strong></a></p>
                  <div class="kpi-grid">
                    <div class="kpi-cell">
                      <div class="kpi-label">{'当前版本' if is_zh else 'Current Version'}</div>
                      <div class="kpi-value">v{esc(app.get('software_version', '1.0'))}</div>
                    </div>
                    <div class="kpi-cell">
                      <div class="kpi-label">{'App Store 状态' if is_zh else 'App Store'}</div>
                      <div class="kpi-value">{(f'<a href="{app["app_store_url"]}" target="_blank" rel="noopener">ID {esc(app["app_store_id"])}</a>' + (' · 即将上线' if (app.get('coming_soon') and is_zh) else (' · Coming Soon' if app.get('coming_soon') else ''))) if app.get('app_store_url') else ('即将上线' if is_zh else 'Coming Soon')}</div>
                    </div>
                    <div class="kpi-cell">
                      <div class="kpi-label">{'隐私政策' if is_zh else 'Privacy Policy'}</div>
                      <div class="kpi-value"><a href="{prefix}/{app_key}/privacy/">{'查看隐私政策 →' if is_zh else 'Read Privacy →'}</a></div>
                    </div>
                  </div>
                </section>

                {faq_block}

                <section class="card" style="margin:24px 0;">
                  <h2 style="margin:0;font-size:20px;">{'联系我们与相关入口' if is_zh else 'Contact & Useful Links'}</h2>
                  <p style="margin:0;color:var(--text-muted);">{'发邮件时如能附上你的 iOS 版本、App 版本号以及简要复现步骤，将能帮助我们更快为你排查解决。' if is_zh else 'When emailing support, including your iOS version, app version, and a short description helps us resolve your issue faster.'}</p>
                  <div class="hero-actions">
                    <a class="btn btn-primary btn-sm" href="mailto:{esc(support_email)}?subject={esc(loc['name'])}%20Support">{'发送支持邮件' if is_zh else 'Email Support'}</a>
                    {app_store_action_btn(app, lang, prefix, small=True)}
                    <a class="btn btn-secondary btn-sm" href="{prefix}{t_path}">{esc(zh_t if is_zh else en_t)}</a>
                    <a class="btn btn-secondary btn-sm" href="{prefix}/{app_key}/">{'返回产品页' if is_zh else 'Product Page'}</a>
                  </div>
                </section>
              </article>
            </div>
            """
            sup_ld = {
                "@context": "https://schema.org",
                "@type": "WebPage",
                "name": sup_title,
                "url": domain + f"{prefix}{sup_en_path}",
                "description": sup_desc,
                "inLanguage": "zh-Hans" if is_zh else "en",
            }
            write_text(
                f"zh/{app_key}/support/index.html" if is_zh else f"{app_key}/support/index.html",
                render_page(
                    site=site, lang=lang, en_path=sup_en_path, title=sup_title, description=sup_desc,
                    body_html=sup_body, active_nav=app_key, json_ld=[sup_ld, faq_ld, bc_s_ld],
                    og_image=app["header_image"],
                ),
            )
            sitemap_urls.append(domain + f"{prefix}{sup_en_path}")

            # --- 2. Privacy Policy Page ---
            priv_en_path = f"/{app_key}/privacy/"
            bc_p_html, bc_p_ld = breadcrumb_html_and_ld(
                domain,
                [
                    ("首页" if is_zh else "Home", f"{prefix}/"),
                    (loc["name"], f"{prefix}/{app_key}/"),
                    ("隐私政策" if is_zh else "Privacy Policy", f"{prefix}{priv_en_path}"),
                ],
            )
            priv_title = f"{loc['name']} 隐私政策 | PHKA Lab" if is_zh else f"{loc['name']} Privacy Policy | PHKA Lab"
            if app_key == "mistatlas":
                priv_desc = (
                    f"{loc['full_name']} 官方隐私政策：个人足迹严格存于本机设备本地，零账号、零开发者服务器、零广告追踪；地图底图按需向 OpenFreeMap（tiles.openfreemap.org）加载公共矢量瓦片与字形。生效日期 {effective_date}。"
                    if is_zh
                    else f"Official Privacy Policy for {loc['full_name']}: personal footprints stay strictly in on-device local storage with zero accounts, zero developer servers, and zero ad trackers; public vector map tiles load on demand from OpenFreeMap (tiles.openfreemap.org). Effective {effective_date}."
                )
            elif app_key == "cabinreel":
                priv_desc = (
                    f"{loc['full_name']} 官方隐私政策：纯自有片源（BYOC）播放器，零内置第三方影视/直播源、零账号、零广告、零开发者服务器，NAS 凭据仅存于 iOS 本机钥匙串。生效日期 {effective_date}。"
                    if is_zh
                    else f"Official Privacy Policy for {loc['full_name']}: Bring Your Own Content (BYOC) player with zero built-in feeds, zero accounts, zero ads, zero developer servers, and iOS Keychain-only NAS credential storage. Effective {effective_date}."
                )
            elif app_key == "dueswap":
                priv_desc = (
                    f"{loc['full_name']} 官方隐私政策：默认纯本机、零账号、关闭态零网络访问；可选 Apple 原生 iCloud 私有同步（CloudKit Private Database，默认关闭，开发者无法读取，符合 Data Not Collected）与 .dueswap 含照片本地打包备份。生效日期 {effective_date}。"
                    if is_zh
                    else f"Official Privacy Policy for {loc['full_name']}: local-first by default with zero accounts and zero network access when sync is off; optional Apple CloudKit Private Database sync (off by default, Data Not Collected) and .dueswap photo-included local backups. Effective {effective_date}."
                )
            else:
                priv_desc = (
                    f"{loc['full_name']} 官方隐私政策：纯本机离线运行、零账号注册、零广告、零第三方追踪 SDK，数据 100% 留存用户设备本地。生效日期 {app_effective_date}。"
                    if is_zh
                    else f"Official Privacy Policy for {loc['full_name']}: 100% offline on-device architecture, zero account, zero ads, zero third-party tracking SDKs. Effective {app_effective_date}."
                )
            spec_p = privacy_specific[app_key][lang]
            if is_zh:
                if app_key == "mistatlas":
                    summary_tldr_zh = f"{esc(loc['name'])} 将全部个人足迹与探索记录严格保存在你的本机设备本地（on-device local storage）：<strong>不收集、不上传、不出售</strong>任何个人轨迹或身份信息，零账号、零开发者服务器、零广告追踪；地图底图渲染按需向公共矢量瓦片服务 OpenFreeMap（tiles.openfreemap.org）请求瓦片与字形。"
                elif app_key == "cabinreel":
                    summary_tldr_zh = f"{esc(loc['name'])} 是纯自有片源（BYOC）本地及私有 NAS 播放器：<strong>绝不内置任何第三方影视或直播源，不上传你的视频文件、播放列表或 NAS 凭据</strong>，零账号、零广告、零开发者服务器；全部 NAS 登录凭据仅加密保存在 iOS 本机钥匙串中。"
                elif app_key == "dueswap":
                    summary_tldr_zh = f"{esc(loc['name'])} 默认纯本机存储、零账号注册、零广告、零第三方追踪 SDK（符合 App Store <strong>Data Not Collected</strong> 口径）：Apple 原生 iCloud 私有同步<strong>默认关闭</strong>且关闭状态下零任何网络访问；仅在你手动开启后经 <strong>Apple CloudKit Private Database</strong> 加密存于个人 iCloud 私有空间，<strong>开发者无法读取、收集、访问、分析或共享任何用户数据</strong>。"
                elif app_key == "pacepip":
                    summary_tldr_zh = f"{esc(loc['name'])} 采用 100% 纯本机离线架构（App Store 隐私标签：<strong>Data Not Collected</strong>）：仅在授权后本机只读 Apple 健康步数（<code>stepCount</code>）、跑步训练与可选步行/跑步距离（<code>distanceWalkingRunning</code>），以及可选仅本机读取「运动与健身」（Motion &amp; Fitness / CoreMotion 协处理器）用于前台实时计步（仅本机内存实时展示）。我们<strong>绝不收集、不上传、不写入 iCloud / CloudKit、不向 iCloud 同步、不出售或共享</strong>任何个人与健康数据，零账号、零广告、零第三方 SDK。"
                elif app_key == "clackpaw":
                    summary_tldr_zh = f"{esc(loc['name'])} 严格坚持 <strong>纯离线 · 无网络请求</strong>（App Store 隐私标签：<strong>Data Not Collected</strong>）：像素猫动画、本地词典联想与系统键音无需开启完全访问即可完整使用；可选开启完全访问仅用于让 iOS 播放本地内置 WAV 音效，依然<strong>零联网、零击键记录、零上传、零追踪</strong>。"
                else:
                    summary_tldr_zh = f"{esc(loc['name'])} 采用纯本机离线架构：<strong>不收集、不上传、不出售</strong>你的任何个人数据，零账号注册、零广告、零第三方统计或广告追踪 SDK。"
                if app_key == "mistatlas":
                    extra_tile_sec_zh = """
                      <h2>3. 第三方公共地图瓦片服务说明（OpenFreeMap）</h2>
                      <p>为渲染清晰的矢量地图底图，迷雾图志会按需向第三方公共矢量瓦片服务 <strong>OpenFreeMap（<code>tiles.openfreemap.org</code>）</strong> 发起标准网络请求以加载矢量瓦片与字形文件。</p>
                      <ul>
                        <li>OpenFreeMap 服务器仅接收完成网络传输所必需的标准请求 IP 地址及当前屏幕浏览区域的地图瓦片坐标。</li>
                        <li>迷雾图志<strong>绝不会</strong>向 OpenFreeMap 或任何其他第三方发送你的用户账号、设备身份标识或个人 GPS 历史轨迹。</li>
                      </ul>
                    """
                elif app_key == "cabinreel":
                    extra_tile_sec_zh = """
                      <h2>3. 纯自有片源（BYOC）与私有 NAS 凭据安全</h2>
                      <p>驻车影院仅播放你主动导入的本机视频，或直接连接你自行填写的私有局域网 / NAS（WebDAV / SMB / Emby）及个人 M3U 地址：</p>
                      <ul>
                        <li>应用不内置、不托管、不推荐任何第三方影视或直播频道。</li>
                        <li>所有网络请求均由你的 iPhone 直接发往你自有的服务器地址，不经过任何开发者中转服务器。</li>
                        <li>你的 NAS 服务器地址、账号与密码仅保存在 iOS 本机安全存储 / 钥匙串（Keychain）中，绝不上传至任何外部服务器。</li>
                      </ul>
                    """
                elif app_key == "dueswap":
                    extra_tile_sec_zh = """
                      <h2>3. 可选 Apple 原生 iCloud 私有同步（默认关闭）与 .dueswap 本地打包备份</h2>
                      <ul>
                        <li><strong>默认纯本机、关闭态零网络访问</strong>：换新记默认纯本机存储且无需注册任何账号；Apple iCloud 私有同步<strong>默认关闭</strong>，在关闭状态下应用不发起任何网络访问。</li>
                        <li><strong>可选 Apple CloudKit Private Database 私有同步（Pro 权益）</strong>：仅当你手动开启开关后，你的耗材清单、换新历史、设置与实物照片才会通过 <strong>Apple CloudKit Private Database</strong> 加密存储于你自己的个人 Apple iCloud 私有空间中。<strong>开发者无法读取、收集、访问、分析或共享你的任何数据</strong>（符合 App Store <code>Data Not Collected</code> 口径）。</li>
                        <li><strong>随时可控与清除云端副本</strong>：你可以随时在设置中关闭 iCloud 私有同步，也可以一键清除云端副本并完整保留本地设备上的全部数据。</li>
                        <li><strong>本地打包备份（<code>.dueswap</code>）</strong>：本地备份升级为含实物照片的 <code>.dueswap</code> ZIP 归档文件，同时 100% 兼容历史纯 JSON 备份，完全由你自行通过系统「文件」或隔空投送保管与迁移。</li>
                      </ul>
                    """
                elif app_key == "pacepip":
                    extra_tile_sec_zh = """
                      <h2>3. Apple 健康（HealthKit）只读、可选运动与健身（Motion &amp; Fitness）实时计步与本地提醒</h2>
                      <p>步豆严格遵守 Apple 健康隐私规范（Guideline 5.1.3），仅在你的明确授权下于本机只读以下健康与运动数据：</p>
                      <ul>
                        <li><strong>步数（<code>HKQuantityTypeIdentifierStepCount</code> / <code>stepCount</code>）</strong>：本机驱动 48×48 像素萌宠「豆豆」状态、点亮 7 天像素连击灯带与每日步豆产出。</li>
                        <li><strong>跑步体能训练（<code>HKWorkoutType</code> / running Workouts）</strong>：本机累加 600 km 跑鞋耐久里程与步豆产出。</li>
                        <li><strong>可选步行+跑步距离（<code>HKQuantityTypeIdentifierDistanceWalkingRunning</code> / <code>distanceWalkingRunning</code>）</strong>：仅在你手动开启「计入日常步行里程」开关后本机只读。</li>
                        <li><strong>可选运动与健身（Motion &amp; Fitness / CoreMotion 协处理器）</strong>：仅在你明确授权后于本机读取设备运动协处理器，用于前台实时计步（live foreground step counter）。该实时计步数据仅在本机内存中即时展示，<strong>绝不上传任何服务器，也绝不写入 iCloud / CloudKit 或向 iCloud 同步</strong>。</li>
                        <li><strong>可选本地通知提醒（默认关闭）</strong>：晚间步数打卡提醒与跑鞋耐久提醒默认关闭；仅当你主动在设置页开启时，才请求系统本地通知权限并通过 <code>UNUserNotificationCenter</code> 纯本机调度，无远程推送服务器，也不收集设备推送令牌。</li>
                        <li><strong>本机渲染分享卡</strong>：复古掌机像素战报分享卡完全在你的 iPhone 本机渲染生成，仅在你主动调用系统分享菜单时才由你决定保存或分享。</li>
                        <li>步豆绝不申请写入 Apple 健康权限，健康数据仅留存本机 App Group（供主 App 与步豆桌面/锁屏小组件本机共享），<strong>绝不写入 iCloud / CloudKit、绝不向 iCloud 同步、绝不上传开发者服务器、绝不用于广告或数据挖掘</strong>；卸载 App 即彻底清空本机数据。</li>
                      </ul>
                    """
                elif app_key == "clackpaw":
                    extra_tile_sec_zh = """
                      <h2>3. 纯离线 · 无网络请求与「允许完全访问」透明说明</h2>
                      <ul>
                        <li><strong>无需完全访问即可完整使用核心体验</strong>：像素橘猫动画、Cream Desk 浅/深双主题、本地词典联想、短语/颜文字快捷条与系统键音均无需开启「允许完全访问」。</li>
                        <li><strong>可选开启完全访问的唯一用途</strong>：仅因 iOS 系统架构要求，用于允许键盘扩展播放本机内置的 3 档 WAV 音效（麻将红轴 Mahjong Thock / 机械青轴 Blue Clicky / 猫呼噜 Soft Purr）。</li>
                        <li><strong>零联网与零击键记录</strong>：无论是否开启完全访问，咔哒爪均不发起任何网络请求、不记录也不上传任何输入文本、不集成任何第三方统计或广告 SDK；主题与短语设置仅保存在本机 <code>UserDefaults</code> / App Group 容器中，卸载即清空。</li>
                      </ul>
                    """
                else:
                    extra_tile_sec_zh = ""
                iap_num_zh = "4" if app_key in ("mistatlas", "cabinreel", "dueswap", "pacepip", "clackpaw") else "3"
                contact_num_zh = "5" if app_key in ("mistatlas", "cabinreel", "dueswap", "pacepip", "clackpaw") else "4"
                priv_body = f"""
                <div class="container-narrow">
                  {bc_p_html}
                  <article>
                    <header class="article-header">
                      <span class="pill pill-accent">{esc(loc['name'])} · 隐私政策</span>
                      <h1>{esc(loc['full_name'])} — 隐私政策</h1>
                      <div class="article-meta">
                        <span>生效日期：{app_effective_date}</span>
                        <span>开发者：{esc(site['studio_name'])}（{esc(site['founder'])}）</span>
                      </div>
                    </header>

                    <section class="summary-box">
                      <div class="summary-box-title">核心隐私承诺 · PRIVACY SUMMARY</div>
                      <p class="summary-tldr">{summary_tldr_zh}</p>
                      <div class="kpi-grid">
                        <div class="kpi-cell"><div class="kpi-label">个人足迹 / 数据存储</div><div class="kpi-value">仅存当前用户本机</div></div>
                        <div class="kpi-cell"><div class="kpi-label">第三方追踪 / 广告</div><div class="kpi-value">零追踪 · 零广告</div></div>
                        <div class="kpi-cell"><div class="kpi-label">生效日期</div><div class="kpi-value mono">{app_effective_date}</div></div>
                      </div>
                    </section>

                    <div class="prose">
                      <h2>1. 我们不收集哪些数据</h2>
                      <ul>
                        <li>不要求注册或登录任何账号，不收集姓名、手机号、邮箱或设备识别符（IDFA）。</li>
                        <li>不集成任何第三方广告 SDK、数据分析追踪 SDK 或跨应用行为画像工具。</li>
                        <li>不设有任何用于收集用户业务数据或位置轨迹的开发者后台服务器。</li>
                      </ul>

                      <h2>2. 本机数据与系统权限说明</h2>
                      <p>{esc(spec_p)}</p>
                      <p>你可以随时在 iPhone 的「设置」中撤回任何已授予的系统权限，或在 App 内直接删除数据、卸载应用以彻底清除全部本地记录。</p>
                      {extra_tile_sec_zh}
                      <h2>{iap_num_zh}. 应用内购买与交易</h2>
                      <p>所有应用内购买（In-App Purchase）及「恢复购买」流程完全由 Apple App Store 通过 StoreKit 原生处理，我们无法获取或存储你的银行卡、支付方式或账单地址。</p>

                      <h2>{contact_num_zh}. 政策更新与联系我们</h2>
                      <p>若未来因功能演进需要更新本隐私政策，我们将在本页面同步公布并更新顶部生效日期。如对隐私保护有任何疑问，欢迎随时联系开发者邮箱：<a href="mailto:{esc(support_email)}">{esc(support_email)}</a>。</p>
                    </div>

                    <div class="hero-actions" style="margin-top:28px;">
                      <a class="btn btn-secondary btn-sm" href="{prefix}/{app_key}/support/">前往 {esc(loc['name'])} 技术支持</a>
                      <a class="btn btn-secondary btn-sm" href="{prefix}/{app_key}/">返回 {esc(loc['name'])} 产品页</a>
                      {app_store_action_btn(app, lang, prefix, small=True)}
                    </div>
                  </article>
                </div>
                """
            else:
                if app_key == "mistatlas":
                    summary_tldr_en = f"{esc(loc['name'])} keeps all personal footprints and exploration records strictly in on-device local storage: we <strong>do not collect, upload, or sell</strong> your personal GPS history or identity. Zero accounts, zero developer servers, and zero ad trackers. Base map rendering loads public vector tiles and glyphs on demand from OpenFreeMap (tiles.openfreemap.org)."
                elif app_key == "cabinreel":
                    summary_tldr_en = f"{esc(loc['name'])} is a strict Bring Your Own Content (BYOC) media player: <strong>zero built-in third-party movies or live feeds, and zero uploads of your video files, playlists, or NAS credentials</strong>. Zero accounts, zero ads, and zero developer servers; NAS credentials stay encrypted exclusively inside iOS Keychain."
                elif app_key == "dueswap":
                    summary_tldr_en = f"{esc(loc['name'])} is local-first by default with zero accounts, zero ads, and zero third-party tracking SDKs (App Store <strong>Data Not Collected</strong>): optional Apple iCloud private sync is <strong>off by default</strong> with zero network traffic while off; when manually enabled, records sync strictly through your own encrypted <strong>Apple CloudKit Private Database</strong>, where <strong>the developer can never read, collect, access, analyze, or share your data</strong>."
                elif app_key == "pacepip":
                    summary_tldr_en = f"{esc(loc['name'])} is 100% offline and on-device (App Store Privacy Label: <strong>Data Not Collected</strong>): read-only local Apple Health access for Step Count (<code>stepCount</code>), running Workouts, and optional Walking + Running Distance (<code>distanceWalkingRunning</code>), plus optional on-device <strong>Motion &amp; Fitness</strong> (CoreMotion coprocessor) for a live foreground step counter (in-memory live display only). We <strong>never collect, upload, write to or sync to iCloud/CloudKit, sell, or share</strong> any personal or health data — zero accounts, zero ads, and zero third-party SDKs."
                elif app_key == "clackpaw":
                    summary_tldr_en = f"{esc(loc['name'])} is <strong>100% Offline · No Network Requests</strong> (App Store Privacy Label: <strong>Data Not Collected</strong>): pixel cat animations, local dictionary suggestions, and system key clicks work without Allow Full Access; optional Allow Full Access is used solely so iOS allows playback of locally bundled WAV sounds — still <strong>zero network requests, zero keystroke logging, zero uploads, and zero tracking</strong>."
                else:
                    summary_tldr_en = f"{esc(loc['name'])} is built on a strict offline-first, on-device architecture: we <strong>do not collect, upload, or sell</strong> your personal data. Zero accounts, zero ads, and zero third-party tracking SDKs."
                if app_key == "mistatlas":
                    extra_tile_sec_en = """
                      <h2>3. Third-Party Public Map Tile Service (OpenFreeMap)</h2>
                      <p>To render crisp base vector maps, MistAtlas fetches vector tiles and font glyphs on demand from the public third-party tile service <strong>OpenFreeMap (<code>tiles.openfreemap.org</code>)</strong>.</p>
                      <ul>
                        <li>The OpenFreeMap server receives only the standard network request IP address and the tile coordinates of the map region currently displayed on screen.</li>
                        <li>MistAtlas <strong>never</strong> transmits any user account, device identifier, or personal GPS footprint history to OpenFreeMap or any other third party.</li>
                      </ul>
                    """
                elif app_key == "cabinreel":
                    extra_tile_sec_en = """
                      <h2>3. Bring Your Own Content (BYOC) &amp; Private NAS Credentials</h2>
                      <p>CabinReel plays only local videos you import or connects directly to your own private LAN/NAS servers (WebDAV, SMB, Emby) and user-supplied M3U URLs:</p>
                      <ul>
                        <li>Zero built-in, hosted, or recommended third-party movies, shows, or broadcast feeds.</li>
                        <li>All network connections go directly from your iPhone to your own server endpoints with zero developer relay server in between.</li>
                        <li>Your NAS hostnames, usernames, and passwords are stored exclusively inside Apple's encrypted on-device iOS Keychain and are never uploaded externally.</li>
                      </ul>
                    """
                elif app_key == "dueswap":
                    extra_tile_sec_en = """
                      <h2>3. Optional Apple Native iCloud Private Sync (Off by Default) &amp; .dueswap Backups</h2>
                      <ul>
                        <li><strong>Local-First by Default, Zero Network Access When Off</strong>: DueSwap stores all data locally by default with zero account registration. Apple iCloud private sync is <strong>off by default</strong>, and the app makes zero network requests while sync is disabled.</li>
                        <li><strong>Opt-In Apple CloudKit Private Database Sync (Pro)</strong>: Only when you manually turn on the sync toggle are your consumable lists, swap history, settings, and part photos encrypted and stored in your own personal iCloud container via <strong>Apple CloudKit Private Database</strong>. <strong>The developer cannot read, collect, access, analyze, or share any user data</strong> (aligned with Apple App Store <code>Data Not Collected</code>).</li>
                        <li><strong>Full User Control</strong>: You can turn off iCloud sync at any time, and you can delete the cloud copy at any time while keeping all local data intact on your device.</li>
                        <li><strong>Self-Contained Local Backup (<code>.dueswap</code>)</strong>: Local backup exports a <code>.dueswap</code> ZIP archive containing your records and part photos (while remaining 100% compatible with legacy plain JSON backups), kept and transferred entirely under your control.</li>
                      </ul>
                    """
                elif app_key == "pacepip":
                    extra_tile_sec_en = """
                      <h2>3. Apple Health (HealthKit) Read-Only, Optional Motion &amp; Fitness Live Step Counter &amp; Local Reminders</h2>
                      <p>PacePip strictly follows Apple HealthKit privacy guidelines (Guideline 5.1.3) and accesses local health and motion data only after you explicitly opt in:</p>
                      <ul>
                        <li><strong>Step Count (<code>HKQuantityTypeIdentifierStepCount</code> / <code>stepCount</code>)</strong>: used locally on your iPhone to animate your 48×48 pixel companion, track your 7-day streak, and award daily Pip Beans.</li>
                        <li><strong>Running Workouts (<code>HKWorkoutType</code>)</strong>: used locally to tally mileage on your 600 km running shoe durability card and award Pip Beans.</li>
                        <li><strong>Optional Walking + Running Distance (<code>HKQuantityTypeIdentifierDistanceWalkingRunning</code> / <code>distanceWalkingRunning</code>)</strong>: read locally only if you manually enable the daily walking-distance toggle on the Shoes card.</li>
                        <li><strong>Optional Motion &amp; Fitness (CoreMotion Coprocessor)</strong>: only after you explicitly grant permission, PacePip reads your iPhone's local motion coprocessor for a live foreground step counter. This real-time reading stays strictly in on-device memory for live display only — <strong>never uploaded to any server and never written to or synced to iCloud / CloudKit</strong>.</li>
                        <li><strong>Optional Local Reminder Notifications (Off by Default)</strong>: evening step check-in and shoe durability reminders are off by default; notification permission is requested only if you manually enable them in Settings and scheduled strictly on-device via <code>UNUserNotificationCenter</code> with zero remote push servers and zero push tokens collected.</li>
                        <li><strong>On-Device Pixel Share Cards</strong>: retro handheld recap share cards are rendered entirely on your iPhone and only saved or shared when you explicitly invoke the iOS share sheet.</li>
                        <li>PacePip never requests write permission to Apple Health. All readings remain inside your iPhone's local App Group container (shared solely between PacePip and its own Home Screen / Lock Screen widgets), are <strong>never written to or synced to iCloud or CloudKit, never uploaded to any developer server, and never used for advertising or data mining</strong>. Uninstalling PacePip permanently deletes all local app data.</li>
                      </ul>
                    """
                elif app_key == "clackpaw":
                    extra_tile_sec_en = """
                      <h2>3. 100% Offline · No Network Requests &amp; Allow Full Access Transparency</h2>
                      <ul>
                        <li><strong>Works Without Allow Full Access</strong>: pixel tabby cat animations, Cream Desk light &amp; dark themes, local dictionary suggestions, quick phrases/kaomoji, and standard iOS key clicks all work without turning on Allow Full Access.</li>
                        <li><strong>Sole Purpose of Optional Allow Full Access</strong>: required only by iOS so the keyboard extension can play its 3 locally bundled WAV sound profiles (Mahjong Thock, Blue Clicky, Soft Purr).</li>
                        <li><strong>Zero Network Calls &amp; Zero Keystroke Logging</strong>: whether Allow Full Access is off or on, ClackPaw makes zero network requests, never logs or uploads what you type, and embeds zero analytics or ad SDKs. Preferences stay strictly in local <code>UserDefaults</code> / App Group storage and are removed when uninstalled.</li>
                      </ul>
                    """
                else:
                    extra_tile_sec_en = ""
                iap_num_en = "4" if app_key in ("mistatlas", "cabinreel", "dueswap", "pacepip", "clackpaw") else "3"
                contact_num_en = "5" if app_key in ("mistatlas", "cabinreel", "dueswap", "pacepip", "clackpaw") else "4"
                priv_body = f"""
                <div class="container-narrow">
                  {bc_p_html}
                  <article>
                    <header class="article-header">
                      <span class="pill pill-accent">{esc(loc['name'])} · PRIVACY POLICY</span>
                      <h1>{esc(loc['full_name'])} — Privacy Policy</h1>
                      <div class="article-meta">
                        <span>Effective Date: {app_effective_date}</span>
                        <span>Developer: {esc(site['studio_name'])} ({esc(site['founder'])})</span>
                      </div>
                    </header>

                    <section class="summary-box">
                      <div class="summary-box-title">PRIVACY AT A GLANCE</div>
                      <p class="summary-tldr">{summary_tldr_en}</p>
                      <div class="kpi-grid">
                        <div class="kpi-cell"><div class="kpi-label">Personal Data Storage</div><div class="kpi-value">On-Device Local Only</div></div>
                        <div class="kpi-cell"><div class="kpi-label">Trackers & Ads</div><div class="kpi-value">Zero SDKs · Zero Ads</div></div>
                        <div class="kpi-cell"><div class="kpi-label">Effective Date</div><div class="kpi-value mono">{app_effective_date}</div></div>
                      </div>
                    </section>

                    <div class="prose">
                      <h2>1. Data We Do Not Collect</h2>
                      <ul>
                        <li>No account registration or login is required. We do not collect names, email addresses, phone numbers, or advertising identifiers (IDFA).</li>
                        <li>No third-party advertising networks, behavioral analytics SDKs, or cross-app trackers are embedded in the app.</li>
                        <li>We operate no backend server that stores or reads your personal app records or location history.</li>
                      </ul>

                      <h2>2. On-Device Data & Optional System Permissions</h2>
                      <p>{esc(spec_p)}</p>
                      <p>You stay in complete control at all times: you may revoke any iOS permission in iPhone Settings, delete individual entries, or uninstall the app to remove all local app data.</p>
                      {extra_tile_sec_en}
                      <h2>{iap_num_en}. In-App Purchases</h2>
                      <p>All in-app purchases and purchase restoration are processed exclusively by Apple through StoreKit. We never see or store your payment credentials or billing details.</p>

                      <h2>{contact_num_en}. Policy Updates & Contact</h2>
                      <p>If this Privacy Policy is updated in the future, the revised version and effective date will be posted on this page. For any privacy questions, contact us at <a href="mailto:{esc(support_email)}">{esc(support_email)}</a>.</p>
                    </div>

                    <div class="hero-actions" style="margin-top:28px;">
                      <a class="btn btn-secondary btn-sm" href="{prefix}/{app_key}/support/">{esc(loc['name'])} Support</a>
                      <a class="btn btn-secondary btn-sm" href="{prefix}/{app_key}/">Back to {esc(loc['name'])}</a>
                      {app_store_action_btn(app, lang, prefix, small=True)}
                    </div>
                  </article>
                </div>
                """
            priv_ld = {
                "@context": "https://schema.org",
                "@type": "WebPage",
                "name": priv_title,
                "url": domain + f"{prefix}{priv_en_path}",
                "description": priv_desc,
                "dateModified": app_effective_date,
                "inLanguage": "zh-Hans" if is_zh else "en",
            }
            write_text(
                f"zh/{app_key}/privacy/index.html" if is_zh else f"{app_key}/privacy/index.html",
                render_page(
                    site=site, lang=lang, en_path=priv_en_path, title=priv_title, description=priv_desc,
                    body_html=priv_body, active_nav=app_key, json_ld=[priv_ld, bc_p_ld],
                    og_image=app["header_image"],
                ),
            )
            sitemap_urls.append(domain + f"{prefix}{priv_en_path}")


def build_clackpaw_legal_pages(site: dict[str, Any], sitemap_urls: list[str]) -> None:
    """Build bilingual Landing, Support, and Privacy Policy pages for ClackPaw (咔哒爪)."""
    domain = site["domain"].rstrip("/")
    effective_date = site["lastmod"]
    support_email = site.get("support_email", site["contact_email"])

    clackpaw_faqs = {
        "en": [
            {
                "q": "Why does iOS Settings show an \"Allow Full Access\" toggle for ClackPaw?",
                "a": "iOS displays this system toggle for all third-party keyboards, and it is OFF by default. Without enabling Allow Full Access, you can still use 100% of ClackPaw's typing, pixel cat animations, local dictionary suggestions, kaomoji phrase bar, and standard iOS key click sounds. Turning it on is strictly optional and only required by iOS keyboard extension sandbox rules so ClackPaw can play its locally bundled custom mechanical / cat purr WAV sound effects and haptic feedback. Even when enabled, ClackPaw remains 100% offline with zero network requests and zero keystroke logging.",
            },
            {
                "q": "How do I switch between the 3 sound profiles (Mahjong Red / Crisp Blue / Cat Purr) and the kaomoji phrase bar?",
                "a": "Use the quick sound button on the ClackPaw keyboard toolbar (or open the ClackPaw app) to cycle between Mahjong Red, Crisp Blue, and Cat Purr sound profiles. Tap the kaomoji / phrase bar toggle on the top bar of the keyboard to browse and insert preset kaomoji and quick phrases in one tap.",
            },
            {
                "q": "My keyboard has no sound — how do I troubleshoot?",
                "a": "Please check four quick settings: (1) Make sure your iPhone Ring/Silent switch (or Silent Mode) is not muted; (2) Raise your iPhone media and ringer volume; (3) Open iPhone Settings → Sounds & Haptics → Keyboard Feedback and confirm Sound is enabled for system key clicks; (4) If you want to hear the custom locally bundled WAV sounds (Mahjong Red / Crisp Blue / Cat Purr), confirm Allow Full Access is turned on under Settings → ClackPaw → Keyboards and that sound is enabled inside ClackPaw.",
            },
        ],
        "zh": [
            {
                "q": "为什么系统设置里会有「允许完全访问」开关？不开能正常用吗？",
                "a": "这是 iOS 对所有第三方键盘统一展示的系统开关，默认关闭。不开启也能 100% 正常使用全部核心功能：打字输入、像素小猫实时动画、本地词典联想、颜文字短语条与系统按键声。可选开启仅因 iOS 键盘扩展沙盒机制限制，用于播放应用内本地打包的自定义机械轴 / 猫呼噜 WAV 音效与精细触感反馈。即便开启，咔哒爪也依然 100% 纯离线、绝不发起任何网络请求、绝不记录任何击键内容。",
            },
            {
                "q": "如何在键盘上切换 3 档音效（麻将红轴 / 机械青轴 / 猫呼噜）与颜文字短语条？",
                "a": "点击键盘顶部工具栏的音效切换按钮（或打开咔哒爪主 App 设置），即可在「麻将红轴」「机械青轴」「猫呼噜」三档本地音效之间一键切换；点击顶部栏的颜文字短语条入口，即可展开并一键输入常用颜文字与快捷短语。",
            },
            {
                "q": "遇到键盘无声如何排查？",
                "a": "请按以下 4 项依次检查：① 确认 iPhone 侧边静音拨片（或静音模式）未开启静音；② 调高手机媒体音量与铃声音量；③ 前往 iPhone「设置 → 声音与触感 → 键盘反馈」，确认已开启「声音」（用于系统按键声）；④ 如需播放本地自定义 WAV 机械/猫呼噜音效，请确认已在「设置 → 咔哒爪（ClackPaw）→ 键盘」中打开可选的「允许完全访问」，且 App 内音效开关未处于静音状态。",
            },
        ],
    }

    clackpaw_highlights = {
        "en": [
            "Creamy retro mechanical-style keycap design paired with a lively pixel cat companion that reacts as you type",
            "3 locally bundled custom sound profiles — Mahjong Red, Crisp Blue, and Cat Purr — plus crisp haptic feedback",
            "Built-in kaomoji & quick phrase bar alongside fast local dictionary suggestions",
            "100% offline architecture: zero keystroke logging, zero network requests, zero third-party SDKs (App Store Privacy Label: Data Not Collected)",
            "Optional Allow Full Access: OFF by default and 100% usable without it; optional toggle is solely for playing locally bundled custom WAV sounds & haptics, still with zero network requests",
            "Simple $4.99 / ¥12 one-time purchase — no subscriptions, no ads, no accounts; settings stay strictly on-device in UserDefaults",
        ],
        "zh": [
            "奶油复古机械风键帽视觉，搭配随打字节奏实时互动的像素小猫动画",
            "内置 3 档纯本地打包自定义音效：麻将红轴、机械青轴、猫呼噜，并支持细腻触感反馈",
            "集成一键颜文字短语条与流畅本地词典联想，日常聊天高效顺手",
            "100% 纯本机离线架构：零击键记录、无任何网络请求、零第三方 SDK（严格对应 App Store 隐私标签 Data Not Collected）",
            "透明的可选「允许完全访问」设计：默认关闭且不开也能 100% 正常使用，可选开启仅用于播放本地 WAV 自定义音效与触感，开启后依然绝不联网",
            "¥12 / $4.99 一次性买断，无订阅、无广告、免账号；全部偏好设置仅存于本机 UserDefaults",
        ],
    }

    for lang in ("en", "zh"):
        is_zh = lang == "zh"
        prefix = "/zh" if is_zh else ""
        app_name = "咔哒爪（ClackPaw）" if is_zh else "ClackPaw"
        short_name = "咔哒爪" if is_zh else "ClackPaw"

        # --- 0. Product Landing Page (/clackpaw/ & /zh/clackpaw/) ---
        land_en_path = "/clackpaw/"
        bc_l_html, bc_l_ld = breadcrumb_html_and_ld(
            domain,
            [
                ("首页" if is_zh else "Home", f"{prefix}/"),
                (app_name, f"{prefix}{land_en_path}"),
            ],
        )
        land_faq_block, land_faq_ld = faq_html_and_ld(
            clackpaw_faqs[lang],
            "常见问题" if is_zh else "Frequently Asked Questions",
        )
        highlights_li = "".join(f"<li>{esc(h)}</li>" for h in clackpaw_highlights[lang])

        if is_zh:
            land_title = "咔哒爪（ClackPaw）— 奶油复古机械风纯离线像素小猫键盘 | PHKA Lab"
            land_desc = "咔哒爪（ClackPaw）是 PHKA Lab 打造的奶油复古机械风纯离线像素小猫 iOS 键盘：¥12 / $4.99 一次性买断，内置麻将红轴/机械青轴/猫呼噜 3 档本地音效与颜文字短语条，零击键记录、无网络请求（Data Not Collected）。"
            land_full_name = "咔哒爪（ClackPaw）— 奶油复古机械风像素小猫键盘"
            land_body = f"""
            <div class="container">
              {bc_l_html}
              <section class="hero" style="padding-top:20px;">
                <div class="app-card-head" style="margin-bottom:18px;">
                  <div class="brand-mark" style="width:76px;height:76px;border-radius:18px;font-size:26px;flex-shrink:0;" aria-hidden="true">CP</div>
                  <div>
                    <span class="hero-eyebrow" style="margin-bottom:6px;">iOS · 纯离线 · 一次性买断无订阅</span>
                    <h1 style="margin:0;">{esc(land_full_name)}</h1>
                  </div>
                </div>
                <p class="hero-lead">把温润的奶油复古机械键盘与活泼的像素小猫装进你的 iPhone。咔哒爪（ClackPaw）内置麻将红轴、机械青轴与猫呼噜 3 档本地音效、像素小猫实时互动动画、本地词典联想与颜文字短语条——主 App 与键盘扩展全程纯离线运行，零击键记录、零网络请求、零第三方 SDK。</p>
                <p style="font-size:14px;color:var(--text-light);margin:-12px 0 24px;">¥12 / $4.99 一次性买断，无订阅、无广告、不收集任何数据（App Store 隐私标签：Data Not Collected）。</p>
                <div class="hero-actions">
                  <a class="btn btn-primary" href="/zh/clackpaw/support/">3 步开启指引与支持</a>
                  <a class="btn btn-secondary" href="/zh/clackpaw/privacy/">阅读隐私政策</a>
                  <a class="btn btn-secondary btn-sm" href="mailto:{esc(support_email)}?subject=ClackPaw">联系开发者</a>
                </div>
              </section>

              <section class="section">
                <div class="section-head">
                  <h2>核心特性</h2>
                </div>
                <div class="card prose">
                  <ul style="margin:0;">{highlights_li}</ul>
                </div>
              </section>

              <section class="section">
                <div class="section-head">
                  <h2>隐私架构与快速入口</h2>
                </div>
                <div class="grid-3">
                  <div class="card card-compact">
                    <span class="pill pill-accent" style="width:fit-content;">零击键记录</span>
                    <h3 style="margin:4px 0 0;font-size:16px;">纯本机离线 · Data Not Collected</h3>
                    <p style="margin:0;color:var(--text-muted);font-size:14px;">不记录、不缓存、不上传任何输入文本或剪贴板内容，无任何第三方统计或广告 SDK。</p>
                  </div>
                  <div class="card card-compact">
                    <span class="pill" style="width:fit-content;">可选完全访问</span>
                    <h3 style="margin:4px 0 0;font-size:16px;">默认关闭 · 开启也绝不联网</h3>
                    <p style="margin:0;color:var(--text-muted);font-size:14px;">不开即可 100% 打字、看像素小猫与使用系统键音；可选开启仅用于播放本地打包 WAV 自定义音效。</p>
                  </div>
                  <div class="card card-compact">
                    <span class="pill" style="width:fit-content;">官方支持</span>
                    <h3 style="margin:4px 0 0;font-size:16px;">3 步启用与直连开发者</h3>
                    <p style="margin:0;color:var(--text-muted);font-size:14px;">查看 <a href="/zh/clackpaw/support/">官方支持中心</a> 与 <a href="/zh/clackpaw/privacy/">完整隐私政策</a>，或致信 <a href="mailto:{esc(support_email)}">{esc(support_email)}</a>。</p>
                  </div>
                </div>
              </section>

              <section class="section">
                {land_faq_block}
              </section>
            </div>
            """
        else:
            land_title = "ClackPaw — Creamy Retro Mechanical Pixel Cat iOS Keyboard | PHKA Lab"
            land_desc = "ClackPaw is a creamy retro mechanical-style, 100% offline pixel cat iOS keyboard by PHKA Lab. $4.99 / ¥12 one-time purchase with 3 local sound profiles (Mahjong Red, Crisp Blue, Cat Purr), kaomoji phrase bar, and zero keystroke logging (Data Not Collected)."
            land_full_name = "ClackPaw — Retro Mechanical Pixel Cat Keyboard"
            land_body = f"""
            <div class="container">
              {bc_l_html}
              <section class="hero" style="padding-top:20px;">
                <div class="app-card-head" style="margin-bottom:18px;">
                  <div class="brand-mark" style="width:76px;height:76px;border-radius:18px;font-size:26px;flex-shrink:0;" aria-hidden="true">CP</div>
                  <div>
                    <span class="hero-eyebrow" style="margin-bottom:6px;">iOS · 100% OFFLINE · ONE-TIME PURCHASE</span>
                    <h1 style="margin:0;">{esc(land_full_name)}</h1>
                  </div>
                </div>
                <p class="hero-lead">Bring a creamy retro mechanical keyboard and a lively pixel cat companion to your iPhone. ClackPaw combines 3 locally bundled sound profiles (Mahjong Red, Crisp Blue, Cat Purr), real-time pixel cat animations, local dictionary suggestions, and a one-tap kaomoji phrase bar — running 100% offline with zero keystroke logging, zero network requests, and zero third-party SDKs.</p>
                <p style="font-size:14px;color:var(--text-light);margin:-12px 0 24px;">$4.99 / ¥12 one-time purchase — no subscriptions, no ads, zero data collection (App Store Privacy Label: Data Not Collected).</p>
                <div class="hero-actions">
                  <a class="btn btn-primary" href="/clackpaw/support/">3-Step Setup &amp; Support</a>
                  <a class="btn btn-secondary" href="/clackpaw/privacy/">Read Privacy Policy</a>
                  <a class="btn btn-secondary btn-sm" href="mailto:{esc(support_email)}?subject=ClackPaw">Contact Developer</a>
                </div>
              </section>

              <section class="section">
                <div class="section-head">
                  <h2>Key Capabilities</h2>
                </div>
                <div class="card prose">
                  <ul style="margin:0;">{highlights_li}</ul>
                </div>
              </section>

              <section class="section">
                <div class="section-head">
                  <h2>Privacy Architecture &amp; Quick Links</h2>
                </div>
                <div class="grid-3">
                  <div class="card card-compact">
                    <span class="pill pill-accent" style="width:fit-content;">ZERO LOGGING</span>
                    <h3 style="margin:4px 0 0;font-size:16px;">100% Offline · Data Not Collected</h3>
                    <p style="margin:0;color:var(--text-muted);font-size:14px;">Never records, caches, analyzes, or uploads keystrokes or clipboard text. Zero analytics or ad SDKs.</p>
                  </div>
                  <div class="card card-compact">
                    <span class="pill" style="width:fit-content;">OPTIONAL FULL ACCESS</span>
                    <h3 style="margin:4px 0 0;font-size:16px;">OFF by Default · Zero Network</h3>
                    <p style="margin:0;color:var(--text-muted);font-size:14px;">100% usable without enabling Allow Full Access; optional toggle is solely for playing locally bundled WAV sound effects and haptics.</p>
                  </div>
                  <div class="card card-compact">
                    <span class="pill" style="width:fit-content;">OFFICIAL SUPPORT</span>
                    <h3 style="margin:4px 0 0;font-size:16px;">Setup Guide &amp; Direct Contact</h3>
                    <p style="margin:0;color:var(--text-muted);font-size:14px;">Visit the <a href="/clackpaw/support/">Support Center</a>, read the <a href="/clackpaw/privacy/">Privacy Policy</a>, or email <a href="mailto:{esc(support_email)}">{esc(support_email)}</a>.</p>
                  </div>
                </div>
              </section>

              <section class="section">
                {land_faq_block}
              </section>
            </div>
            """

        land_ld: dict[str, Any] = {
            "@context": "https://schema.org",
            "@type": "SoftwareApplication",
            "name": land_full_name,
            "softwareVersion": "1.0",
            "operatingSystem": "iOS",
            "applicationCategory": "UtilitiesApplication",
            "url": domain + f"{prefix}{land_en_path}",
            "description": land_desc,
            "author": {"@type": "Organization", "name": site["studio_name"]},
            "sameAs": [f"{domain}/clackpaw/"],
            "offers": {
                "@type": "Offer",
                "price": "4.99",
                "priceCurrency": "USD",
                "description": "$4.99 / ¥12 one-time purchase, no subscription.",
            },
        }
        write_text(
            "zh/clackpaw/index.html" if is_zh else "clackpaw/index.html",
            render_page(
                site=site,
                lang=lang,
                en_path=land_en_path,
                title=land_title,
                description=land_desc,
                body_html=land_body,
                active_nav="",
                json_ld=[land_ld, land_faq_ld, bc_l_ld],
            ),
        )
        sitemap_urls.append(domain + f"{prefix}{land_en_path}")

        # --- 1. Support Page ---
        sup_en_path = "/clackpaw/support/"
        bc_s_html, bc_s_ld = breadcrumb_html_and_ld(
            domain,
            [
                ("首页" if is_zh else "Home", f"{prefix}/"),
                (app_name, f"{prefix}{land_en_path}"),
                ("技术支持" if is_zh else "Support", f"{prefix}{sup_en_path}"),
            ],
        )
        faq_block, faq_ld = faq_html_and_ld(
            clackpaw_faqs[lang],
            "常见问题与排查 · FAQ" if is_zh else "Frequently Asked Questions",
        )
        sup_title = (
            "咔哒爪（ClackPaw）官方支持与使用指南 | PHKA Lab"
            if is_zh
            else "ClackPaw Support & Setup Guide | PHKA Lab"
        )
        sup_desc = (
            f"咔哒爪（ClackPaw）奶油复古机械风纯离线像素小猫 iOS 键盘官方支持页：3 步开启键盘指引、允许完全访问说明、3 档音效与颜文字切换、无声排查及支持邮箱 {support_email}。"
            if is_zh
            else f"Official support for ClackPaw — creamy retro mechanical-style 100% offline pixel cat iOS keyboard ($4.99 / ¥12 one-time). 3-step setup guide, Allow Full Access FAQ, sound profiles, troubleshooting, and direct email {support_email}."
        )

        if is_zh:
            setup_steps_html = """
            <section style="margin:28px 0;">
              <h2 style="font-size:22px;margin:0 0 12px;">3 步开启咔哒爪键盘</h2>
              <p style="margin:0 0 16px;color:var(--text-muted);">安装完成后，只需 30 秒即可在全系统任意输入框中启用咔哒爪（ClackPaw）。</p>
              <div class="grid-3">
                <div class="card card-compact">
                  <span class="pill pill-accent" style="width:fit-content;">STEP 1 · 添加键盘</span>
                  <h3 style="margin:4px 0 0;font-size:16px;">在系统设置中启用</h3>
                  <p style="margin:0;color:var(--text-muted);font-size:14px;">打开 iPhone <strong>设置 → 咔哒爪（ClackPaw）→ 键盘 → 开启 ClackPaw</strong>（或前往 设置 → 通用 → 键盘 → 键盘 → 添加新键盘 → ClackPaw）。</p>
                </div>
                <div class="card card-compact">
                  <span class="pill" style="width:fit-content;">STEP 2 · 可选音效开关</span>
                  <h3 style="margin:4px 0 0;font-size:16px;">按需开启本地 WAV 音效</h3>
                  <p style="margin:0;color:var(--text-muted);font-size:14px;">默认关闭即可 100% 正常打字与看像素小猫动画；如需播放应用内本地打包的自定义机械/猫呼噜 WAV 音效与触感，可按需打开<strong>允许完全访问</strong>（依然纯离线无网络）。</p>
                </div>
                <div class="card card-compact">
                  <span class="pill" style="width:fit-content;">STEP 3 · 切换使用</span>
                  <h3 style="margin:4px 0 0;font-size:16px;">点按地球图标切换</h3>
                  <p style="margin:0;color:var(--text-muted);font-size:14px;">打开信息、备忘录或任意输入界面，轻点或长按键盘左下角的<strong>地球图标 🌐</strong>，选择 <strong>ClackPaw</strong> 即可开始体验奶油复古机械敲击感。</p>
                </div>
              </div>
            </section>
            """
            sup_body = f"""
            <div class="container-narrow">
              {bc_s_html}
              <article>
                <header class="article-header">
                  <div class="app-card-head" style="margin-bottom:14px;">
                    <div class="brand-mark" style="width:54px;height:54px;border-radius:14px;font-size:20px;" aria-hidden="true">CP</div>
                    <div>
                      <span class="pill pill-accent">官方技术支持 · SUPPORT</span>
                      <h1 style="margin:6px 0 0;font-size:clamp(24px,3.6vw,34px);">咔哒爪（ClackPaw）官方支持中心</h1>
                    </div>
                  </div>
                  <p class="hero-lead" style="margin:0;">奶油复古机械风纯离线像素小猫 iOS 键盘 —— <strong>¥12 / $4.99 一次性买断，无订阅、无广告、零击键记录</strong>。下方提供 3 步启用指引、常见排查与开发者直连支持。</p>
                </header>

                <section class="summary-box">
                  <div class="summary-box-title">快速支持入口 · QUICK CONTACT</div>
                  <p class="summary-tldr">官方支持邮箱：<a href="mailto:{esc(support_email)}"><strong>{esc(support_email)}</strong></a></p>
                  <div class="kpi-grid">
                    <div class="kpi-cell">
                      <div class="kpi-label">买断定价</div>
                      <div class="kpi-value">¥12 / $4.99 一次买断</div>
                    </div>
                    <div class="kpi-cell">
                      <div class="kpi-label">隐私与联网</div>
                      <div class="kpi-value">纯离线 · Data Not Collected</div>
                    </div>
                    <div class="kpi-cell">
                      <div class="kpi-label">隐私政策</div>
                      <div class="kpi-value"><a href="/zh/clackpaw/privacy/">查看隐私政策 →</a></div>
                    </div>
                  </div>
                </section>

                {setup_steps_html}

                {faq_block}

                <section class="card" style="margin:24px 0;">
                  <h2 style="margin:0;font-size:20px;">联系开发者与隐私政策</h2>
                  <p style="margin:0;color:var(--text-muted);">如遇到任何使用问题或功能建议，欢迎直接邮件联系独立开发者，并在邮件中附上你的 iOS 版本号以便更快定位。</p>
                  <div class="hero-actions">
                    <a class="btn btn-primary btn-sm" href="mailto:{esc(support_email)}?subject=ClackPaw%20Support">发送支持邮件</a>
                    <a class="btn btn-secondary btn-sm" href="/zh/clackpaw/privacy/">查看咔哒爪隐私政策</a>
                    <a class="btn btn-secondary btn-sm" href="/zh/clackpaw/">返回咔哒爪产品页</a>
                  </div>
                </section>
              </article>
            </div>
            """
        else:
            setup_steps_html = """
            <section style="margin:28px 0;">
              <h2 style="font-size:22px;margin:0 0 12px;">3-Step Keyboard Setup Guide</h2>
              <p style="margin:0 0 16px;color:var(--text-muted);">Enable ClackPaw across every app on your iPhone in under 30 seconds.</p>
              <div class="grid-3">
                <div class="card card-compact">
                  <span class="pill pill-accent" style="width:fit-content;">STEP 1 · ADD KEYBOARD</span>
                  <h3 style="margin:4px 0 0;font-size:16px;">Enable in iOS Settings</h3>
                  <p style="margin:0;color:var(--text-muted);font-size:14px;">Open iPhone <strong>Settings → ClackPaw → Keyboards → Add ClackPaw</strong> (or go to Settings → General → Keyboard → Keyboards → Add New Keyboard → ClackPaw).</p>
                </div>
                <div class="card card-compact">
                  <span class="pill" style="width:fit-content;">STEP 2 · OPTIONAL AUDIO</span>
                  <h3 style="margin:4px 0 0;font-size:16px;">Optional Custom WAV Sounds</h3>
                  <p style="margin:0;color:var(--text-muted);font-size:14px;">Leave <strong>Allow Full Access</strong> OFF to enjoy 100% of typing, pixel cat animations, local suggestions, and system clicks; turn it ON optionally only for locally bundled mechanical / cat purr WAV sounds and haptics (still 100% offline).</p>
                </div>
                <div class="card card-compact">
                  <span class="pill" style="width:fit-content;">STEP 3 · SWITCH &amp; TYPE</span>
                  <h3 style="margin:4px 0 0;font-size:16px;">Tap the Globe Icon</h3>
                  <p style="margin:0;color:var(--text-muted);font-size:14px;">Open Messages, Notes, Mail, or any text field, tap or hold the <strong>Globe icon (🌐)</strong> in the bottom-left corner, and select <strong>ClackPaw</strong>.</p>
                </div>
              </div>
            </section>
            """
            sup_body = f"""
            <div class="container-narrow">
              {bc_s_html}
              <article>
                <header class="article-header">
                  <div class="app-card-head" style="margin-bottom:14px;">
                    <div class="brand-mark" style="width:54px;height:54px;border-radius:14px;font-size:20px;" aria-hidden="true">CP</div>
                    <div>
                      <span class="pill pill-accent">OFFICIAL SUPPORT</span>
                      <h1 style="margin:6px 0 0;font-size:clamp(24px,3.6vw,34px);">ClackPaw Support Center</h1>
                    </div>
                  </div>
                  <p class="hero-lead" style="margin:0;">Creamy retro mechanical-style, 100% offline pixel cat iOS keyboard — <strong>$4.99 / ¥12 one-time purchase, no subscriptions, no ads, zero keystroke logging</strong>. Follow the 3-step setup guide below or email the developer directly.</p>
                </header>

                <section class="summary-box">
                  <div class="summary-box-title">DIRECT DEVELOPER CONTACT</div>
                  <p class="summary-tldr">Official Support Email: <a href="mailto:{esc(support_email)}"><strong>{esc(support_email)}</strong></a></p>
                  <div class="kpi-grid">
                    <div class="kpi-cell">
                      <div class="kpi-label">Pricing</div>
                      <div class="kpi-value">$4.99 / ¥12 One-Time</div>
                    </div>
                    <div class="kpi-cell">
                      <div class="kpi-label">Privacy</div>
                      <div class="kpi-value">100% Offline · Data Not Collected</div>
                    </div>
                    <div class="kpi-cell">
                      <div class="kpi-label">Privacy Policy</div>
                      <div class="kpi-value"><a href="/clackpaw/privacy/">Read Privacy Policy →</a></div>
                    </div>
                  </div>
                </section>

                {setup_steps_html}

                {faq_block}

                <section class="card" style="margin:24px 0;">
                  <h2 style="margin:0;font-size:20px;">Contact &amp; Privacy Policy</h2>
                  <p style="margin:0;color:var(--text-muted);">Need help or have a feature suggestion? Email the independent developer directly and include your iOS version for faster troubleshooting.</p>
                  <div class="hero-actions">
                    <a class="btn btn-primary btn-sm" href="mailto:{esc(support_email)}?subject=ClackPaw%20Support">Email Support</a>
                    <a class="btn btn-secondary btn-sm" href="/clackpaw/privacy/">ClackPaw Privacy Policy</a>
                    <a class="btn btn-secondary btn-sm" href="/clackpaw/">Back to ClackPaw</a>
                  </div>
                </section>
              </article>
            </div>
            """

        sup_ld = {
            "@context": "https://schema.org",
            "@type": "WebPage",
            "name": sup_title,
            "url": domain + f"{prefix}{sup_en_path}",
            "description": sup_desc,
            "inLanguage": "zh-Hans" if is_zh else "en",
        }
        write_text(
            "zh/clackpaw/support/index.html" if is_zh else "clackpaw/support/index.html",
            render_page(
                site=site,
                lang=lang,
                en_path=sup_en_path,
                title=sup_title,
                description=sup_desc,
                body_html=sup_body,
                active_nav="",
                json_ld=[sup_ld, faq_ld, bc_s_ld],
            ),
        )
        sitemap_urls.append(domain + f"{prefix}{sup_en_path}")

        # --- 2. Privacy Policy Page ---
        priv_en_path = "/clackpaw/privacy/"
        bc_p_html, bc_p_ld = breadcrumb_html_and_ld(
            domain,
            [
                ("首页" if is_zh else "Home", f"{prefix}/"),
                (app_name, f"{prefix}{land_en_path}"),
                ("隐私政策" if is_zh else "Privacy Policy", f"{prefix}{priv_en_path}"),
            ],
        )
        priv_title = (
            "咔哒爪（ClackPaw）隐私政策 | PHKA Lab"
            if is_zh
            else "ClackPaw Privacy Policy | PHKA Lab"
        )
        priv_desc = (
            f"咔哒爪（ClackPaw）官方隐私政策：零击键记录、纯本机离线无网络请求、零第三方 SDK（App Store 隐私标签 Data Not Collected），以及可选「允许完全访问」透明说明。生效日期 {effective_date}。"
            if is_zh
            else f"Official Privacy Policy for ClackPaw: zero keystroke logging, 100% offline with no network requests and zero third-party SDKs (App Store Data Not Collected), plus transparent optional Allow Full Access disclosure. Effective {effective_date}."
        )

        if is_zh:
            priv_body = f"""
            <div class="container-narrow">
              {bc_p_html}
              <article>
                <header class="article-header">
                  <span class="pill pill-accent">咔哒爪（ClackPaw）· 隐私政策</span>
                  <h1>咔哒爪（ClackPaw）— 隐私政策</h1>
                  <div class="article-meta">
                    <span>生效日期：{effective_date}</span>
                    <span>开发者：{esc(site['studio_name'])}（{esc(site['founder'])}）</span>
                  </div>
                </header>

                <section class="summary-box">
                  <div class="summary-box-title">核心隐私承诺 · PRIVACY SUMMARY</div>
                  <p class="summary-tldr">咔哒爪（ClackPaw）是一款纯本机离线 iOS 键盘：<strong>零击键记录、不连接互联网、零第三方 SDK</strong>（严格对应 App Store 隐私标签 <code>Data Not Collected</code>）。你的输入内容与个人偏好绝不离开你的 iPhone。</p>
                  <div class="kpi-grid">
                    <div class="kpi-cell"><div class="kpi-label">击键与文本记录</div><div class="kpi-value">零记录 · 不缓存</div></div>
                    <div class="kpi-cell"><div class="kpi-label">App Store 隐私标签</div><div class="kpi-value">Data Not Collected</div></div>
                    <div class="kpi-cell"><div class="kpi-label">生效日期</div><div class="kpi-value mono">{effective_date}</div></div>
                  </div>
                </section>

                <div class="prose">
                  <h2>1. 零击键记录（Zero Keystroke Logging）</h2>
                  <p>咔哒爪（ClackPaw）<strong>绝不记录、不缓存、不分析、不上传</strong>用户的任何击键记录、输入文本、剪贴板内容或个人信息。你在键盘上敲击的每一个字符仅由 iOS 系统直接送入当前应用输入框，咔哒爪不会保存任何历史输入日志。</p>

                  <h2>2. 纯离线运行、无网络请求、零第三方 SDK</h2>
                  <p>咔哒爪的主 App 与键盘扩展均 100% 在本机离线运行，<strong>不连接互联网、不发起任何网络请求</strong>。</p>
                  <ul>
                    <li>不设有任何开发者后台服务器，无账号注册、无云端同步。</li>
                    <li>不集成任何广告网络、数据分析、崩溃遥测或第三方追踪 SDK。</li>
                    <li>严格对应 Apple App Store 隐私标签：<strong>Data Not Collected（不收集任何数据）</strong>。</li>
                  </ul>

                  <h2>3. 可选「允许完全访问（Allow Full Access）」专项说明</h2>
                  <p>iOS 系统会在所有第三方键盘设置中统一显示「允许完全访问」开关，咔哒爪对该开关的设计与边界如下：</p>
                  <ul>
                    <li><strong>默认关闭，不开也能 100% 使用</strong>：该开关默认处于关闭状态；即使保持关闭，你依然可以完整使用打字输入、像素小猫实时动画、本地词典联想、颜文字短语条以及系统自带按键声。</li>
                    <li><strong>可选开启的唯一技术原因</strong>：受 iOS 键盘扩展沙盒机制限制，播放应用内本地打包的自定义机械轴 / 猫呼噜 WAV 音效与精细触感反馈，需要通过该开关访问本地音频与触感资源。</li>
                    <li><strong>开启后依然绝不联网</strong>：<strong>即便你主动开启「允许完全访问」，咔哒爪也绝不发起任何网络请求，绝不读取剪贴板，绝不将任何数据传输离开你的设备</strong>。你随时可以在 iPhone「设置 → 咔哒爪（ClackPaw）→ 键盘」中关闭此开关。</li>
                  </ul>

                  <h2>4. 仅本地存储与彻底清除</h2>
                  <p>你的轴体音效偏好（麻将红轴 / 机械青轴 / 猫呼噜）、音量与外观设置等数据仅保存在当前设备本地（iOS <code>UserDefaults</code>）。卸载咔哒爪应用即可彻底、永久清除全部本地存储数据。</p>

                  <h2>5. 儿童隐私保护</h2>
                  <p>咔哒爪不收集、不存储、不处理任何年龄段用户（包括 13 岁以下儿童）的任何个人数据。</p>

                  <h2>6. 政策更新与有效支持联系方式</h2>
                  <p>若未来因功能或合规要求更新本隐私政策，我们将在本页面同步公布并更新顶部生效日期。如对隐私保护或产品使用有任何疑问，欢迎随时联系开发者支持邮箱：<a href="mailto:{esc(support_email)}">{esc(support_email)}</a>，或访问 <a href="/zh/clackpaw/support/">咔哒爪官方支持中心</a>。</p>
                </div>

                <div class="hero-actions" style="margin-top:28px;">
                  <a class="btn btn-primary btn-sm" href="/zh/clackpaw/support/">前往咔哒爪官方支持中心</a>
                  <a class="btn btn-secondary btn-sm" href="/zh/clackpaw/">返回咔哒爪产品页</a>
                  <a class="btn btn-secondary btn-sm" href="mailto:{esc(support_email)}?subject=ClackPaw%20Privacy">邮件联系开发者</a>
                </div>
              </article>
            </div>
            """
        else:
            priv_body = f"""
            <div class="container-narrow">
              {bc_p_html}
              <article>
                <header class="article-header">
                  <span class="pill pill-accent">CLACKPAW · PRIVACY POLICY</span>
                  <h1>ClackPaw — Privacy Policy</h1>
                  <div class="article-meta">
                    <span>Effective Date: {effective_date}</span>
                    <span>Developer: {esc(site['studio_name'])} ({esc(site['founder'])})</span>
                  </div>
                </header>

                <section class="summary-box">
                  <div class="summary-box-title">PRIVACY AT A GLANCE</div>
                  <p class="summary-tldr">ClackPaw is a 100% offline iOS keyboard built with <strong>zero keystroke logging, zero network requests, and zero third-party SDKs</strong> (App Store Privacy Label: <code>Data Not Collected</code>). Everything you type stays strictly on your iPhone.</p>
                  <div class="kpi-grid">
                    <div class="kpi-cell"><div class="kpi-label">Keystroke Logging</div><div class="kpi-value">Zero Logging · Never Cached</div></div>
                    <div class="kpi-cell"><div class="kpi-label">App Store Privacy Label</div><div class="kpi-value">Data Not Collected</div></div>
                    <div class="kpi-cell"><div class="kpi-label">Effective Date</div><div class="kpi-value mono">{effective_date}</div></div>
                  </div>
                </section>

                <div class="prose">
                  <h2>1. Zero Keystroke Logging</h2>
                  <p>ClackPaw does <strong>not</strong> record, cache, analyze, or upload any keystrokes, typed text, clipboard contents, or personal information. Every character you type is passed directly to iOS and the active text field — ClackPaw never retains or inspects your typing history.</p>

                  <h2>2. 100% Offline · No Network Requests &amp; Zero Third-Party SDKs</h2>
                  <p>Both the ClackPaw host app and the ClackPaw keyboard extension operate 100% offline and <strong>never connect to the internet</strong>.</p>
                  <ul>
                    <li>We operate zero developer servers, require no account registration, and perform no cloud sync.</li>
                    <li>No advertising networks, analytics, telemetry, or third-party tracking SDKs are integrated anywhere in the app or keyboard extension.</li>
                    <li>This corresponds directly to Apple's App Store Privacy Label: <strong>Data Not Collected</strong>.</li>
                  </ul>

                  <h2>3. Optional &ldquo;Allow Full Access&rdquo; Disclosure</h2>
                  <p>iOS displays an &ldquo;Allow Full Access&rdquo; switch for every third-party keyboard. Here is exactly how ClackPaw treats it:</p>
                  <ul>
                    <li><strong>OFF by default — 100% usable without it:</strong> Allow Full Access is turned off by default. Even with it disabled, you can use 100% of core features: typing, pixel cat animations, local dictionary suggestions, the kaomoji phrase bar, and standard iOS key click sounds.</li>
                    <li><strong>Why optional activation exists:</strong> Due to iOS keyboard extension sandbox restrictions, playing locally bundled custom mechanical / cat purr WAV audio files and custom haptic feedback requires Allow Full Access to access local audio and haptic resources.</li>
                    <li><strong>Zero network requests even when enabled:</strong> <strong>Even if you choose to enable Allow Full Access, ClackPaw never initiates any network requests, never reads your clipboard, and never transmits any data off your device.</strong> You can turn it off at any time in iPhone Settings → ClackPaw → Keyboards.</li>
                  </ul>

                  <h2>4. Local-Only Storage &amp; Complete Removal</h2>
                  <p>App preferences — such as your chosen switch sound profile (Mahjong Red / Crisp Blue / Cat Purr) and display settings — are stored strictly locally on your device using standard iOS <code>UserDefaults</code>. Uninstalling ClackPaw permanently and completely removes all local data from your iPhone.</p>

                  <h2>5. Children&rsquo;s Privacy</h2>
                  <p>ClackPaw does not collect, store, or process personal data from users of any age, including children under 13 years of age.</p>

                  <h2>6. Support &amp; Contact</h2>
                  <p>If this Privacy Policy is updated in the future, the revised version and effective date will be published on this page. For privacy inquiries or technical support, contact the developer at <a href="mailto:{esc(support_email)}">{esc(support_email)}</a> or visit the <a href="/clackpaw/support/">ClackPaw Support Center</a>.</p>
                </div>

                <div class="hero-actions" style="margin-top:28px;">
                  <a class="btn btn-primary btn-sm" href="/clackpaw/support/">ClackPaw Support Center</a>
                  <a class="btn btn-secondary btn-sm" href="/clackpaw/">Back to ClackPaw</a>
                  <a class="btn btn-secondary btn-sm" href="mailto:{esc(support_email)}?subject=ClackPaw%20Privacy">Email Developer</a>
                </div>
              </article>
            </div>
            """

        priv_ld = {
            "@context": "https://schema.org",
            "@type": "WebPage",
            "name": priv_title,
            "url": domain + f"{prefix}{priv_en_path}",
            "description": priv_desc,
            "dateModified": effective_date,
            "inLanguage": "zh-Hans" if is_zh else "en",
        }
        write_text(
            "zh/clackpaw/privacy/index.html" if is_zh else "clackpaw/privacy/index.html",
            render_page(
                site=site,
                lang=lang,
                en_path=priv_en_path,
                title=priv_title,
                description=priv_desc,
                body_html=priv_body,
                active_nav="",
                json_ld=[priv_ld, bc_p_ld],
            ),
        )
        sitemap_urls.append(domain + f"{prefix}{priv_en_path}")


def build_tool_pages(site: dict[str, Any], sitemap_urls: list[str]) -> None:
    domain = site["domain"].rstrip("/")

    # 1. Tools Index
    for lang in ("en", "zh"):
        is_zh = lang == "zh"
        prefix = "/zh" if is_zh else ""
        bc_html, bc_ld = breadcrumb_html_and_ld(
            domain, [("首页" if is_zh else "Home", f"{prefix}/"), ("免费工具" if is_zh else "Free Tools", f"{prefix}/tools/")]
        )
        title = "免费实用在线工具 — 10 款零登录本机计算与自查工具 | PHKA Lab" if is_zh else "10 Free Offline-Style Web Tools & Checkers | PHKA Lab"
        desc = (
            "纯前端、免登录、零上传的 10 款免费在线工具，覆盖 PHKA Lab 全部 7 款 iOS 应用：全屋耗材年花费、全年视觉排期、国际节假日 .ics、数码日均成本、照片 EXIF 手机扫描、探索面积、GPX 迷雾预览、CarPlay 驻车自查、跑鞋寿命与机械键音试音器。"
            if is_zh
            else "10 free client-side web tools with zero sign-up and zero uploads covering all 7 PHKA Lab iOS apps: consumables cost, year & holiday .ics planners, device cost & EXIF scanner, fog & GPX previewer, CarPlay checker, running shoe mileage, and mechanical key sound tester."
        )
        body = f"""
        <div class="container">
          {bc_html}
          <section class="hero" style="padding-top:16px;">
            <span class="hero-eyebrow">{'免费工具 · 纯浏览器本机运算 · 7/7 App 全覆盖' if is_zh else 'FREE TOOLS · 100% CLIENT-SIDE · ALL 7 APPS COVERED'}</span>
            <h1>{'10 款免费实用在线工具' if is_zh else '10 Free Interactive Web Tools'}</h1>
            <p class="hero-lead">{'所有计算、EXIF 扫描、GPX 预览、键音试听与 .ics 导出均在你的浏览器本地完成，绝不上传任何个人文件或数据，可独立使用或搭配 PHKA Lab 原生 iOS 工具。' if is_zh else 'Every calculation, EXIF scan, GPX preview, key-sound audition, and .ics export runs locally in your browser with zero server uploads. Pair them with our native iOS apps anytime.'}</p>
            <div class="grid-2" style="margin-top:24px;">
              <article class="card">
                <span class="pill pill-accent" style="align-self:flex-start;">{'换新记 DueSwap 配套' if is_zh else 'DueSwap Companion'}</span>
                <h2 style="margin:0;font-size:20px;">{'全屋耗材年花费 & 下次换新日期计算器' if is_zh else 'Home Consumables Annual Cost & Next Swap Calculator'}</h2>
                <p style="margin:0;color:var(--text-muted);font-size:15px;">{'勾选 16 款常见家用与汽车耗材预设，自由编辑单价、周期与上次换新日，即时算清日均/月均/年化总开销及最近到期提醒日。' if is_zh else 'Pick from 16 home & auto consumable presets, edit prices and swap intervals, and calculate daily, monthly, and annual spend alongside your next swap dates.'}</p>
                <a class="btn btn-primary btn-sm" style="align-self:flex-start;margin-top:auto;" href="{prefix}/tools/home-consumables-cost-calculator/">{'打开耗材计算器 →' if is_zh else 'Open Consumables Calculator →'}</a>
              </article>
              <article class="card">
                <span class="pill pill-accent" style="align-self:flex-start;">{'月览日历 DateMap 配套' if is_zh else 'DateMap Companion'}</span>
                <h2 style="margin:0;font-size:20px;">{'全年视觉月历与重要节点排期规划器' if is_zh else 'Year Visual Schedule & Milestone Planner'}</h2>
                <p style="margin:0;color:var(--text-muted);font-size:15px;">{'添加/编辑考试、项目、假期、纪念日等单日或跨天区间，实时渲染 12 个月色带总览与剩余天数统计，一键导出标准 .ics 导入 iPhone 日历。' if is_zh else 'Add single-day or multi-day milestones (exams, projects, holidays, anniversaries), preview 12-month color strips, and export standard .ics files straight into iPhone Calendar & DateMap.'}</p>
                <a class="btn btn-primary btn-sm" style="align-self:flex-start;margin-top:auto;" href="{prefix}/tools/year-schedule-planner/">{'打开全年排期规划器 →' if is_zh else 'Open Year Schedule Planner →'}</a>
              </article>
              <article class="card">
                <span class="pill pill-accent" style="align-self:flex-start;">{'数码收藏盒 OnceHad 配套' if is_zh else 'OnceHad Companion'}</span>
                <h2 style="margin:0;font-size:20px;">{'手机 / 耳机 / 手表日均持有成本计算器' if is_zh else 'Phone, Earbuds & Watch Cost-Per-Day Calculator'}</h2>
                <p style="margin:0;color:var(--text-muted);font-size:15px;">{'输入设备名称、入手日期、入手价与可选二手残值，即时核算已服役天数、真实日均成本与目标服役期回本进度条。' if is_zh else 'Enter purchase date, price paid, and optional resale value to calculate active days in service, real cost per day, and target-lifespan progress.'}</p>
                <a class="btn btn-primary btn-sm" style="align-self:flex-start;margin-top:auto;" href="{prefix}/tools/device-cost-per-day-calculator/">{'打开日均成本计算器 →' if is_zh else 'Open Cost-Per-Day Calculator →'}</a>
              </article>
              <article class="card">
                <span class="pill pill-accent" style="align-self:flex-start;">{'迷雾图志 MistAtlas 配套' if is_zh else 'MistAtlas Companion'}</span>
                <h2 style="margin:0;font-size:20px;">{'旅行探索面积与城市迷雾覆盖率计算器' if is_zh else 'Travel Exploration Area & Fog Coverage Calculator'}</h2>
                <p style="margin:0;color:var(--text-muted);font-size:15px;">{'选择探索城市并输入步行/骑行公里数与日常活动半径，实时换算已点亮面积（km²）、相当于标准足球场数、城区占比与冒险等级。' if is_zh else 'Pick a reference city and enter walking/cycling distance plus daily radius to compute cleared area (km²), soccer pitches, city coverage, and explorer rank.'}</p>
                <a class="btn btn-primary btn-sm" style="align-self:flex-start;margin-top:auto;" href="{prefix}/tools/travel-exploration-calculator/">{'打开探索面积计算器 →' if is_zh else 'Open Exploration Calculator →'}</a>
              </article>
              <article class="card">
                <span class="pill pill-accent" style="align-self:flex-start;">{'驻车影院 CabinReel 配套' if is_zh else 'CabinReel Companion'}</span>
                <h2 style="margin:0;font-size:20px;">{'CarPlay 驻车视频兼容性与 NAS 协议自查工具' if is_zh else 'CarPlay Parked Video Compatibility & NAS Checklist'}</h2>
                <p style="margin:0;color:var(--text-muted);font-size:15px;">{'选择 iOS 版本、车机/互联盒固件情况与计划播放的自有片源（本地 MP4/MOV、WebDAV、SMB、Emby、M3U），即时获取兼容判定与私有 NAS 接入清单。' if is_zh else 'Select your iOS version, head-unit firmware status, and BYOC media source (Local MP4/MOV, WebDAV, SMB, Emby, M3U) for instant compatibility & NAS setup guidance.'}</p>
                <a class="btn btn-primary btn-sm" style="align-self:flex-start;margin-top:auto;" href="{prefix}/tools/carplay-parked-video-checker/">{'打开驻车视频自查 →' if is_zh else 'Open CarPlay Checker →'}</a>
              </article>
              <article class="card">
                <span class="pill pill-accent" style="align-self:flex-start;">{'步豆 PacePip 配套' if is_zh else 'PacePip Companion'}</span>
                <h2 style="margin:0;font-size:20px;">{'跑鞋里程寿命与退役日期计算器' if is_zh else 'Running Shoe Mileage & Retirement Calculator'}</h2>
                <p style="margin:0;color:var(--text-muted);font-size:15px;">{'支持公里/英里实时切换，按跑鞋类型、周跑量、跑步路面、当前已跑里程与入手价即时算出剩余寿命%、预计退役日期与单公里/英里折旧。' if is_zh else 'Switch between miles and km, choose shoe type, surface, weekly volume, current mileage, and price to compute remaining lifespan %, estimated retirement date, and cost per mile/km.'}</p>
                <a class="btn btn-primary btn-sm" style="align-self:flex-start;margin-top:auto;" href="{prefix}/tools/running-shoe-mileage-calculator/">{'打开跑鞋计算器 →' if is_zh else 'Open Shoe Calculator →'}</a>
              </article>
              <article class="card">
                <span class="pill pill-accent" style="align-self:flex-start;">{'数码收藏盒 OnceHad 配套' if is_zh else 'OnceHad Companion'}</span>
                <h2 style="margin:0;font-size:20px;">{'本地照片 EXIF 历代手机历史扫描器' if is_zh else 'Local Photo EXIF Phone History Scanner'}</h2>
                <p style="margin:0;color:var(--text-muted);font-size:15px;">{'拖拽本地 JPEG/HEIC/TIFF 照片，零上传在浏览器内存中解析 EXIF 机型与拍摄时间，自动生成历代手机时间线。' if is_zh else 'Drop local JPEG, HEIC, or TIFF photos to parse EXIF Make, Model, and DateTimeOriginal right in browser memory with zero uploads.'}</p>
                <a class="btn btn-primary btn-sm" style="align-self:flex-start;margin-top:auto;" href="{prefix}/tools/oncehad-exif-scanner/">{'打开 EXIF 扫描器 →' if is_zh else 'Open EXIF Scanner →'}</a>
              </article>
              <article class="card">
                <span class="pill pill-accent" style="align-self:flex-start;">{'迷雾图志 MistAtlas 配套' if is_zh else 'MistAtlas Companion'}</span>
                <h2 style="margin:0;font-size:20px;">{'本地 GPX / KML 迷雾轨迹预览与面积估算器' if is_zh else 'Local GPX / KML Fog Previewer & Footprint Estimator'}</h2>
                <p style="margin:0;color:var(--text-muted);font-size:15px;">{'零上传解析本地 GPX/KML 轨迹文件，估算点亮面积（km²）、总里程并快速筛查异常 GPS 漂移尖刺点。' if is_zh else 'Parse local GPX/KML tracks directly in your browser to preview cleared fog footprints (km²), Haversine distance, and GPS drift spike counts.'}</p>
                <a class="btn btn-primary btn-sm" style="align-self:flex-start;margin-top:auto;" href="{prefix}/tools/mistatlas-gpx-previewer/">{'打开 GPX 预览器 →' if is_zh else 'Open GPX Previewer →'}</a>
              </article>
              <article class="card">
                <span class="pill pill-accent" style="align-self:flex-start;">{'咔哒爪 ClackPaw 配套' if is_zh else 'ClackPaw Companion'}</span>
                <h2 style="margin:0;font-size:20px;">{'机械键音在线试音器 &amp; 48 MB 内存安全指南' if is_zh else 'Mechanical Key Sound Tester &amp; 48 MB iOS Safety Guide'}</h2>
                <p style="margin:0;color:var(--text-muted);font-size:15px;">{'零外部音频下载，内置 Web Audio 机械轴体试音器，直观体验离线键盘音效与 iOS 48 MB 扩展内存安全机制。' if is_zh else 'Audition tactile mechanical key sounds synthesized locally via Web Audio with zero external audio downloads, plus an interactive 48 MB iOS keyboard RAM safety breakdown.'}</p>
                <a class="btn btn-primary btn-sm" style="align-self:flex-start;margin-top:auto;" href="{prefix}/tools/clackpaw-sound-tester/">{'打开在线试音器 →' if is_zh else 'Open Key Sound Tester →'}</a>
              </article>
              <article class="card">
                <span class="pill pill-accent" style="align-self:flex-start;">{'月览日历 DateMap 配套' if is_zh else 'DateMap Companion'}</span>
                <h2 style="margin:0;font-size:20px;">{'国际节假日与 ISO 周数全年 .ics 日历生成器' if is_zh else 'International Holiday &amp; ISO Week .ics Generator'}</h2>
                <p style="margin:0;color:var(--text-muted);font-size:15px;">{'按国家/地区与年份一键生成法定节假日与 ISO 周数标准 .ics 文件，免订阅直接导入 Apple 日历与月览日历。' if is_zh else 'Build clean, offline-generated .ics calendars for multi-country public holidays and ISO week numbers ready for direct Apple Calendar &amp; DateMap import.'}</p>
                <a class="btn btn-primary btn-sm" style="align-self:flex-start;margin-top:auto;" href="{prefix}/tools/datemap-holiday-ics-gen/">{'打开 .ics 生成器 →' if is_zh else 'Open .ics Generator →'}</a>
              </article>
            </div>
          </section>
        </div>
        """
        html_out = render_page(
            site=site, lang=lang, en_path="/tools/", title=title, description=desc,
            body_html=body, active_nav="tools", json_ld=[bc_ld]
        )
        write_text("zh/tools/index.html" if is_zh else "tools/index.html", html_out)
        sitemap_urls.append(domain + f"{prefix}/tools/")

    # 2. Home Consumables Calculator
    for lang in ("en", "zh"):
        is_zh = lang == "zh"
        prefix = "/zh" if is_zh else ""
        en_path = "/tools/home-consumables-cost-calculator/"
        bc_html, bc_ld = breadcrumb_html_and_ld(
            domain,
            [
                ("首页" if is_zh else "Home", f"{prefix}/"),
                ("免费工具" if is_zh else "Free Tools", f"{prefix}/tools/"),
                ("全屋耗材年花费计算器" if is_zh else "Home Consumables Calculator", f"{prefix}{en_path}"),
            ],
        )
        title = (
            "全屋耗材年花费 & 下次换新日期计算器（免费在线）| PHKA Lab"
            if is_zh
            else "Home Consumables Annual Cost & Next Swap Date Calculator (Free) | PHKA Lab"
        )
        desc = (
            "免费在线计算全屋净水滤芯、牙刷头、空气净化器滤网、猫砂、汽车保养与电池的日均/月均/年化花费及下次换新日期。"
            if is_zh
            else "Free interactive calculator to estimate annual, monthly, and daily costs plus next replacement dates for water filters, toothbrush heads, HEPA filters, car filters, and batteries."
        )
        cur_default_usd = "" if is_zh else " selected"
        cur_default_cny = " selected" if is_zh else ""
        body = f"""
        <div class="container">
          {bc_html}
          <section class="article-header">
            <span class="hero-eyebrow">{'免费工具 · 16 款常用耗材预设' if is_zh else 'FREE CALCULATOR · 16 BUILT-IN PRESETS'}</span>
            <h1>{'全屋耗材年花费 & 下次换新日期计算器' if is_zh else 'Home Consumables Annual Cost & Next Swap Date Calculator'}</h1>
            <p class="hero-lead" style="margin-bottom:0;">{'点击下方预设一键增删耗材，自由修改单价、更换周期（天）与上次换新日期，实时算出全屋隐形维护成本。' if is_zh else 'Toggle household and car consumables below, customize unit cost, replacement interval (days), and last swap date to see your real annual upkeep budget and next due date.'}</p>
          </section>

          <section id="home-consumables-calc" data-lang="{lang}" class="calc-panel">
            <div class="calc-stats">
              <div class="stat-card highlight">
                <div class="stat-label">{'预计年化总花费' if is_zh else 'Estimated Annual Cost'}</div>
                <div class="stat-val" id="hc-annual">—</div>
              </div>
              <div class="stat-card">
                <div class="stat-label">{'月均摊销' if is_zh else 'Monthly Average'}</div>
                <div class="stat-val" id="hc-monthly">—</div>
              </div>
              <div class="stat-card">
                <div class="stat-label">{'日均耗材成本' if is_zh else 'Daily Cost'}</div>
                <div class="stat-val" id="hc-daily">—</div>
              </div>
              <div class="stat-card">
                <div class="stat-label">{'最近一次待换新日' if is_zh else 'Next Earliest Swap'}</div>
                <div class="stat-val mono" style="font-size:20px;" id="hc-next">—</div>
              </div>
            </div>

            <div class="calc-toolbar">
              <strong style="font-size:14px;">{'快捷勾选常见耗材预设：' if is_zh else 'Toggle Common Presets:'}</strong>
              <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
                <label for="hc-currency" style="font-size:13px;color:var(--text-muted);">{'货币：' if is_zh else 'Currency:'}</label>
                <select id="hc-currency" class="calc-input" style="width:auto;">
                  <option value="$"{cur_default_usd}>USD ($)</option>
                  <option value="¥"{cur_default_cny}>CNY (¥)</option>
                  <option value="€">EUR (€)</option>
                  <option value="£">GBP (£)</option>
                </select>
                <button type="button" id="hc-add-row" class="btn btn-secondary btn-sm">{'+ 添加自定义耗材' if is_zh else '+ Add Custom Item'}</button>
                <button type="button" id="hc-copy" class="btn btn-dark btn-sm">{'复制清单摘要' if is_zh else 'Copy Summary'}</button>
              </div>
            </div>

            <div id="hc-presets" class="chip-group"></div>

            <div class="table-wrap" style="margin:0;">
              <table class="calc-table">
                <thead>
                  <tr>
                    <th>{'耗材名称' if is_zh else 'Consumable'}</th>
                    <th>{'单次成本' if is_zh else 'Unit Cost'}</th>
                    <th>{'周期 (天)' if is_zh else 'Cycle (Days)'}</th>
                    <th>{'上次换新日' if is_zh else 'Last Swap'}</th>
                    <th>{'下次预计换新' if is_zh else 'Next Swap'}</th>
                    <th>{'年化花费' if is_zh else 'Annual'}</th>
                    <th>{'操作' if is_zh else 'Action'}</th>
                  </tr>
                </thead>
                <tbody id="hc-tbody"></tbody>
              </table>
            </div>
          </section>

          {app_cta_box(site, "dueswap", lang, ("浏览 35 篇耗材周期指南" if is_zh else "Read 35 Swap Guides", f"{prefix}/guides/"))}
        </div>
        """
        app_ld = {
            "@context": "https://schema.org",
            "@type": "WebApplication",
            "name": title,
            "url": domain + f"{prefix}{en_path}",
            "applicationCategory": "UtilityApplication",
            "operatingSystem": "Any",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        }
        html_out = render_page(
            site=site, lang=lang, en_path=en_path, title=title, description=desc,
            body_html=body, active_nav="tools", json_ld=[app_ld, bc_ld]
        )
        write_text(("zh" if is_zh else "") + "/tools/home-consumables-cost-calculator/index.html" if is_zh else "tools/home-consumables-cost-calculator/index.html", html_out)
        sitemap_urls.append(domain + f"{prefix}{en_path}")

    # 3. Device Cost-Per-Day Calculator
    for lang in ("en", "zh"):
        is_zh = lang == "zh"
        prefix = "/zh" if is_zh else ""
        en_path = "/tools/device-cost-per-day-calculator/"
        bc_html, bc_ld = breadcrumb_html_and_ld(
            domain,
            [
                ("首页" if is_zh else "Home", f"{prefix}/"),
                ("免费工具" if is_zh else "Free Tools", f"{prefix}/tools/"),
                ("数码日均成本计算器" if is_zh else "Device Cost-Per-Day Calculator", f"{prefix}{en_path}"),
            ],
        )
        title = (
            "手机 / 耳机 / 手表日均持有成本计算器（免费在线）| PHKA Lab"
            if is_zh
            else "Phone, Earbuds & Smartwatch Cost-Per-Day Calculator (Free) | PHKA Lab"
        )
        desc = (
            "输入手机、无线耳机或电子手表的入手日期、入手价与可选二手残值，即时算出已服役天数、真实日均持有成本与目标服役回本进度。"
            if is_zh
            else "Calculate the real daily ownership cost of your phone, earbuds, or smartwatch — factoring in purchase date, price paid, resale value, and target lifespan."
        )
        default_name = "iPhone 16 Pro" if not is_zh else "主力手机（如 iPhone 16 Pro）"
        default_price = "6999" if is_zh else "999"
        default_resale = "1800" if is_zh else "250"
        cur_default_usd = "" if is_zh else " selected"
        cur_default_cny = " selected" if is_zh else ""

        presets_html = (
            """
            <button type="button" class="chip-btn" data-device-preset data-name="主力旗舰手机" data-price="6999" data-resale="1800" data-target="1095">旗舰手机 (¥6,999)</button>
            <button type="button" class="chip-btn" data-device-preset data-name="无线降噪耳机" data-price="1499" data-resale="0" data-target="900">无线耳机 (¥1,499)</button>
            <button type="button" class="chip-btn" data-device-preset data-name="智能电子手表" data-price="2999" data-resale="600" data-target="1095">电子手表 (¥2,999)</button>
            """
            if is_zh
            else """
            <button type="button" class="chip-btn" data-device-preset data-name="Flagship Phone" data-price="999" data-resale="250" data-target="1095">Flagship Phone ($999)</button>
            <button type="button" class="chip-btn" data-device-preset data-name="Wireless Earbuds" data-price="249" data-resale="0" data-target="900">Wireless Earbuds ($249)</button>
            <button type="button" class="chip-btn" data-device-preset data-name="Smartwatch" data-price="399" data-resale="80" data-target="1095">Smartwatch ($399)</button>
            """
        )

        body = f"""
        <div class="container">
          {bc_html}
          <section class="article-header">
            <span class="hero-eyebrow">{'免费工具 · 手机 / 耳机 / 电子手表' if is_zh else 'FREE CALCULATOR · PHONES, EARBUDS & WATCHES'}</span>
            <h1>{'手机 / 耳机 / 手表日均持有成本计算器' if is_zh else 'Phone, Earbuds & Smartwatch Cost-Per-Day Calculator'}</h1>
            <p class="hero-lead" style="margin-bottom:0;">{'算清每一件随身数码设备的真实日均持有成本：（实际入手价 − 可选二手残值）÷ 已服役天数。' if is_zh else 'Discover the true daily ownership cost of any phone, pair of earbuds, or smartwatch: (Purchase Price − Optional Resale Value) ÷ Active Service Days.'}</p>
          </section>

          <section id="device-cost-calc" data-lang="{lang}" class="calc-panel">
            <div class="chip-group">{presets_html}</div>

            <div class="form-grid">
              <div class="form-field">
                <label for="dc-name">{'设备名称' if is_zh else 'Device Name'}</label>
                <input id="dc-name" class="calc-input" type="text" value="{esc(default_name)}">
              </div>
              <div class="form-field">
                <label for="dc-currency">{'货币单位' if is_zh else 'Currency'}</label>
                <select id="dc-currency" class="calc-input">
                  <option value="$"{cur_default_usd}>USD ($)</option>
                  <option value="¥"{cur_default_cny}>CNY (¥)</option>
                  <option value="€">EUR (€)</option>
                  <option value="£">GBP (£)</option>
                </select>
              </div>
              <div class="form-field">
                <label for="dc-buy-date">{'入手 / 激活日期' if is_zh else 'Purchase / Activation Date'}</label>
                <input id="dc-buy-date" class="calc-input" type="date">
              </div>
              <div class="form-field">
                <label for="dc-buy-price">{'实际入手价' if is_zh else 'Purchase Price Paid'}</label>
                <input id="dc-buy-price" class="calc-input" type="number" min="0" step="1" value="{default_price}">
              </div>
              <div class="form-field">
                <label for="dc-resale">{'预计/实际二手残值（自留填 0）' if is_zh else 'Optional Resale / Trade-In Value (0 if kept)'}</label>
                <input id="dc-resale" class="calc-input" type="number" min="0" step="1" value="{default_resale}">
              </div>
              <div class="form-field">
                <label for="dc-target-days">{'目标服役天数（如 3 年 = 1095 天）' if is_zh else 'Target Lifespan in Days (e.g., 3 yrs = 1095)'}</label>
                <input id="dc-target-days" class="calc-input" type="number" min="30" step="30" value="1095">
              </div>
            </div>

            <div class="calc-stats">
              <div class="stat-card highlight">
                <div class="stat-label">{'真实日均持有成本' if is_zh else 'Real Cost Per Day'}</div>
                <div class="stat-val" id="dc-out-cpd">—</div>
              </div>
              <div class="stat-card">
                <div class="stat-label">{'折合月均成本' if is_zh else 'Monthly Equivalent'}</div>
                <div class="stat-val" id="dc-out-monthly">—</div>
              </div>
              <div class="stat-card">
                <div class="stat-label">{'已服役天数' if is_zh else 'Active Days'}</div>
                <div class="stat-val" id="dc-out-days">—</div>
              </div>
              <div class="stat-card">
                <div class="stat-label">{'目标服役进度' if is_zh else 'Target Progress'}</div>
                <div class="stat-val" id="dc-out-pct">—</div>
              </div>
            </div>

            <div style="margin-bottom:14px;">
              <div style="font-size:12px;color:var(--text-muted);margin-bottom:6px;">{'20 格服役回本进度条' if is_zh else '20-Segment Target Lifespan Gauge'}</div>
              <div id="dc-gauge" class="gauge-bar">{''.join('<span class="gauge-seg"></span>' for _ in range(20))}</div>
            </div>
            <p id="dc-out-note" style="margin:0;font-size:15px;color:var(--text-muted);"></p>
          </section>

          {app_cta_box(site, "oncehad", lang, ("阅读数码归档指南" if is_zh else "Read Device Archive Guides", f"{prefix}/guides/"))}
        </div>
        """
        app_ld = {
            "@context": "https://schema.org",
            "@type": "WebApplication",
            "name": title,
            "url": domain + f"{prefix}{en_path}",
            "applicationCategory": "UtilityApplication",
            "operatingSystem": "Any",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        }
        html_out = render_page(
            site=site, lang=lang, en_path=en_path, title=title, description=desc,
            body_html=body, active_nav="tools", json_ld=[app_ld, bc_ld]
        )
        write_text("zh/tools/device-cost-per-day-calculator/index.html" if is_zh else "tools/device-cost-per-day-calculator/index.html", html_out)
        sitemap_urls.append(domain + f"{prefix}{en_path}")

    # 4. Year Visual Schedule & Milestone Planner (.ics Export)
    for lang in ("en", "zh"):
        is_zh = lang == "zh"
        prefix = "/zh" if is_zh else ""
        en_path = "/tools/year-schedule-planner/"
        bc_html, bc_ld = breadcrumb_html_and_ld(
            domain,
            [
                ("首页" if is_zh else "Home", f"{prefix}/"),
                ("免费工具" if is_zh else "Free Tools", f"{prefix}/tools/"),
                ("全年视觉月历排期规划器" if is_zh else "Year Visual Schedule Planner", f"{prefix}{en_path}"),
            ],
        )
        title = (
            "全年视觉月历与重要节点排期规划器（支持一键导出 .ics）| PHKA Lab"
            if is_zh
            else "Year Visual Schedule & Milestone Planner (Free .ics Calendar Export) | PHKA Lab"
        )
        desc = (
            "免费纯前端全年视觉月历工具：添加考试、项目里程碑、假期与纪念日单日/跨天区间，实时渲染 12 个月视觉色带、统计剩余天数周数，并一键导出标准 .ics 导入 iPhone 日历与月览日历。"
            if is_zh
            else "Free browser-based 12-month visual schedule planner: add single-day or multi-day exams, sprints, holidays, and milestones, track remaining days/weeks, and export standard .ics files to iPhone Calendar & DateMap."
        )
        body = f"""
        <div class="container">
          {bc_html}
          <section class="article-header">
            <span class="hero-eyebrow">{'免费工具 · 12 个月视觉色带 + 一键导出 .ics' if is_zh else 'FREE PLANNER · 12-MONTH COLOR STRIPS + .ICS EXPORT'}</span>
            <h1>{'全年视觉月历与重要节点排期规划器' if is_zh else 'Year Visual Schedule & Milestone Planner'}</h1>
            <p class="hero-lead" style="margin-bottom:0;">{'把全年的考试备考、项目里程碑、长假拼假与家庭纪念日铺进一张 12 个月视觉色带总览，纯本机运行零上传，排完一键导出标准 .ics 文件直接导入 iPhone 日历与月览日历（DateMap）。' if is_zh else 'Map exams, project sprints, vacations, and anniversaries across a 12-month visual ribbon overview. Runs 100% in your browser and exports standard .ics calendar files straight into Apple Calendar and DateMap.'}</p>
          </section>

          <section id="year-schedule-planner" data-lang="{lang}" class="calc-panel">
            <div class="calc-stats">
              <div class="stat-card highlight">
                <div class="stat-label">{'最近节点距今' if is_zh else 'Next Upcoming In'}</div>
                <div class="stat-val" style="font-size:20px;" id="yp-stat-next">—</div>
              </div>
              <div class="stat-card">
                <div class="stat-label">{'当前视图节点数' if is_zh else 'Total Milestones'}</div>
                <div class="stat-val" id="yp-stat-total">—</div>
              </div>
              <div class="stat-card">
                <div class="stat-label">{'待到来 / 进行中' if is_zh else 'Upcoming / Active'}</div>
                <div class="stat-val" id="yp-stat-upcoming">—</div>
              </div>
              <div class="stat-card">
                <div class="stat-label">{'排期覆盖总天数' if is_zh else 'Scheduled Span'}</div>
                <div class="stat-val" id="yp-stat-days">—</div>
              </div>
            </div>

            <div class="calc-toolbar">
              <div id="yp-filters" class="chip-group" style="margin:0;">
                <button type="button" class="chip-btn active" data-yp-filter="all">{'全部类别' if is_zh else 'All'}</button>
                <button type="button" class="chip-btn" data-yp-filter="exam"><span class="cat-dot cat-exam" style="margin-right:5px;"></span>{'考试/备考' if is_zh else 'Exam'}</button>
                <button type="button" class="chip-btn" data-yp-filter="project"><span class="cat-dot cat-project" style="margin-right:5px;"></span>{'项目/里程碑' if is_zh else 'Project'}</button>
                <button type="button" class="chip-btn" data-yp-filter="holiday"><span class="cat-dot cat-holiday" style="margin-right:5px;"></span>{'假期/出行' if is_zh else 'Holiday'}</button>
                <button type="button" class="chip-btn" data-yp-filter="milestone"><span class="cat-dot cat-milestone" style="margin-right:5px;"></span>{'纪念日/个人' if is_zh else 'Anniversary'}</button>
                <button type="button" class="chip-btn" data-yp-filter="other"><span class="cat-dot cat-other" style="margin-right:5px;"></span>{'其他' if is_zh else 'Other'}</button>
              </div>
              <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
                <label for="yp-year" style="font-size:13px;color:var(--text-muted);">{'年份：' if is_zh else 'Year:'}</label>
                <select id="yp-year" class="calc-input" style="width:auto;">
                  <option value="2026">2026</option>
                  <option value="2027" selected>2027</option>
                  <option value="2028">2028</option>
                </select>
                <button type="button" id="yp-copy" class="btn btn-secondary btn-sm">{'复制文本排期' if is_zh else 'Copy Text'}</button>
                <button type="button" id="yp-export-ics" class="btn btn-primary btn-sm">{'一键导出 .ics 日历' if is_zh else 'Export .ics Calendar'}</button>
              </div>
            </div>

            <div id="yp-grid" class="year-grid" aria-label="{'全年 12 个月视觉色带总览' if is_zh else '12-Month Visual Ribbon Overview'}"></div>

            <form id="yp-form" style="background:var(--bg);border:1px solid var(--border);border-radius:var(--radius-md);padding:16px;margin-bottom:20px;">
              <div class="form-grid" style="margin-bottom:12px;">
                <div class="form-field">
                  <label for="yp-title">{'节点名称' if is_zh else 'Milestone / Event Title'}</label>
                  <input id="yp-title" class="calc-input" type="text" required placeholder="{'例如：考研冲刺 / 五一出行 / 版本发布' if is_zh else 'e.g., PMP Exam / Summer Trip / Launch Week'}">
                </div>
                <div class="form-field">
                  <label for="yp-cat">{'所属类别' if is_zh else 'Category'}</label>
                  <select id="yp-cat" class="calc-input">
                    <option value="exam">{'考试 / 备考' if is_zh else 'Exam / Study'}</option>
                    <option value="project">{'项目 / 里程碑' if is_zh else 'Project / Work'}</option>
                    <option value="holiday">{'假期 / 出行' if is_zh else 'Holiday / Trip'}</option>
                    <option value="milestone">{'纪念日 / 个人' if is_zh else 'Anniversary / Personal'}</option>
                    <option value="other">{'其他' if is_zh else 'Other'}</option>
                  </select>
                </div>
                <div class="form-field">
                  <label for="yp-start">{'开始日期' if is_zh else 'Start Date'}</label>
                  <input id="yp-start" class="calc-input" type="date" required>
                </div>
                <div class="form-field">
                  <label for="yp-end">{'结束日期（单日留同开始日）' if is_zh else 'End Date (same as start for single-day)'}</label>
                  <input id="yp-end" class="calc-input" type="date">
                </div>
              </div>
              <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;">
                <input id="yp-note" class="calc-input" style="flex:1;min-width:220px;" type="text" placeholder="{'可选备注（同步写入 .ics 日历描述）' if is_zh else 'Optional note (included in exported .ics description)'}">
                <button type="submit" id="yp-submit" class="btn btn-dark btn-sm">{'+ 添加节点' if is_zh else '+ Add Milestone'}</button>
                <button type="button" id="yp-cancel-edit" class="btn btn-secondary btn-sm" style="display:none;">{'取消编辑' if is_zh else 'Cancel'}</button>
              </div>
            </form>

            <div class="table-wrap" style="margin:0;">
              <table class="calc-table">
                <thead>
                  <tr>
                    <th>{'节点与备注' if is_zh else 'Milestone & Note'}</th>
                    <th>{'类别' if is_zh else 'Category'}</th>
                    <th>{'日期区间' if is_zh else 'Date Range'}</th>
                    <th>{'剩余天数 / 周数' if is_zh else 'Remaining'}</th>
                    <th>{'操作' if is_zh else 'Actions'}</th>
                  </tr>
                </thead>
                <tbody id="yp-tbody"></tbody>
              </table>
            </div>
          </section>

          {app_cta_box(site, "datemap", lang, ("如何 10 秒导入 .ics 到 iPhone" if is_zh else "How to Import .ics on iPhone", f"{prefix}/guides/datemap/ics-calendar-import-iphone-and-datemap/"))}
        </div>
        """
        app_ld = {
            "@context": "https://schema.org",
            "@type": "WebApplication",
            "name": title,
            "url": domain + f"{prefix}{en_path}",
            "applicationCategory": "ProductivityApplication",
            "operatingSystem": "Any",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        }
        html_out = render_page(
            site=site, lang=lang, en_path=en_path, title=title, description=desc,
            body_html=body, active_nav="tools", json_ld=[app_ld, bc_ld],
            og_image="/assets/img/datemap-01-month.jpg",
        )
        write_text("zh/tools/year-schedule-planner/index.html" if is_zh else "tools/year-schedule-planner/index.html", html_out)
        sitemap_urls.append(domain + f"{prefix}{en_path}")

    # 5. Travel Exploration Area & Fog Coverage Calculator (MistAtlas)
    for lang in ("en", "zh"):
        is_zh = lang == "zh"
        prefix = "/zh" if is_zh else ""
        en_path = "/tools/travel-exploration-calculator/"
        bc_html, bc_ld = breadcrumb_html_and_ld(
            domain,
            [
                ("首页" if is_zh else "Home", f"{prefix}/"),
                ("免费工具" if is_zh else "Free Tools", f"{prefix}/tools/"),
                ("旅行探索面积计算器" if is_zh else "Travel Exploration Calculator", f"{prefix}{en_path}"),
            ],
        )
        title = (
            "旅行探索面积与城市迷雾覆盖率计算器（免费在线）| PHKA Lab"
            if is_zh
            else "Travel Exploration Area & Fog Coverage Calculator (Free) | PHKA Lab"
        )
        desc = (
            "免费在线换算步行、骑行与日常活动半径点亮的地图探索面积（km²）、折合标准足球场数、典型城市城区占比与冒险等级。"
            if is_zh
            else "Free interactive calculator to convert walking/cycling kilometers and daily radius into cleared map area (km²), equivalent soccer pitches, city coverage percentage, and explorer rank."
        )
        city_options = (
            """
            <option value="shanghai" selected>上海内环内 (120 km²)</option>
            <option value="beijing">北京三环内 (159 km²)</option>
            <option value="tokyo">东京 23 区 (627 km²)</option>
            <option value="kyoto">京都主城区 (147 km²)</option>
            <option value="paris">巴黎市区 (105.4 km²)</option>
            <option value="manhattan">纽约曼哈顿 (59.1 km²)</option>
            <option value="london">伦敦内城 (319 km²)</option>
            <option value="sanfrancisco">旧金山 (121.4 km²)</option>
            <option value="custom">自定义城市...</option>
            """
            if is_zh
            else """
            <option value="manhattan" selected>Manhattan, NYC (59.1 km²)</option>
            <option value="paris">Paris City Proper (105.4 km²)</option>
            <option value="sanfrancisco">San Francisco (121.4 km²)</option>
            <option value="tokyo">Tokyo 23 Wards (627 km²)</option>
            <option value="london">Inner London (319 km²)</option>
            <option value="kyoto">Kyoto Urban Core (147 km²)</option>
            <option value="shanghai">Shanghai Inner Ring (120 km²)</option>
            <option value="beijing">Beijing 3rd Ring (159 km²)</option>
            <option value="custom">Custom City...</option>
            """
        )
        default_city_area = "120" if is_zh else "59.1"
        body = f"""
        <div class="container">
          {bc_html}
          <section class="article-header">
            <span class="hero-eyebrow">{'免费工具 · 迷雾点亮面积 & 城市占比' if is_zh else 'FREE CALCULATOR · FOG COVERAGE & AREA MATH'}</span>
            <h1>{'旅行探索面积与城市迷雾覆盖率计算器' if is_zh else 'Travel Exploration Area & Fog Coverage Calculator'}</h1>
            <p class="hero-lead" style="margin-bottom:0;">{'选择一座参照城市，输入你累计探索的新路步行/骑行公里数与日常活动半径，实时算出点亮面积、折合足球场数与冒险探索等级。' if is_zh else 'Pick a reference city and enter your walking/cycling exploration distance plus daily neighborhood radius to calculate cleared area, equivalent soccer pitches, city coverage, and explorer rank.'}</p>
          </section>

          <section id="travel-exploration-calc" data-lang="{lang}" class="calc-panel">
            <div class="form-grid">
              <div class="form-field">
                <label for="te-city">{'参照对比城市' if is_zh else 'Reference City'}</label>
                <select id="te-city" class="calc-input">{city_options}</select>
                <input id="te-custom-city" class="calc-input" type="text" style="display:none;margin-top:8px;" placeholder="{'输入自定义城市名' if is_zh else 'Enter custom city name'}">
              </div>
              <div class="form-field">
                <label for="te-city-area">{'参照城区面积 (km²)' if is_zh else 'Reference City Area (km²)'}</label>
                <input id="te-city-area" class="calc-input" type="number" min="1" step="0.1" value="{default_city_area}">
              </div>
              <div class="form-field">
                <label for="te-walk-km">{'累计步行 / Citywalk / 徒步公里数 (km)' if is_zh else 'Walking / Hiking Distance (km)'}</label>
                <input id="te-walk-km" class="calc-input" type="number" min="0" step="1" value="80">
              </div>
              <div class="form-field">
                <label for="te-bike-km">{'累计骑行 / 慢跑探索公里数 (km)' if is_zh else 'Cycling / Running Exploration (km)'}</label>
                <input id="te-bike-km" class="calc-input" type="number" min="0" step="5" value="120">
              </div>
              <div class="form-field">
                <label for="te-radius-km">{'日常常驻活动半径 (km)' if is_zh else 'Daily Home Neighborhood Radius (km)'}</label>
                <input id="te-radius-km" class="calc-input" type="number" min="0" max="50" step="0.5" value="2.5">
              </div>
              <div class="form-field">
                <label for="te-width-m">{'迷雾点亮可视带宽 (米)' if is_zh else 'Fog Clearing Corridor Width (meters)'}</label>
                <input id="te-width-m" class="calc-input" type="number" min="20" max="200" step="10" value="80">
              </div>
            </div>

            <div class="calc-stats">
              <div class="stat-card highlight">
                <div class="stat-label">{'预计已点亮面积' if is_zh else 'Estimated Cleared Area'}</div>
                <div class="stat-val" id="te-out-km2">—</div>
              </div>
              <div class="stat-card">
                <div class="stat-label">{'相当于标准足球场' if is_zh else 'Standard Soccer Pitches'}</div>
                <div class="stat-val" id="te-out-pitches">—</div>
              </div>
              <div class="stat-card">
                <div class="stat-label">{'参照城区覆盖占比' if is_zh else 'City Core Coverage'}</div>
                <div class="stat-val" id="te-out-cov">—</div>
              </div>
              <div class="stat-card">
                <div class="stat-label">{'冒险探索等级' if is_zh else 'Explorer Rank'}</div>
                <div class="stat-val" style="font-size:17px;" id="te-out-rank">—</div>
              </div>
            </div>

            <div style="margin-bottom:14px;">
              <div style="font-size:12px;color:var(--text-muted);margin-bottom:6px;">{'20 格迷雾探索进度条' if is_zh else '20-Segment Fog Exploration Gauge'}</div>
              <div id="te-gauge" class="gauge-bar">{''.join('<span class="gauge-seg"></span>' for _ in range(20))}</div>
            </div>
            <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;">
              <p id="te-out-note" style="margin:0;font-size:15px;color:var(--text-muted);flex:1;"></p>
              <button type="button" id="te-copy" class="btn btn-dark btn-sm">{'复制探索战绩' if is_zh else 'Copy Stats'}</button>
            </div>
          </section>

          {app_cta_box(site, "mistatlas", lang, ("阅读足迹迷雾探索指南" if is_zh else "Read Fog Exploration Guides", f"{prefix}/guides/"))}
        </div>
        """
        app_ld = {
            "@context": "https://schema.org",
            "@type": "WebApplication",
            "name": title,
            "url": domain + f"{prefix}{en_path}",
            "applicationCategory": "TravelApplication",
            "operatingSystem": "Any",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        }
        html_out = render_page(
            site=site, lang=lang, en_path=en_path, title=title, description=desc,
            body_html=body, active_nav="tools", json_ld=[app_ld, bc_ld],
            og_image="/assets/img/mistatlas-preview.svg",
        )
        write_text("zh/tools/travel-exploration-calculator/index.html" if is_zh else "tools/travel-exploration-calculator/index.html", html_out)
        write_text("zh/tools/travel-fog-calculator/index.html" if is_zh else "tools/travel-fog-calculator/index.html", html_out)
        sitemap_urls.append(domain + f"{prefix}{en_path}")

    # 6. CarPlay Parked Video Compatibility & NAS Checklist (CabinReel)
    for lang in ("en", "zh"):
        is_zh = lang == "zh"
        prefix = "/zh" if is_zh else ""
        en_path = "/tools/carplay-parked-video-checker/"
        bc_html, bc_ld = breadcrumb_html_and_ld(
            domain,
            [
                ("首页" if is_zh else "Home", f"{prefix}/"),
                ("免费工具" if is_zh else "Free Tools", f"{prefix}/tools/"),
                ("CarPlay 驻车视频自查" if is_zh else "CarPlay Video Checker", f"{prefix}{en_path}"),
            ],
        )
        title = (
            "CarPlay 驻车视频兼容性与 NAS 协议自查工具（免费在线）| PHKA Lab"
            if is_zh
            else "CarPlay Parked Video Compatibility & NAS Checklist (Free) | PHKA Lab"
        )
        desc = (
            "免费自查你的 iPhone（iOS 26.4+）与车机/互联盒固件是否支持 Apple 官方 CarPlay 驻车视频协议，并生成本地 MP4/MOV、WebDAV、SMB、Emby、M3U 接入清单。"
            if is_zh
            else "Check whether your iPhone (iOS 26.4+) and car head unit support Apple's official CarPlay parked video protocol, plus get a custom BYOC & private NAS setup checklist."
        )
        body = f"""
        <div class="container">
          {bc_html}
          <section class="article-header">
            <span class="hero-eyebrow">{'免费工具 · iOS 26.4+ 兼容自查 & NAS 清单' if is_zh else 'FREE CHECKER · iOS 26.4+ CARPLAY & NAS CHECKLIST'}</span>
            <h1>{'CarPlay 驻车视频兼容性与 NAS 协议自查工具' if is_zh else 'CarPlay Parked Video Compatibility & NAS Checklist'}</h1>
            <p class="hero-lead" style="margin-bottom:0;">{'选择你的 iOS 版本、车机/互联盒固件情况与计划播放的自有片源类型，实时输出兼容性判定、降级预期提示与私有 NAS 接入准备清单。' if is_zh else 'Select your iOS version, head-unit firmware status, and BYOC media source to get an instant compatibility verdict, audio fallback notice, and private NAS setup checklist.'}</p>
          </section>

          <section id="carplay-video-checker" data-lang="{lang}" class="calc-panel">
            <div class="form-grid" style="grid-template-columns:repeat(auto-fit,minmax(220px,1fr));">
              <div class="form-field">
                <label for="cp-ios">{'1. iPhone 系统版本' if is_zh else '1. iPhone iOS Version'}</label>
                <select id="cp-ios" class="calc-input">
                  <option value="26.4" selected>{'iOS 26.4 或更高版本' if is_zh else 'iOS 26.4 or Later'}</option>
                  <option value="older">{'iOS 18 – 26.3 或更早版本' if is_zh else 'iOS 18 – 26.3 or Earlier'}</option>
                </select>
              </div>
              <div class="form-field">
                <label for="cp-headunit">{'2. 车机 / 互联盒固件情况' if is_zh else '2. Car Head Unit / Adapter Firmware'}</label>
                <select id="cp-headunit" class="calc-input">
                  <option value="mfi-video" selected>{'原厂车机支持 Apple MFi 视频协议' if is_zh else 'Factory Head Unit (MFi Video Supported)'}</option>
                  <option value="adapter-video">{'兼容 CarPlay 互联盒（固件支持 MFi 视频）' if is_zh else 'Compatible CarPlay Adapter (MFi Video)'}</option>
                  <option value="audio-only">{'传统老车机（仅支持音频 CarPlay）' if is_zh else 'Older Audio-Only CarPlay Head Unit'}</option>
                  <option value="unsure">{'不确定车机是否已支持视频协议' if is_zh else 'Unsure About Head-Unit Firmware'}</option>
                </select>
              </div>
              <div class="form-field">
                <label for="cp-source">{'3. 计划播放的自有片源（BYOC）' if is_zh else '3. Planned Own Media Source (BYOC)'}</label>
                <select id="cp-source" class="calc-input">
                  <option value="local" selected>{'iPhone 本地导入视频（MP4 / MOV）' if is_zh else 'iPhone Local Videos (MP4 / MOV)'}</option>
                  <option value="webdav">{'私有 NAS — WebDAV（极空间 / 群晖等）' if is_zh else 'Private NAS — WebDAV (Synology / ZSpace)'}</option>
                  <option value="smb">{'家庭局域网 / NAS — SMB 共享' if is_zh else 'Home LAN / NAS — SMB Share'}</option>
                  <option value="emby">{'自建媒体库 — Emby 服务器' if is_zh else 'Self-Hosted Emby Media Server'}</option>
                  <option value="m3u">{'个人自填 M3U 播放列表' if is_zh else 'Personal User-Supplied M3U Playlist'}</option>
                </select>
              </div>
            </div>

            <div class="calc-stats" style="grid-template-columns:repeat(3,minmax(0,1fr));">
              <div class="stat-card highlight">
                <div class="stat-label">{'兼容性判定' if is_zh else 'Compatibility Verdict'}</div>
                <div class="stat-val" style="font-size:18px;" id="cp-out-status">—</div>
              </div>
              <div class="stat-card">
                <div class="stat-label">{'CarPlay 实际播放模式' if is_zh else 'Expected CarPlay Mode'}</div>
                <div class="stat-val" style="font-size:16px;" id="cp-out-mode">—</div>
              </div>
              <div class="stat-card">
                <div class="stat-label">{'驻车影院所需版本' if is_zh else 'CabinReel Tier'}</div>
                <div class="stat-val" style="font-size:16px;" id="cp-out-tier">—</div>
              </div>
            </div>

            <div class="summary-box" style="margin:0;">
              <div class="summary-box-title">{'实车体验说明与接入准备清单' if is_zh else 'EXPECTED BEHAVIOR & SETUP CHECKLIST'}</div>
              <p id="cp-out-advice" class="summary-tldr" style="margin-bottom:12px;"></p>
              <ul id="cp-out-checklist" style="margin:0;padding-left:20px;"></ul>
            </div>
          </section>

          <section class="card" style="margin:24px 0;">
            <span class="pill pill-accent" style="align-self:flex-start;">{'MIT 开源命令行预检工具 · GitHub' if is_zh else 'MIT OPEN-SOURCE CLI PREFLIGHT · GITHUB'}</span>
            <h2 style="margin:8px 0 6px;font-size:19px;">{esc(OSS_REPOS['cabinreel']['name'])}</h2>
            <p style="margin:0 0 12px;color:var(--text-muted);font-size:15px;">{esc(OSS_REPOS['cabinreel']['zh_desc' if is_zh else 'en_desc'])}</p>
            <a class="btn btn-secondary btn-sm" style="align-self:flex-start;" href="{OSS_REPOS['cabinreel']['url']}" target="_blank" rel="noopener">{'查看 GitHub 开源仓 →' if is_zh else 'View on GitHub →'}</a>
          </section>

          {app_cta_box(site, "cabinreel", lang, ("阅读 CarPlay 驻车与 NAS 指南" if is_zh else "Read CarPlay & NAS Guides", f"{prefix}/guides/"))}
        </div>
        """
        app_ld = {
            "@context": "https://schema.org",
            "@type": "WebApplication",
            "name": title,
            "url": domain + f"{prefix}{en_path}",
            "applicationCategory": "UtilitiesApplication",
            "operatingSystem": "Any",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        }
        html_out = render_page(
            site=site, lang=lang, en_path=en_path, title=title, description=desc,
            body_html=body, active_nav="tools", json_ld=[app_ld, bc_ld],
            og_image="/assets/img/cabinreel-preview.svg",
        )
        write_text("zh/tools/carplay-parked-video-checker/index.html" if is_zh else "tools/carplay-parked-video-checker/index.html", html_out)
        sitemap_urls.append(domain + f"{prefix}{en_path}")

    # 7. Running Shoe Mileage & Retirement Calculator (PacePip Companion)
    for lang in ("en", "zh"):
        is_zh = lang == "zh"
        prefix = "/zh" if is_zh else ""
        en_path = "/tools/running-shoe-mileage-calculator/"
        bc_html, bc_ld = breadcrumb_html_and_ld(
            domain,
            [
                ("首页" if is_zh else "Home", f"{prefix}/"),
                ("免费工具" if is_zh else "Tools", f"{prefix}/tools/"),
                ("跑鞋里程寿命计算器" if is_zh else "Running Shoe Mileage Calculator", f"{prefix}{en_path}"),
            ],
        )
        title = (
            "免费跑鞋里程寿命与退役日期计算器（支持 km / 英里）| PHKA Lab"
            if is_zh
            else "Free Running Shoe Mileage & Retirement Date Calculator (Miles / km) | PHKA Lab"
        )
        desc = (
            "纯浏览器本机运行的跑鞋里程寿命计算器：支持公里/英里切换，按跑鞋类型、周跑量、路面与当前已跑里程即时算出剩余寿命百分比、预计退役日期与单公里折旧。"
            if is_zh
            else "100% client-side running shoe mileage calculator: toggle miles or km, enter shoe type, weekly volume, surface, and current distance to estimate remaining lifespan %, retirement date, and cost per mile/km."
        )
        shoe_faqs = [
            {
                "q": "跑鞋一般跑多少公里或多少英里需要更换？" if is_zh else "How many miles or kilometers do running shoes typically last?",
                "a": "日常缓震慢跑鞋通常在 550–800 km（350–500 英里）左右，600 km 是最常用的提醒基线；轻量速度鞋约 400–550 km，碳板竞速鞋约 250–400 km。" if is_zh else "Daily cushioned trainers typically last 350–500 miles (550–800 km), with 600 km (~375 miles) as a practical checkpoint. Lightweight tempo pairs average 250–350 miles and carbon racers average 150–250 miles.",
            },
            {
                "q": "路面类型为什么会影响跑鞋退役日期？" if is_zh else "Why does running surface affect estimated shoe retirement date?",
                "a": "跑步机与塑胶跑道缓冲较好，可延长约 10–15% 寿命；水泥地与碎石越野路会加速外底磨损与中底压缩约 10–20%。" if is_zh else "Cushioned treadmills and rubber tracks can extend midsole life by 10–15%, whereas concrete sidewalks and rocky trails accelerate outsole and foam wear by 10–20%.",
            },
            {
                "q": "如何在 iPhone 上自动记录每双跑鞋的里程？" if is_zh else "How can I track my running shoe mileage automatically on iPhone?",
                "a": "使用步豆（PacePip）的 600 km 跑鞋耐久副卡即可本机只读 Apple 健康跑步训练自动累加里程，跑满后移入「跑鞋退役纪念墙」并生成一键像素退役战报卡。" if is_zh else "PacePip's 600 km running shoe card reads Apple Health running workouts strictly on-device, supports initial/manual mileage & optional walking distance, and archives finished pairs in the Retired Shoe Hall.",
            },
        ]
        faq_block, faq_ld = faq_html_and_ld(shoe_faqs, "跑鞋里程常见问题" if is_zh else "Running Shoe Mileage FAQ")
        body = f"""
        <div class="container-narrow">
          {bc_html}
          <header class="article-header">
            <span class="pill pill-accent">{'步豆 PacePip 配套 · 纯本地计算' if is_zh else 'PACEPIP COMPANION · 100% CLIENT-SIDE'}</span>
            <h1>{'跑鞋里程寿命与退役日期计算器' if is_zh else 'Running Shoe Mileage & Retirement Calculator'}</h1>
            <p class="hero-lead" style="margin-bottom:0;">{'输入跑鞋类型、周跑量、常见路面、当前已跑里程与入手价，实时算出剩余寿命百分比、预计退役日期与单公里/英里折旧参考（数据纯本机运算不上传）。' if is_zh else 'Pick your shoe type, running surface, weekly volume, current mileage, and optional price to calculate remaining lifespan %, estimated retirement date, and cost per mile or km — 100% in your browser.'}</p>
          </header>

          <section class="card" style="margin-bottom:24px;">
            <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:14px;">
              <div>
                <label for="rs-unit" style="display:block;font-size:13px;font-weight:700;margin-bottom:6px;">{'距离单位' if is_zh else 'Distance Unit'}</label>
                <select id="rs-unit" style="width:100%;padding:10px 12px;border:1px solid var(--border);border-radius:10px;background:var(--bg);font-size:15px;">
                  <option value="km"{' selected' if is_zh else ''}>{'公里 (km)' if is_zh else 'Kilometers (km)'}</option>
                  <option value="mi"{'' if is_zh else ' selected'}>{'英里 (miles)' if is_zh else 'Miles (mi)'}</option>
                </select>
              </div>
              <div>
                <label for="rs-type" style="display:block;font-size:13px;font-weight:700;margin-bottom:6px;">{'跑鞋类型' if is_zh else 'Shoe Category'}</label>
                <select id="rs-type" style="width:100%;padding:10px 12px;border:1px solid var(--border);border-radius:10px;background:var(--bg);font-size:15px;">
                  <option value="650">{'日常缓震慢跑鞋 (~650 km / 400 mi)' if is_zh else 'Daily Cushioned Trainer (~400 mi / 650 km)'}</option>
                  <option value="480">{'轻量化速度训练鞋 (~480 km / 300 mi)' if is_zh else 'Lightweight Tempo Trainer (~300 mi / 480 km)'}</option>
                  <option value="320">{'碳板竞速比赛鞋 (~320 km / 200 mi)' if is_zh else 'Carbon-Plated Racer (~200 mi / 320 km)'}</option>
                  <option value="600">{'越野跑鞋 (~600 km / 375 mi)' if is_zh else 'Trail Running Shoe (~375 mi / 600 km)'}</option>
                </select>
              </div>
              <div>
                <label for="rs-surface" style="display:block;font-size:13px;font-weight:700;margin-bottom:6px;">{'主要跑步路面' if is_zh else 'Primary Surface'}</label>
                <select id="rs-surface" style="width:100%;padding:10px 12px;border:1px solid var(--border);border-radius:10px;background:var(--bg);font-size:15px;">
                  <option value="1.0">{'柏油公路 (1.00x 基线)' if is_zh else 'Asphalt Road (1.00x Baseline)'}</option>
                  <option value="1.12">{'跑步机 / 塑胶跑道 (+12%)' if is_zh else 'Treadmill / Track (+12%)'}</option>
                  <option value="0.90">{'硬质水泥地 (-10%)' if is_zh else 'Concrete Sidewalk (-10%)'}</option>
                  <option value="0.82">{'碎石技术越野路 (-18%)' if is_zh else 'Rocky Technical Trail (-18%)'}</option>
                </select>
              </div>
              <div>
                <label for="rs-weekly" style="display:block;font-size:13px;font-weight:700;margin-bottom:6px;">{'每周跑量' if is_zh else 'Weekly Mileage'}</label>
                <input id="rs-weekly" type="number" min="1" step="1" value="{'25' if is_zh else '20'}" style="width:100%;padding:10px 12px;border:1px solid var(--border);border-radius:10px;background:var(--bg);font-size:15px;">
              </div>
              <div>
                <label for="rs-current" style="display:block;font-size:13px;font-weight:700;margin-bottom:6px;">{'当前已跑里程' if is_zh else 'Current Logged Distance'}</label>
                <input id="rs-current" type="number" min="0" step="1" value="{'180' if is_zh else '120'}" style="width:100%;padding:10px 12px;border:1px solid var(--border);border-radius:10px;background:var(--bg);font-size:15px;">
              </div>
              <div>
                <label for="rs-price" style="display:block;font-size:13px;font-weight:700;margin-bottom:6px;">{'购入价格（可选）' if is_zh else 'Purchase Price (Optional)'}</label>
                <input id="rs-price" type="number" min="0" step="1" value="{'799' if is_zh else '140'}" style="width:100%;padding:10px 12px;border:1px solid var(--border);border-radius:10px;background:var(--bg);font-size:15px;">
              </div>
            </div>

            <div class="kpi-grid" style="margin-top:22px;">
              <div class="kpi-cell"><div class="kpi-label">{'剩余寿命' if is_zh else 'Remaining Lifespan'}</div><div id="rs-out-pct" class="kpi-value mono">--%</div></div>
              <div class="kpi-cell"><div class="kpi-label">{'预计剩余里程' if is_zh else 'Remaining Distance'}</div><div id="rs-out-rem" class="kpi-value mono">--</div></div>
              <div class="kpi-cell"><div class="kpi-label">{'预计退役日期' if is_zh else 'Est. Retirement Date'}</div><div id="rs-out-date" class="kpi-value mono">--</div></div>
              <div class="kpi-cell"><div class="kpi-label">{'预计单程折旧' if is_zh else 'Est. Cost / Distance'}</div><div id="rs-out-cost" class="kpi-value mono">--</div></div>
            </div>
            <div style="margin-top:16px;">
              <div style="height:12px;border-radius:999px;background:var(--surface-alt);overflow:hidden;border:1px solid var(--border);">
                <div id="rs-bar" style="height:100%;width:70%;background:var(--accent);transition:width .2s ease;"></div>
              </div>
              <p id="rs-note" style="margin:10px 0 0;font-size:14px;color:var(--text-muted);"></p>
            </div>
          </section>

          <script>
          (function(){{
            var isZh = {'true' if is_zh else 'false'};
            var elUnit = document.getElementById('rs-unit');
            var elType = document.getElementById('rs-type');
            var elSurf = document.getElementById('rs-surface');
            var elWeek = document.getElementById('rs-weekly');
            var elCurr = document.getElementById('rs-current');
            var elPrice = document.getElementById('rs-price');
            function calc() {{
              var unit = elUnit.value;
              var baseKm = parseFloat(elType.value) || 650;
              var mult = parseFloat(elSurf.value) || 1.0;
              var maxDist = unit === 'mi' ? (baseKm * mult) / 1.60934 : (baseKm * mult);
              var weekly = Math.max(0.5, parseFloat(elWeek.value) || 10);
              var curr = Math.max(0, parseFloat(elCurr.value) || 0);
              var price = Math.max(0, parseFloat(elPrice.value) || 0);
              var rem = Math.max(0, maxDist - curr);
              var pct = Math.max(0, Math.min(100, Math.round((rem / maxDist) * 100)));
              var weeksLeft = rem / weekly;
              var d = new Date(Date.now() + weeksLeft * 7 * 86400000);
              var dateStr = rem <= 0 ? (isZh ? '已达参考上限' : 'Ready to Retire') : d.toISOString().slice(0, 10);
              var unitLabel = unit === 'mi' ? (isZh ? '英里' : 'mi') : 'km';
              var curSym = isZh ? '¥' : '$';
              document.getElementById('rs-out-pct').textContent = pct + '%';
              document.getElementById('rs-out-rem').textContent = Math.round(rem) + ' / ' + Math.round(maxDist) + ' ' + unitLabel;
              document.getElementById('rs-out-date').textContent = dateStr;
              document.getElementById('rs-out-cost').textContent = price > 0 ? (curSym + (price / maxDist).toFixed(2) + ' / ' + unitLabel) : '--';
              var bar = document.getElementById('rs-bar');
              bar.style.width = pct + '%';
              bar.style.background = pct > 35 ? '#2D8A4E' : (pct > 15 ? '#D97706' : '#DC2626');
              document.getElementById('rs-note').textContent = rem <= 0
                ? (isZh ? '当前跑鞋已达到或超过参考里程上限，建议检查中底回弹并考虑收入步豆「跑鞋退役纪念墙」。' : 'This pair has reached its reference mileage ceiling — check midsole rebound and consider archiving it in PacePip\\'s Retired Shoe Hall.')
                : (isZh ? ('按当前周跑量估算还可稳定服役约 ' + weeksLeft.toFixed(1) + ' 周。想自动同步 Apple 健康跑步训练里程？试试步豆 PacePip。') : ('At your current weekly volume, this pair has about ' + weeksLeft.toFixed(1) + ' weeks left. Track mileage automatically on iPhone with PacePip.'));
            }}
            [elUnit, elType, elSurf, elWeek, elCurr, elPrice].forEach(function(el){{ el.addEventListener('input', calc); el.addEventListener('change', calc); }});
            calc();
          }})();
          </script>

          {faq_block}

          {app_cta_box(site, "pacepip", lang, ("阅读跑鞋与计步指南" if is_zh else "Read Shoe & Step Guides", f"{prefix}/guides/"))}
        </div>
        """
        app_ld = {
            "@context": "https://schema.org",
            "@type": "WebApplication",
            "name": title,
            "url": domain + f"{prefix}{en_path}",
            "applicationCategory": "UtilitiesApplication",
            "operatingSystem": "Any",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        }
        html_out = render_page(
            site=site, lang=lang, en_path=en_path, title=title, description=desc,
            body_html=body, active_nav="tools", json_ld=[app_ld, faq_ld, bc_ld],
            og_image="/assets/img/pacepip-04-shoes.jpg",
        )
        write_text("zh/tools/running-shoe-mileage-calculator/index.html" if is_zh else "tools/running-shoe-mileage-calculator/index.html", html_out)
        sitemap_urls.append(domain + f"{prefix}{en_path}")

    # 8-11. 4-Pack Client-Side Zero-Upload Interactive Tools (OnceHad, MistAtlas, ClackPaw, DateMap)
    tools_4_dir = DATA_DIR / "tools_4_pack"
    if tools_4_dir.exists():
        for slug in (
            "oncehad-exif-scanner",
            "mistatlas-gpx-previewer",
            "clackpaw-sound-tester",
            "datemap-holiday-ics-gen",
        ):
            mod_dir = tools_4_dir / slug
            manifest_path = mod_dir / "manifest.json"
            snippet_path = mod_dir / "tool.html"
            if not (manifest_path.exists() and snippet_path.exists()):
                continue
            manifest = load_json(manifest_path)
            raw_snippet = snippet_path.read_text(encoding="utf-8")
            app_key = manifest["app_key"]
            en_path = manifest["en_path"]
            og_img = site["apps"][app_key]["header_image"]
            for lang in ("en", "zh"):
                is_zh = lang == "zh"
                prefix = "/zh" if is_zh else ""
                loc = manifest[lang]
                bc_html, bc_ld = breadcrumb_html_and_ld(
                    domain,
                    [
                        ("首页" if is_zh else "Home", f"{prefix}/"),
                        ("免费工具" if is_zh else "Free Tools", f"{prefix}/tools/"),
                        (loc["short_name"], f"{prefix}{en_path}"),
                    ],
                )
                faq_block, faq_ld = faq_html_and_ld(loc["faqs"], "常见问题" if is_zh else "Frequently Asked Questions")
                snippet_html = raw_snippet.replace('data-lang="en"', f'data-lang="{lang}"', 1)
                oss_snippet = ""
                if app_key in OSS_REPOS:
                    repo = OSS_REPOS[app_key]
                    oss_snippet = f"""
          <section class="card" style="margin:24px 0;">
            <span class="pill pill-accent" style="align-self:flex-start;">{'MIT 开源配套命令行工具 · GitHub' if is_zh else 'MIT OPEN-SOURCE COMPANION CLI · GITHUB'}</span>
            <h2 style="margin:8px 0 6px;font-size:19px;">{esc(repo['name'])}</h2>
            <p style="margin:0 0 12px;color:var(--text-muted);font-size:15px;">{esc(repo['zh_desc' if is_zh else 'en_desc'])}</p>
            <a class="btn btn-secondary btn-sm" style="align-self:flex-start;" href="{repo['url']}" target="_blank" rel="noopener">{'查看 GitHub 开源仓 →' if is_zh else 'View on GitHub →'}</a>
          </section>"""
                body = f"""
        <div class="container">
          {bc_html}
          <section class="article-header">
            <span class="hero-eyebrow">{esc(loc['eyebrow'])}</span>
            <h1>{esc(loc['h1'])}</h1>
            <p class="hero-lead" style="margin-bottom:0;">{esc(loc['lead'])}</p>
          </section>

          {snippet_html}

          {oss_snippet}

          {faq_block}

          {app_cta_box(site, app_key, lang, (loc['cta_guide_label'], loc['cta_guide_url']))}
        </div>
        """
                app_ld = {
                    "@context": "https://schema.org",
                    "@type": "WebApplication",
                    "name": loc["name"],
                    "url": domain + f"{prefix}{en_path}",
                    "applicationCategory": "UtilitiesApplication",
                    "operatingSystem": "Any",
                    "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
                }
                html_out = render_page(
                    site=site, lang=lang, en_path=en_path,
                    title=loc["seo_title"], description=loc["seo_description"],
                    body_html=body, active_nav="tools", json_ld=[app_ld, faq_ld, bc_ld],
                    og_image=og_img,
                )
                rel = f"zh/tools/{slug}/index.html" if is_zh else f"tools/{slug}/index.html"
                write_text(rel, html_out)
                sitemap_urls.append(domain + f"{prefix}{en_path}")


def build_guides_index(
    site: dict[str, Any],
    dueswap_guides: list[dict[str, Any]],
    dueswap_deep_guides: list[dict[str, Any]],
    datemap_guides: list[dict[str, Any]],
    oncehad_guides: list[dict[str, Any]],
    mistatlas_guides: list[dict[str, Any]],
    cabinreel_guides: list[dict[str, Any]],
    pacepip_guides: list[dict[str, Any]],
    clackpaw_guides: list[dict[str, Any]],
    pillar_guides: list[dict[str, Any]],
    sitemap_urls: list[str],
) -> None:
    domain = site["domain"].rstrip("/")
    total_dueswap = len(dueswap_guides) + len(dueswap_deep_guides)
    total = total_dueswap + len(datemap_guides) + len(oncehad_guides) + len(mistatlas_guides) + len(cabinreel_guides) + len(pacepip_guides) + len(clackpaw_guides) + len(pillar_guides)

    for lang in ("en", "zh"):
        is_zh = lang == "zh"
        prefix = "/zh" if is_zh else ""
        bc_html, bc_ld = breadcrumb_html_and_ld(
            domain, [("首页" if is_zh else "Home", f"{prefix}/"), ("指南库" if is_zh else "Guides", f"{prefix}/guides/")]
        )
        title = f"实用指南库（{total} 篇）：耗材周期、月历排期、数码档案、迷雾探索与驻车影院 | PHKA Lab" if is_zh else f"Practical Guides ({total}): Swaps, Calendars, Devices, Fog Maps & CarPlay Video | PHKA Lab"
        desc = (
            f"PHKA Lab 原创实用知识库：{len(dueswap_guides)} 篇耗材指南、{len(datemap_guides)} 篇月历教程、{len(oncehad_guides)} 篇数码档案指南、{len(mistatlas_guides)} 篇迷雾探索指南与 {len(cabinreel_guides)} 篇 CarPlay 驻车影院指南。"
            if is_zh
            else f"Browse {total} zero-fluff reference guides covering {len(dueswap_guides)} swap guides, {len(datemap_guides)} calendar guides, {len(oncehad_guides)} device guides, {len(mistatlas_guides)} fog exploration guides, and {len(cabinreel_guides)} CarPlay video guides."
        )

        cards = []
        for pg in pillar_guides:
            gl = pg[lang]
            cards.append(
                f'<a class="related-card" data-guide-cat="{pg["app_key"]}" href="{prefix}/guides/{pg["slug"]}/">'
                f'<span class="pill pill-accent" style="margin-bottom:6px;display:inline-block;">{esc(gl["badge"])}</span>'
                f'<strong>{esc(gl["title"])}</strong>'
                f'<span>{esc(gl["tldr"][:96])}…</span>'
                f'</a>'
            )
        for g in dueswap_deep_guides:
            gl = g[lang]
            cards.append(
                f'<a class="related-card" data-guide-cat="dueswap" href="{prefix}/guides/dueswap/{g["slug"]}/">'
                f'<span class="pill" style="margin-bottom:6px;display:inline-block;">{esc(site["apps"]["dueswap"][lang]["name"])}</span>'
                f'<strong>{esc(gl["title"])}</strong>'
                f'<span>{esc(gl["tldr"][:90])}…</span>'
                f'</a>'
            )
        for g in dueswap_guides:
            gl = g[lang]
            sc = SCENE_LABELS[g["scene"]][lang]
            cards.append(
                f'<a class="related-card" data-guide-cat="dueswap" href="{prefix}/guides/dueswap/{g["slug"]}/">'
                f'<span class="pill" style="margin-bottom:6px;display:inline-block;">{esc(site["apps"]["dueswap"][lang]["name"])} · {esc(sc)}</span>'
                f'<strong>{esc(gl["title"])}</strong>'
                f'<span>{esc(gl["cycle"])} · {esc(gl["cost"])}</span>'
                f'</a>'
            )
        for g in datemap_guides:
            gl = g[lang]
            cards.append(
                f'<a class="related-card" data-guide-cat="datemap" href="{prefix}/guides/datemap/{g["slug"]}/">'
                f'<span class="pill" style="margin-bottom:6px;display:inline-block;">{esc(site["apps"]["datemap"][lang]["name"])}</span>'
                f'<strong>{esc(gl["title"])}</strong>'
                f'<span>{esc(gl["tldr"][:90])}…</span>'
                f'</a>'
            )
        for g in oncehad_guides:
            gl = g[lang]
            cards.append(
                f'<a class="related-card" data-guide-cat="oncehad" href="{prefix}/guides/oncehad/{g["slug"]}/">'
                f'<span class="pill" style="margin-bottom:6px;display:inline-block;">{esc(site["apps"]["oncehad"][lang]["name"])}</span>'
                f'<strong>{esc(gl["title"])}</strong>'
                f'<span>{esc(gl["tldr"][:90])}…</span>'
                f'</a>'
            )
        for g in mistatlas_guides:
            gl = g[lang]
            cards.append(
                f'<a class="related-card" data-guide-cat="mistatlas" href="{prefix}/guides/mistatlas/{g["slug"]}/">'
                f'<span class="pill" style="margin-bottom:6px;display:inline-block;">{esc(site["apps"]["mistatlas"][lang]["name"])}</span>'
                f'<strong>{esc(gl["title"])}</strong>'
                f'<span>{esc(gl["tldr"][:90])}…</span>'
                f'</a>'
            )
        for g in cabinreel_guides:
            gl = g[lang]
            cards.append(
                f'<a class="related-card" data-guide-cat="cabinreel" href="{prefix}/guides/cabinreel/{g["slug"]}/">'
                f'<span class="pill" style="margin-bottom:6px;display:inline-block;">{esc(site["apps"]["cabinreel"][lang]["name"])}</span>'
                f'<strong>{esc(gl["title"])}</strong>'
                f'<span>{esc(gl["tldr"][:90])}…</span>'
                f'</a>'
            )
        for g in pacepip_guides:
            gl = g[lang]
            cards.append(
                f'<a class="related-card" data-guide-cat="pacepip" href="{prefix}/guides/pacepip/{g["slug"]}/">'
                f'<span class="pill" style="margin-bottom:6px;display:inline-block;">{esc(site["apps"]["pacepip"][lang]["name"])}</span>'
                f'<strong>{esc(gl["title"])}</strong>'
                f'<span>{esc(gl["tldr"][:90])}…</span>'
                f'</a>'
            )
        for g in clackpaw_guides:
            gl = g[lang]
            cards.append(
                f'<a class="related-card" data-guide-cat="clackpaw" href="{prefix}/guides/clackpaw/{g["slug"]}/">'
                f'<span class="pill" style="margin-bottom:6px;display:inline-block;">{esc(site["apps"]["clackpaw"][lang]["name"])}</span>'
                f'<strong>{esc(gl["title"])}</strong>'
                f'<span>{esc(gl["tldr"][:90])}…</span>'
                f'</a>'
            )

        body = f"""
        <div class="container">
          {bc_html}
          <section class="article-header">
            <span class="hero-eyebrow">{f'PHKA LAB 知识库 · 共 {total} 篇双语指南' if is_zh else f'PHKA LAB KNOWLEDGE HUB · {total} GUIDES'}</span>
            <h1>{'全屋耗材、月历排期、数码归档、迷雾探索与驻车影院指南库' if is_zh else 'Reference Guides: Swaps, Calendars, Devices, Exploration & CarPlay'}</h1>
            <p class="hero-lead" style="margin-bottom:0;">{'每篇指南顶部直给核心结论、周期参数与避坑清单，零水文、即查即用。' if is_zh else 'Every guide opens with a crisp quick-answer summary box, reference specs, and practical FAQs — zero filler.'}</p>
          </section>

          <div class="filter-bar" role="tablist">
            <button type="button" class="filter-tab active" data-filter="all">{f'全部 ({total})' if is_zh else f'All ({total})'}</button>
            <button type="button" class="filter-tab" data-filter="dueswap">{f'耗材换新 ({total_dueswap})' if is_zh else f'DueSwap ({total_dueswap})'}</button>
            <button type="button" class="filter-tab" data-filter="datemap">{f'月历排期 ({len(datemap_guides)})' if is_zh else f'DateMap ({len(datemap_guides)})'}</button>
            <button type="button" class="filter-tab" data-filter="oncehad">{f'数码档案 ({len(oncehad_guides)})' if is_zh else f'OnceHad ({len(oncehad_guides)})'}</button>
            <button type="button" class="filter-tab" data-filter="mistatlas">{f'迷雾探索 ({len(mistatlas_guides)})' if is_zh else f'MistAtlas ({len(mistatlas_guides)})'}</button>
            <button type="button" class="filter-tab" data-filter="cabinreel">{f'驻车影院 ({len(cabinreel_guides)})' if is_zh else f'CabinReel ({len(cabinreel_guides)})'}</button>
            <button type="button" class="filter-tab" data-filter="pacepip">{f'步豆计步 ({len(pacepip_guides)})' if is_zh else f'PacePip ({len(pacepip_guides)})'}</button>
            <button type="button" class="filter-tab" data-filter="clackpaw">{f'咔哒爪键盘 ({len(clackpaw_guides)})' if is_zh else f'ClackPaw ({len(clackpaw_guides)})'}</button>
          </div>

          <div class="guide-list-grid">{"".join(cards)}</div>
        </div>
        """
        html_out = render_page(
            site=site, lang=lang, en_path="/guides/", title=title, description=desc,
            body_html=body, active_nav="guides", json_ld=[bc_ld]
        )
        write_text("zh/guides/index.html" if is_zh else "guides/index.html", html_out)
        sitemap_urls.append(domain + f"{prefix}/guides/")


def pick_related(guides: list[dict[str, Any]], current_idx: int, key_field: str, count: int = 4) -> list[dict[str, Any]]:
    cur = guides[current_idx]
    same = [g for i, g in enumerate(guides) if i != current_idx and g.get(key_field) == cur.get(key_field)]
    others = [g for i, g in enumerate(guides) if i != current_idx and g.get(key_field) != cur.get(key_field)]
    ordered = same + others
    return ordered[:count]


def build_dueswap_guides(site: dict[str, Any], guides: list[dict[str, Any]], sitemap_urls: list[str]) -> None:
    domain = site["domain"].rstrip("/")
    lastmod = site["lastmod"]

    for idx, g in enumerate(guides):
        related = pick_related(guides, idx, "scene", 4)
        for lang in ("en", "zh"):
            is_zh = lang == "zh"
            prefix = "/zh" if is_zh else ""
            loc = g[lang]
            scene_label = SCENE_LABELS[g["scene"]][lang]
            en_path = f"/guides/dueswap/{g['slug']}/"
            bc_html, bc_ld = breadcrumb_html_and_ld(
                domain,
                [
                    ("首页" if is_zh else "Home", f"{prefix}/"),
                    ("指南库" if is_zh else "Guides", f"{prefix}/guides/"),
                    (loc["name"], f"{prefix}{en_path}"),
                ],
            )
            faq_block, faq_ld = faq_html_and_ld(loc["faqs"], "常见问题" if is_zh else "Frequently Asked Questions")

            signs_li = "".join(f"<li>{esc(s)}</li>" for s in loc["signs"])
            specs_rows = "".join(f"<tr><th>{esc(k)}</th><td>{esc(v)}</td></tr>" for k, v in loc["specs"])
            tips_li = "".join(f"<li>{esc(t)}</li>" for t in loc["buying_tips"])
            rel_cards = "".join(
                f'<a class="related-card" href="{prefix}/guides/dueswap/{r["slug"]}/">'
                f'<strong>{esc(r[lang]["name"])}</strong>'
                f'<span>{esc(r[lang]["cycle"])} · {esc(r[lang]["cost"])}</span>'
                f'</a>'
                for r in related
            )

            body = f"""
            <div class="container-narrow">
              {bc_html}
              <article>
                <header class="article-header">
                  <span class="pill pill-accent">{esc(site['apps']['dueswap'][lang]['name'])} · {esc(scene_label)}</span>
                  <h1>{esc(loc['title'])}</h1>
                  <div class="article-meta">
                    <span>{'更新日期：' if is_zh else 'Updated: '}{lastmod}</span>
                    <span>{'适用：家庭 / 个人日常维护' if is_zh else 'Scope: Home & Daily Maintenance'}</span>
                  </div>
                </header>

                <section class="summary-box" aria-label="{'核心结论摘要' if is_zh else 'Quick Answer Summary'}">
                  <div class="summary-box-title">{'核心结论摘要 · QUICK ANSWER' if is_zh else 'QUICK ANSWER SUMMARY'}</div>
                  <p class="summary-tldr">{esc(loc['tldr'])}</p>
                  <div class="kpi-grid">
                    <div class="kpi-cell">
                      <div class="kpi-label">{'推荐参考周期' if is_zh else 'Recommended Cycle'}</div>
                      <div class="kpi-value">{esc(loc['cycle'])}</div>
                    </div>
                    <div class="kpi-cell">
                      <div class="kpi-label">{'典型更换成本' if is_zh else 'Typical Cost Range'}</div>
                      <div class="kpi-value">{esc(loc['cost'])}</div>
                    </div>
                    <div class="kpi-cell">
                      <div class="kpi-label">{'所属场景' if is_zh else 'Home Scene'}</div>
                      <div class="kpi-value">{esc(scene_label)}</div>
                    </div>
                  </div>
                </section>

                <div class="prose">
                  <h2>{'判断该换新的 3 个典型迹象' if is_zh else '3 Clear Signs It Is Time to Replace'}</h2>
                  <ul>{signs_li}</ul>

                  <h2>{'结构化参考参数表' if is_zh else 'Quick Reference Specifications'}</h2>
                  <div class="table-wrap">
                    <table class="spec-table"><tbody>{specs_rows}</tbody></table>
                  </div>

                  <h2>{'选购与型号记录要点' if is_zh else 'Buying & Model-Tracking Tips'}</h2>
                  <ul>{tips_li}</ul>
                </div>

                {faq_block}

                {app_cta_box(site, "dueswap", lang, ("试算全屋耗材年花费" if is_zh else "Calculate Annual Cost", f"{prefix}/tools/home-consumables-cost-calculator/"))}

                <section>
                  <h2>{'同场景相关耗材指南' if is_zh else 'Related Consumable Guides'}</h2>
                  <div class="related-grid">{rel_cards}</div>
                </section>
              </article>
            </div>
            """

            art_ld = {
                "@context": "https://schema.org",
                "@type": "Article",
                "headline": loc["title"],
                "description": loc["description"],
                "datePublished": lastmod,
                "dateModified": lastmod,
                "inLanguage": "zh-Hans" if is_zh else "en",
                "author": {"@type": "Organization", "name": site["studio_name"]},
                "publisher": {"@type": "Organization", "name": site["studio_name"]},
                "mainEntityOfPage": domain + f"{prefix}{en_path}",
            }
            html_out = render_page(
                site=site, lang=lang, en_path=en_path,
                title=f"{loc['title']} | PHKA Lab", description=loc["description"],
                body_html=body, active_nav="guides", json_ld=[art_ld, faq_ld, bc_ld]
            )
            rel = f"zh/guides/dueswap/{g['slug']}/index.html" if is_zh else f"guides/dueswap/{g['slug']}/index.html"
            write_text(rel, html_out)
            sitemap_urls.append(domain + f"{prefix}{en_path}")


def build_editorial_guides(
    site: dict[str, Any],
    app_key: str,
    guides: list[dict[str, Any]],
    sitemap_urls: list[str],
) -> None:
    domain = site["domain"].rstrip("/")
    lastmod = site["lastmod"]

    for idx, g in enumerate(guides):
        related = pick_related(guides, idx, "category", 4)
        for lang in ("en", "zh"):
            is_zh = lang == "zh"
            prefix = "/zh" if is_zh else ""
            loc = g[lang]
            en_path = f"/guides/{app_key}/{g['slug']}/"
            bc_html, bc_ld = breadcrumb_html_and_ld(
                domain,
                [
                    ("首页" if is_zh else "Home", f"{prefix}/"),
                    ("指南库" if is_zh else "Guides", f"{prefix}/guides/"),
                    (loc["title"][:28], f"{prefix}{en_path}"),
                ],
            )
            faq_block, faq_ld = faq_html_and_ld(loc["faqs"], "常见问题" if is_zh else "Frequently Asked Questions")

            kpi_cells = "".join(
                f'<div class="kpi-cell"><div class="kpi-label">{esc(k["label"])}</div><div class="kpi-value">{esc(k["value"])}</div></div>'
                for k in loc["kpis"]
            )

            sec_blocks = []
            for sec in loc["sections"]:
                sec_blocks.append(f'<h2>{esc(sec["h2"])}</h2>')
                if "p" in sec:
                    sec_blocks.append(f'<p>{esc(sec["p"])}</p>')
                if "bullets" in sec:
                    sec_blocks.append("<ul>" + "".join(f"<li>{esc(b)}</li>" for b in sec["bullets"]) + "</ul>")
                if "table" in sec:
                    th = "".join(f"<th>{esc(h)}</th>" for h in sec["table"]["headers"])
                    trs = "".join(
                        "<tr>" + "".join(f"<td>{esc(c)}</td>" for c in row) + "</tr>"
                        for row in sec["table"]["rows"]
                    )
                    sec_blocks.append(f'<div class="table-wrap"><table class="spec-table"><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>')

            rel_cards = "".join(
                f'<a class="related-card" href="{prefix}/guides/{app_key}/{r["slug"]}/">'
                f'<strong>{esc(r[lang]["title"])}</strong>'
                f'<span>{esc(r[lang]["tldr"][:88])}…</span>'
                f'</a>'
                for r in related
            )

            extra_cta = None
            if app_key == "oncehad":
                extra_cta = (
                    "打开日均成本计算器" if is_zh else "Open Cost-Per-Day Calculator",
                    f"{prefix}/tools/device-cost-per-day-calculator/",
                )
            elif app_key == "datemap":
                extra_cta = (
                    "打开全年视觉排期规划器" if is_zh else "Open Year Schedule Planner",
                    f"{prefix}/tools/year-schedule-planner/",
                )
            elif app_key == "mistatlas":
                extra_cta = (
                    "打开旅行探索面积计算器" if is_zh else "Open Exploration Calculator",
                    f"{prefix}/tools/travel-exploration-calculator/",
                )
            elif app_key == "cabinreel":
                extra_cta = (
                    "打开 CarPlay 驻车视频自查" if is_zh else "Open CarPlay Video Checker",
                    f"{prefix}/tools/carplay-parked-video-checker/",
                )
            elif app_key == "pacepip":
                extra_cta = (
                    "打开跑鞋里程寿命计算器" if is_zh else "Open Shoe Mileage Calculator",
                    f"{prefix}/tools/running-shoe-mileage-calculator/",
                )
            elif app_key == "clackpaw":
                extra_cta = (
                    "打开机械键音在线试音器" if is_zh else "Open Mechanical Key Sound Tester",
                    f"{prefix}/tools/clackpaw-sound-tester/",
                )
            elif app_key == "dueswap":
                extra_cta = (
                    "打开耗材年花费计算器" if is_zh else "Open Consumables Calculator",
                    f"{prefix}/tools/home-consumables-cost-calculator/",
                )

            body = f"""
            <div class="container-narrow">
              {bc_html}
              <article>
                <header class="article-header">
                  <span class="pill pill-accent">{esc(site['apps'][app_key][lang]['name'])}</span>
                  <h1>{esc(loc['title'])}</h1>
                  <div class="article-meta">
                    <span>{'更新日期：' if is_zh else 'Updated: '}{lastmod}</span>
                    <span>PHKA Lab</span>
                  </div>
                </header>

                <section class="summary-box">
                  <div class="summary-box-title">{'核心结论摘要 · QUICK ANSWER' if is_zh else 'QUICK ANSWER SUMMARY'}</div>
                  <p class="summary-tldr">{esc(loc['tldr'])}</p>
                  <div class="kpi-grid">{kpi_cells}</div>
                </section>

                <div class="prose">
                  {"".join(sec_blocks)}
                </div>

                {faq_block}

                {app_cta_box(site, app_key, lang, extra_cta)}

                <section>
                  <h2>{'相关延伸指南' if is_zh else 'Related Guides'}</h2>
                  <div class="related-grid">{rel_cards}</div>
                </section>
              </article>
            </div>
            """

            art_ld = {
                "@context": "https://schema.org",
                "@type": "Article",
                "headline": loc["title"],
                "description": loc["description"],
                "datePublished": lastmod,
                "dateModified": lastmod,
                "inLanguage": "zh-Hans" if is_zh else "en",
                "author": {"@type": "Organization", "name": site["studio_name"]},
                "publisher": {"@type": "Organization", "name": site["studio_name"]},
                "mainEntityOfPage": domain + f"{prefix}{en_path}",
            }
            html_out = render_page(
                site=site, lang=lang, en_path=en_path,
                title=f"{loc['title']} | PHKA Lab", description=loc["description"],
                body_html=body, active_nav="guides", json_ld=[art_ld, faq_ld, bc_ld],
                og_image=site["apps"][app_key]["header_image"],
            )
            rel = f"zh/guides/{app_key}/{g['slug']}/index.html" if is_zh else f"guides/{app_key}/{g['slug']}/index.html"
            write_text(rel, html_out)
            sitemap_urls.append(domain + f"{prefix}{en_path}")


def build_pillar_guides(
    site: dict[str, Any],
    pillar_guides: list[dict[str, Any]],
    dueswap_guides: list[dict[str, Any]],
    datemap_guides: list[dict[str, Any]],
    oncehad_guides: list[dict[str, Any]],
    mistatlas_guides: list[dict[str, Any]],
    cabinreel_guides: list[dict[str, Any]],
    pacepip_guides: list[dict[str, Any]],
    clackpaw_guides: list[dict[str, Any]],
    sitemap_urls: list[str],
) -> None:
    domain = site["domain"].rstrip("/")
    lastmod = site["lastmod"]
    guides_by_app = {
        "dueswap": dueswap_guides,
        "datemap": datemap_guides,
        "oncehad": oncehad_guides,
        "mistatlas": mistatlas_guides,
        "cabinreel": cabinreel_guides,
        "pacepip": pacepip_guides,
        "clackpaw": clackpaw_guides,
    }
    tool_labels = {
        "dueswap": ("打开全屋耗材年花费计算器", "Open Home Consumables Calculator"),
        "datemap": ("打开全年视觉排期规划器", "Open Year Schedule Planner"),
        "oncehad": ("打开日均成本计算器", "Open Cost-Per-Day Calculator"),
        "mistatlas": ("打开旅行探索面积计算器", "Open Exploration Calculator"),
        "cabinreel": ("打开 CarPlay 驻车视频自查", "Open CarPlay Video Checker"),
        "pacepip": ("打开跑鞋里程寿命计算器", "Open Shoe Mileage Calculator"),
        "clackpaw": ("浏览全部免费在线工具", "Browse All Free Web Tools"),
    }

    for pg in pillar_guides:
        app_key = pg["app_key"]
        related = guides_by_app.get(app_key, [])[:4]
        for lang in ("en", "zh"):
            is_zh = lang == "zh"
            prefix = "/zh" if is_zh else ""
            loc = pg[lang]
            en_path = f"/guides/{pg['slug']}/"
            bc_html, bc_ld = breadcrumb_html_and_ld(
                domain,
                [
                    ("首页" if is_zh else "Home", f"{prefix}/"),
                    ("指南库" if is_zh else "Guides", f"{prefix}/guides/"),
                    (loc["title"][:30], f"{prefix}{en_path}"),
                ],
            )
            faq_block, faq_ld = faq_html_and_ld(loc["faqs"], "常见问题" if is_zh else "Frequently Asked Questions")

            kpi_cells = "".join(
                f'<div class="kpi-cell"><div class="kpi-label">{esc(k["label"])}</div><div class="kpi-value">{esc(k["value"])}</div></div>'
                for k in loc["kpis"]
            )

            sec_blocks = []
            for sec in loc["sections"]:
                sec_blocks.append(f'<h2>{esc(sec["h2"])}</h2>')
                if "p" in sec:
                    sec_blocks.append(f'<p>{esc(sec["p"])}</p>')
                if "bullets" in sec:
                    sec_blocks.append("<ul>" + "".join(f"<li>{esc(b)}</li>" for b in sec["bullets"]) + "</ul>")
                if "table" in sec:
                    th = "".join(f"<th>{esc(h)}</th>" for h in sec["table"]["headers"])
                    trs = "".join(
                        "<tr>" + "".join(f"<td>{esc(c)}</td>" for c in row) + "</tr>"
                        for row in sec["table"]["rows"]
                    )
                    sec_blocks.append(f'<div class="table-wrap"><table class="spec-table"><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>')

            rel_cards = "".join(
                f'<a class="related-card" href="{prefix}/guides/{app_key}/{r["slug"]}/">'
                f'<strong>{esc(r[lang]["title"])}</strong>'
                f'<span>{esc(r[lang]["tldr"][:88])}…</span>'
                f'</a>'
                for r in related
            )

            zh_t, en_t = tool_labels[app_key]
            extra_cta = (zh_t if is_zh else en_t, f"{prefix}{pg['tool_path']}")

            related_sec_html = ""
            if rel_cards:
                related_sec_html = f"""
                <section>
                  <h2>{'相关专题指南' if is_zh else 'Related Deep-Dive Guides'}</h2>
                  <div class="related-grid">{rel_cards}</div>
                </section>"""

            body = f"""
            <div class="container-narrow">
              {bc_html}
              <article>
                <header class="article-header">
                  <span class="pill pill-accent">{esc(loc['badge'])}</span>
                  <h1>{esc(loc['title'])}</h1>
                  <div class="article-meta">
                    <span>{'更新日期：' if is_zh else 'Updated: '}{lastmod}</span>
                    <span>PHKA Lab</span>
                  </div>
                </header>

                <section class="summary-box">
                  <div class="summary-box-title">{'核心结论摘要 · CITATION-READY TL;DR' if is_zh else 'CITATION-READY TL;DR SUMMARY'}</div>
                  <p class="summary-tldr">{esc(loc['tldr'])}</p>
                  <div class="kpi-grid">{kpi_cells}</div>
                </section>

                <div class="prose">
                  {"".join(sec_blocks)}
                </div>

                {faq_block}

                {app_cta_box(site, app_key, lang, extra_cta)}
                {related_sec_html}
              </article>
            </div>
            """

            art_ld = {
                "@context": "https://schema.org",
                "@type": "Article",
                "headline": loc["title"],
                "description": loc["description"],
                "datePublished": lastmod,
                "dateModified": lastmod,
                "inLanguage": "zh-Hans" if is_zh else "en",
                "author": {"@type": "Organization", "name": site["studio_name"]},
                "publisher": {"@type": "Organization", "name": site["studio_name"]},
                "mainEntityOfPage": domain + f"{prefix}{en_path}",
            }
            html_out = render_page(
                site=site,
                lang=lang,
                en_path=en_path,
                title=f"{loc['title']} | PHKA Lab",
                description=loc["description"],
                body_html=body,
                active_nav="guides",
                json_ld=[art_ld, faq_ld, bc_ld],
                og_image=site["apps"][app_key]["header_image"],
            )
            rel = f"zh/guides/{pg['slug']}/index.html" if is_zh else f"guides/{pg['slug']}/index.html"
            write_text(rel, html_out)
            sitemap_urls.append(domain + f"{prefix}{en_path}")


def render_eu_page(
    *,
    site: dict[str, Any],
    eu_lang: str,
    ui: dict[str, str],
    en_path: str,
    cur_route: str,
    title: str,
    description: str,
    body_html: str,
    active_nav: str,
    json_ld: list[dict[str, Any]],
    og_image: str = "/assets/img/dueswap-header.jpg",
    is_localized_guide: bool = False,
) -> str:
    domain = site["domain"].rstrip("/")
    canonical = domain + cur_route
    en_route, zh_route = route_pair(en_path)
    en_url = domain + en_route
    zh_url = domain + zh_route
    og_locale_map = {"de": "de_DE", "fr": "fr_FR", "es": "es_ES"}
    og_locale = og_locale_map.get(eu_lang, "en_US")
    html_lang = ui.get("html_lang", eu_lang)

    if is_localized_guide:
        hreflang_block = (
            f'  <link rel="alternate" hreflang="{eu_lang}" href="{esc(canonical)}">\n'
            f'  <link rel="alternate" hreflang="en" href="{esc(domain + "/guides/")}">\n'
            f'  <link rel="alternate" hreflang="zh-Hans" href="{esc(domain + "/zh/guides/")}">\n'
            f'  <link rel="alternate" hreflang="x-default" href="{esc(domain + "/guides/")}">'
        )
        lang_links = (
            f'<a class="lang-switch" href="/guides/">EN</a>'
            f'<a class="lang-switch" href="/zh/guides/" style="margin-left:4px;">中文</a>'
            f'<a class="lang-switch" href="/de/guides/" style="margin-left:4px;">DE</a>'
            f'<a class="lang-switch" href="/fr/guides/" style="margin-left:4px;">FR</a>'
            f'<a class="lang-switch" href="/es/guides/" style="margin-left:4px;">ES</a>'
        )
    else:
        eu_alts = [
            f'  <link rel="alternate" hreflang="en" href="{esc(en_url)}">',
            f'  <link rel="alternate" hreflang="zh-Hans" href="{esc(zh_url)}">',
        ]
        sw = [
            f'<a class="lang-switch" href="{en_route}">EN</a>',
            f'<a class="lang-switch" href="{zh_route}" style="margin-left:4px;">中文</a>',
        ]
        for code in ("de", "fr", "es"):
            r = f"/{code}/" if en_route == "/" else f"/{code}{en_route}"
            eu_alts.append(f'  <link rel="alternate" hreflang="{code}" href="{esc(domain + r)}">')
            cls = "lang-switch active" if code == eu_lang else "lang-switch"
            sw.append(f'<a class="{cls}" href="{r}" style="margin-left:4px;">{code.upper()}</a>')
        eu_alts.append(f'  <link rel="alternate" hreflang="x-default" href="{esc(en_url)}">')
        hreflang_block = "\n".join(eu_alts)
        lang_links = "".join(sw)

    nav_items = [
        ("home", f"/{eu_lang}/", ui["nav_home"]),
        ("dueswap", f"/{eu_lang}/dueswap/", "DueSwap"),
        ("datemap", f"/{eu_lang}/datemap/", "DateMap"),
        ("oncehad", f"/{eu_lang}/oncehad/", "OnceHad"),
        ("mistatlas", f"/{eu_lang}/mistatlas/", "MistAtlas"),
        ("cabinreel", f"/{eu_lang}/cabinreel/", "CabinReel"),
        ("guides", f"/{eu_lang}/guides/", ui["nav_guides"]),
    ]
    nav_html = "".join(
        f'<a href="{href}" class="{"active" if key == active_nav else ""}">{esc(label)}</a>'
        for key, href, label in nav_items
    )

    return f"""<!DOCTYPE html>
<html lang="{esc(html_lang)}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}">
  <link rel="canonical" href="{esc(canonical)}">
{hreflang_block}
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="{esc(site['studio_name'])}">
  <meta property="og:locale" content="{og_locale}">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(description)}">
  <meta property="og:url" content="{esc(canonical)}">
  <meta property="og:image" content="{esc(domain + og_image)}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{esc(title)}">
  <meta name="twitter:description" content="{esc(description)}">
  <meta name="twitter:image" content="{esc(domain + og_image)}">
  <link rel="icon" type="image/png" href="/assets/img/icon-dueswap.png?v=20261231">
  <link rel="stylesheet" href="/assets/css/style.css?v=20261231">
  {json_ld_script(json_ld)}
</head>
<body>
  <header class="site-header">
    <div class="container header-inner">
      <a class="brand" href="/{eu_lang}/">
        <span class="brand-mark">P</span>
        <span>PHKA Lab</span>
      </a>
      <button type="button" class="nav-toggle" aria-expanded="false" aria-label="Menu">Menu</button>
      <nav class="nav-links" aria-label="Main navigation">
        {nav_html}
        {lang_links}
      </nav>
    </div>
  </header>

  <main>
    {body_html}
  </main>

  <footer class="site-footer">
    <div class="container">
      <div class="footer-grid">
        <div class="footer-col">
          <a class="brand" href="/{eu_lang}/">
            <span class="brand-mark">P</span>
            <span>PHKA Lab</span>
          </a>
          <p style="margin:12px 0 0;max-width:340px;">{esc(ui['footer_privacy_summary'])}</p>
        </div>
        <div class="footer-col">
          <h4>{esc(ui['nav_apps'])}</h4>
          <ul>
            <li><a href="/{eu_lang}/dueswap/">DueSwap</a> · <a href="/{eu_lang}/dueswap/support/">{esc(ui['nav_support'])}</a> / <a href="/{eu_lang}/dueswap/privacy/">{esc(ui['nav_privacy'])}</a></li>
            <li><a href="/{eu_lang}/datemap/">DateMap</a> · <a href="/{eu_lang}/datemap/support/">{esc(ui['nav_support'])}</a> / <a href="/{eu_lang}/datemap/privacy/">{esc(ui['nav_privacy'])}</a></li>
            <li><a href="/{eu_lang}/oncehad/">OnceHad</a> · <a href="/{eu_lang}/oncehad/support/">{esc(ui['nav_support'])}</a> / <a href="/{eu_lang}/oncehad/privacy/">{esc(ui['nav_privacy'])}</a></li>
            <li><a href="/{eu_lang}/mistatlas/">MistAtlas</a> · <a href="/{eu_lang}/mistatlas/support/">{esc(ui['nav_support'])}</a> / <a href="/{eu_lang}/mistatlas/privacy/">{esc(ui['nav_privacy'])}</a></li>
            <li><a href="/{eu_lang}/cabinreel/">CabinReel</a> · <a href="/{eu_lang}/cabinreel/support/">{esc(ui['nav_support'])}</a> / <a href="/{eu_lang}/cabinreel/privacy/">{esc(ui['nav_privacy'])}</a></li>
            <li><a href="/{eu_lang}/pacepip/">PacePip</a> · <a href="/{eu_lang}/pacepip/support/">{esc(ui['nav_support'])}</a> / <a href="/{eu_lang}/pacepip/privacy/">{esc(ui['nav_privacy'])}</a></li>
            <li><a href="/{eu_lang}/clackpaw/">ClackPaw</a> · <a href="/{eu_lang}/clackpaw/support/">{esc(ui['nav_support'])}</a> / <a href="/{eu_lang}/clackpaw/privacy/">{esc(ui['nav_privacy'])}</a></li>
          </ul>
        </div>
        <div class="footer-col">
          <h4>{esc(ui['nav_guides'])}</h4>
          <ul>
            <li><a href="/{eu_lang}/guides/">{esc(ui['cta_all_guides'])}</a></li>
            <li><a href="/tools/">10 Free Web Tools (EN)</a></li>
            <li><a href="{OSS_REPOS['hub']['url']}" target="_blank" rel="noopener">GitHub Open-Source Utilities</a></li>
          </ul>
        </div>
        <div class="footer-col">
          <h4>Languages</h4>
          <ul>
            <li><a href="/">English (EN)</a> · <a href="/zh/">中文 (ZH)</a></li>
            <li><a href="/de/">Deutsch (DE)</a> · <a href="/fr/">Français (FR)</a> · <a href="/es/">Español (ES)</a></li>
            <li><a href="/llms.txt">llms.txt</a> · <a href="/sitemap.xml">sitemap.xml</a></li>
            <li><a href="mailto:{esc(ui['footer_support_email'])}">{esc(ui['footer_support_email'])}</a></li>
          </ul>
        </div>
      </div>
      <div class="footer-bottom">
        <span>{esc(ui['footer_rights'])}</span>
        <a href="/">English</a>
      </div>
    </div>
  </footer>
  <script src="/assets/js/tools.js" defer></script>
</body>
</html>
"""


def build_eu_i18n_pages(site: dict[str, Any], i18n_data: dict[str, Any], sitemap_urls: list[str]) -> None:
    domain = site["domain"].rstrip("/")
    lastmod = site["lastmod"]
    app_order = ("dueswap", "datemap", "oncehad", "mistatlas", "cabinreel", "pacepip", "clackpaw")

    for eu_lang in ("de", "fr", "es"):
        pack = i18n_data[eu_lang]
        ui = pack["ui"]
        home = pack["home"]
        apps_loc = pack["apps"]
        guides = pack["guides"]

        # 1. Home page /{eu_lang}/
        badges_html = "".join(f'<span class="pill">{esc(b)}</span>' for b in home["trust_badges"])
        app_cards = []
        for idx, app_key in enumerate(app_order):
            app_meta = site["apps"][app_key]
            al = apps_loc[app_key]["landing"]
            gauge = gauge_bar_html([17, 14, 19, 12, 15, 16, 18][idx], ["green", "amber", "green", "amber", "green", "green", "green"][idx])
            store_btn = (
                f'<a class="btn btn-primary btn-sm" href="{app_meta["app_store_url"]}" target="_blank" rel="noopener">{esc(ui["cta_app_store"])}</a>'
                if app_meta.get("app_store_url")
                else f'<a class="btn btn-primary btn-sm" href="/{eu_lang}/{app_key}/">{esc(ui["cta_learn_more"])}</a>'
            )
            app_cards.append(f"""
            <article class="card">
              <div class="app-card-head">
                <img class="app-icon" src="{app_meta['icon']}" alt="{esc(site['apps'][app_key]['en']['name'])} icon" width="58" height="58">
                <div>
                  <h3 class="app-name">{esc(site['apps'][app_key]['en']['name'])}</h3>
                  <p class="app-tagline">{esc(al['tagline'])}</p>
                </div>
              </div>
              {gauge}
              <p style="margin:0;color:var(--text-muted);font-size:15px;">{esc(al['short_desc'])}</p>
              <div class="hero-actions" style="margin-top:auto;padding-top:6px;">
                {store_btn}
                <a class="btn btn-secondary btn-sm" href="/{eu_lang}/{app_key}/">{esc(ui['cta_learn_more'])}</a>
              </div>
            </article>
            """)

        featured_guides_html = "".join(
            f'<a class="related-card" href="/{eu_lang}/guides/{g["slug"]}/">'
            f'<span class="pill" style="margin-bottom:6px;display:inline-block;">{esc(site["apps"][g["app"]]["en"]["name"])}</span>'
            f'<strong>{esc(g["h1"])}</strong>'
            f'<span>{esc(g["meta_desc"][:100])}…</span></a>'
            for g in guides[:7]
        )

        home_body = f"""
        <section class="hero">
          <div class="container">
            <span class="hero-eyebrow">PHKA LAB · {esc(ui['lang_name'].upper())}</span>
            <h1>{esc(home['hero_h1'])}</h1>
            <p class="hero-lead">{esc(home['hero_sub'])}</p>
            <div class="pill-list" style="margin-bottom:20px;">{badges_html}</div>
            <div class="hero-actions">
              <a class="btn btn-primary" href="#apps">{esc(ui['nav_apps'])}</a>
              <a class="btn btn-secondary" href="/{eu_lang}/guides/">{esc(ui['cta_all_guides'])} ({len(guides)})</a>
              <a class="btn btn-secondary" href="/tools/">10 Free Web Tools</a>
            </div>
          </div>
        </section>

        <section id="apps" class="section">
          <div class="container">
            <div class="section-head">
              <h2>{esc(ui['nav_apps'])}</h2>
            </div>
            <div class="grid-2">{"".join(app_cards)}</div>
          </div>
        </section>

        <section class="section">
          <div class="container">
            <div class="section-head">
              <h2>{esc(ui['section_related_guides'])}</h2>
              <a class="btn btn-secondary btn-sm" href="/{eu_lang}/guides/">{esc(ui['cta_all_guides'])} →</a>
            </div>
            <div class="related-grid">{featured_guides_html}</div>
          </div>
        </section>
        """
        home_ld = [
            {
                "@context": "https://schema.org",
                "@type": "Organization",
                "name": site["studio_name"],
                "url": domain + f"/{eu_lang}/",
                "email": site["contact_email"],
                "sameAs": [OSS_REPOS["hub"]["url"]],
            },
            {
                "@context": "https://schema.org",
                "@type": "WebSite",
                "name": site["studio_name"],
                "url": domain + f"/{eu_lang}/",
                "inLanguage": ui["html_lang"],
            },
        ]
        write_text(
            f"{eu_lang}/index.html",
            render_eu_page(
                site=site, eu_lang=eu_lang, ui=ui, en_path="/", cur_route=f"/{eu_lang}/",
                title=home["title"], description=home["meta_desc"], body_html=home_body,
                active_nav="home", json_ld=home_ld,
            ),
        )
        sitemap_urls.append(domain + f"/{eu_lang}/")

        # 2. Guides Index /{eu_lang}/guides/
        bc_html, bc_ld = breadcrumb_html_and_ld(
            domain, [(ui["nav_home"], f"/{eu_lang}/"), (ui["nav_guides"], f"/{eu_lang}/guides/")]
        )
        all_g_cards = "".join(
            f'<a class="related-card" href="/{eu_lang}/guides/{g["slug"]}/">'
            f'<span class="pill" style="margin-bottom:6px;display:inline-block;">{esc(site["apps"][g["app"]]["en"]["name"])}</span>'
            f'<strong>{esc(g["h1"])}</strong>'
            f'<span>{esc(g["meta_desc"][:110])}…</span></a>'
            for g in guides
        )
        g_idx_body = f"""
        <div class="container">
          {bc_html}
          <section class="article-header">
            <span class="hero-eyebrow">PHKA LAB · {esc(ui['lang_name'].upper())} · {len(guides)} GUIDES</span>
            <h1>{esc(ui['nav_guides'])} — PHKA Lab</h1>
            <p class="hero-lead" style="margin-bottom:0;">{esc(home['meta_desc'])}</p>
          </section>
          <div class="guide-list-grid">{all_g_cards}</div>
        </div>
        """
        write_text(
            f"{eu_lang}/guides/index.html",
            render_eu_page(
                site=site, eu_lang=eu_lang, ui=ui, en_path="/guides/", cur_route=f"/{eu_lang}/guides/",
                title=f"{ui['nav_guides']} ({ui['lang_name']}) | PHKA Lab", description=home["meta_desc"],
                body_html=g_idx_body, active_nav="guides", json_ld=[bc_ld],
            ),
        )
        sitemap_urls.append(domain + f"/{eu_lang}/guides/")

        # 3. 7 Apps: Landing, Privacy, Support (21 pages per language)
        for app_key in app_order:
            app_meta = site["apps"][app_key]
            app_name = app_meta["en"]["name"]
            al = apps_loc[app_key]["landing"]
            ap = apps_loc[app_key]["privacy"]
            asup = apps_loc[app_key]["support"]
            app_guides = [g for g in guides if g["app"] == app_key]

            # 3a. Landing
            bc_html, bc_ld = breadcrumb_html_and_ld(
                domain, [(ui["nav_home"], f"/{eu_lang}/"), (app_name, f"/{eu_lang}/{app_key}/")]
            )
            faq_block, faq_ld = faq_html_and_ld(al["faqs"], ui["section_faq"])
            hl_li = "".join(f"<li>{esc(h)}</li>" for h in al["highlights"])
            store_btn = (
                f'<a class="btn btn-primary" href="{app_meta["app_store_url"]}" target="_blank" rel="noopener">{esc(ui["cta_app_store"])}</a>'
                if app_meta.get("app_store_url")
                else ""
            )
            rel_g_html = "".join(
                f'<a class="related-card" href="/{eu_lang}/guides/{g["slug"]}/"><strong>{esc(g["h1"])}</strong><span>{esc(g["meta_desc"][:95])}…</span></a>'
                for g in app_guides
            )
            land_body = f"""
            <div class="container">
              {bc_html}
              <section class="hero" style="padding-top:20px;">
                <div class="app-card-head" style="margin-bottom:18px;">
                  <img class="app-icon app-icon-lg" src="{app_meta['icon']}" alt="{esc(app_name)} icon" width="76" height="76">
                  <div>
                    <span class="hero-eyebrow" style="margin-bottom:6px;">iOS · {esc(ui['badge_local_first'])}</span>
                    <h1 style="margin:0;">{esc(al['h1'])}</h1>
                  </div>
                </div>
                <p class="hero-lead">{esc(al['hero_desc'])}</p>
                <p style="font-size:14px;color:var(--text-light);margin:-12px 0 24px;">{esc(al['version_note'])}</p>
                <div class="hero-actions">
                  {store_btn}
                  <a class="btn btn-secondary btn-sm" href="/{eu_lang}/{app_key}/support/">{esc(ui['nav_support'])}</a>
                  <a class="btn btn-secondary btn-sm" href="/{eu_lang}/{app_key}/privacy/">{esc(ui['nav_privacy'])}</a>
                </div>
              </section>
              <section class="section">
                <div class="section-head"><h2>{esc(ui['section_highlights'])}</h2></div>
                <div class="card prose"><ul style="margin:0;">{hl_li}</ul></div>
              </section>
              <section class="section">{faq_block}</section>
              <section class="section">
                <div class="section-head"><h2>{esc(ui['section_related_guides'])}</h2></div>
                <div class="related-grid">{rel_g_html}</div>
              </section>
            </div>
            """
            app_cat = "UtilitiesApplication"
            if app_key == "mistatlas":
                app_cat = "TravelApplication"
            elif app_key == "cabinreel":
                app_cat = "EntertainmentApplication"
            elif app_key == "pacepip":
                app_cat = "HealthAndFitnessApplication"
            soft_ld: dict[str, Any] = {
                "@context": "https://schema.org",
                "@type": "SoftwareApplication",
                "name": app_name,
                "softwareVersion": app_meta.get("software_version", "1.0"),
                "operatingSystem": "iOS, iPadOS" if app_key == "dueswap" else "iOS",
                "applicationCategory": app_cat,
                "inLanguage": ui["html_lang"],
                "url": domain + f"/{eu_lang}/{app_key}/",
                "description": al["short_desc"],
                "author": {"@type": "Organization", "name": site["studio_name"]},
            }
            if app_meta.get("app_store_url"):
                soft_ld["downloadUrl"] = app_meta["app_store_url"]
            write_text(
                f"{eu_lang}/{app_key}/index.html",
                render_eu_page(
                    site=site, eu_lang=eu_lang, ui=ui, en_path=f"/{app_key}/", cur_route=f"/{eu_lang}/{app_key}/",
                    title=al["title"], description=al["meta_desc"], body_html=land_body,
                    active_nav=app_key, json_ld=[soft_ld, faq_ld, bc_ld], og_image=app_meta["header_image"],
                ),
            )
            sitemap_urls.append(domain + f"/{eu_lang}/{app_key}/")

            # 3b. Privacy
            bc_html, bc_ld = breadcrumb_html_and_ld(
                domain,
                [(ui["nav_home"], f"/{eu_lang}/"), (app_name, f"/{eu_lang}/{app_key}/"), (ui["nav_privacy"], f"/{eu_lang}/{app_key}/privacy/")],
            )
            pts_li = "".join(f"<li>{esc(pt)}</li>" for pt in ap["points"])
            priv_body = f"""
            <div class="container-narrow">
              {bc_html}
              <article class="prose">
                <span class="hero-eyebrow">{esc(ui['section_privacy'])}</span>
                <h1>{esc(ap['h1'])}</h1>
                <p class="hero-lead">{esc(ap['summary'])}</p>
                <div class="card" style="margin:18px 0;">
                  <p style="margin:0 0 8px;"><strong>{esc(ap['data_not_collected_badge'])}</strong></p>
                  <p style="margin:0;color:var(--text-muted);font-size:15px;">{esc(ap['permissions_note'])}</p>
                </div>
                <ul>{pts_li}</ul>
                <p>{esc(ui['footer_contact_label'])} <a href="mailto:{esc(ap['contact_email'])}">{esc(ap['contact_email'])}</a></p>
              </article>
            </div>
            """
            write_text(
                f"{eu_lang}/{app_key}/privacy/index.html",
                render_eu_page(
                    site=site, eu_lang=eu_lang, ui=ui, en_path=f"/{app_key}/privacy/", cur_route=f"/{eu_lang}/{app_key}/privacy/",
                    title=ap["title"], description=ap["meta_desc"], body_html=priv_body,
                    active_nav=app_key, json_ld=[bc_ld], og_image=app_meta["header_image"],
                ),
            )
            sitemap_urls.append(domain + f"/{eu_lang}/{app_key}/privacy/")

            # 3c. Support
            bc_html, bc_ld = breadcrumb_html_and_ld(
                domain,
                [(ui["nav_home"], f"/{eu_lang}/"), (app_name, f"/{eu_lang}/{app_key}/"), (ui["nav_support"], f"/{eu_lang}/{app_key}/support/")],
            )
            sup_faq_block, sup_faq_ld = faq_html_and_ld(asup["faqs"], ui["section_faq"])
            tips_li = "".join(f"<li>{esc(t)}</li>" for t in asup["troubleshooting_tips"])
            sup_body = f"""
            <div class="container-narrow">
              {bc_html}
              <article class="prose">
                <span class="hero-eyebrow">{esc(ui['section_support'])}</span>
                <h1>{esc(asup['h1'])}</h1>
                <p class="hero-lead">{esc(asup['intro'])}</p>
                <div class="card" style="margin:18px 0;">
                  <ul style="margin:0;">{tips_li}</ul>
                </div>
                {sup_faq_block}
                <div class="card" style="margin-top:24px;">
                  <p style="margin:0;">{esc(asup['response_note'])} · <a href="mailto:{esc(asup['contact_email'])}">{esc(asup['contact_email'])}</a></p>
                </div>
              </article>
            </div>
            """
            write_text(
                f"{eu_lang}/{app_key}/support/index.html",
                render_eu_page(
                    site=site, eu_lang=eu_lang, ui=ui, en_path=f"/{app_key}/support/", cur_route=f"/{eu_lang}/{app_key}/support/",
                    title=asup["title"], description=asup["meta_desc"], body_html=sup_body,
                    active_nav=app_key, json_ld=[sup_faq_ld, bc_ld], og_image=app_meta["header_image"],
                ),
            )
            sitemap_urls.append(domain + f"/{eu_lang}/{app_key}/support/")

        # 4. 21 Native Guides /{eu_lang}/guides/{slug}/
        for g in guides:
            app_key = g["app"]
            app_meta = site["apps"][app_key]
            app_name = app_meta["en"]["name"]
            cur_route = f"/{eu_lang}/guides/{g['slug']}/"
            bc_html, bc_ld = breadcrumb_html_and_ld(
                domain,
                [(ui["nav_home"], f"/{eu_lang}/"), (ui["nav_guides"], f"/{eu_lang}/guides/"), (g["h1"][:34], cur_route)],
            )
            faq_block, faq_ld = faq_html_and_ld(g["faqs"], ui["section_faq"])
            sec_blocks = []
            for sec in g["sections"]:
                sec_blocks.append(f'<h2>{esc(sec["heading"])}</h2>')
                if sec.get("body"):
                    sec_blocks.append(f'<p>{esc(sec["body"])}</p>')
                if sec.get("bullets"):
                    sec_blocks.append("<ul>" + "".join(f"<li>{esc(b)}</li>" for b in sec["bullets"]) + "</ul>")
            cta = g["cta"]
            peers = [p for p in guides if p["app"] == app_key and p["slug"] != g["slug"]]
            peer_cards = "".join(
                f'<a class="related-card" href="/{eu_lang}/guides/{p["slug"]}/"><strong>{esc(p["h1"])}</strong><span>{esc(p["meta_desc"][:90])}…</span></a>'
                for p in peers
            )
            g_body = f"""
            <div class="container-narrow">
              {bc_html}
              <article>
                <header class="article-header">
                  <span class="pill pill-accent">{esc(app_name)}</span>
                  <h1>{esc(g['h1'])}</h1>
                  <div class="article-meta"><span>{lastmod}</span><span>PHKA Lab · {esc(ui['lang_name'])}</span></div>
                </header>
                <div class="prose">
                  <p class="hero-lead">{esc(g['intro'])}</p>
                  {"".join(sec_blocks)}
                </div>
                {faq_block}
                <section class="card" style="margin:28px 0;">
                  <h2 style="margin:0 0 8px;font-size:20px;">{esc(cta['heading'])}</h2>
                  <p style="margin:0 0 14px;color:var(--text-muted);">{esc(cta['body'])}</p>
                  <div class="hero-actions" style="margin:0;">
                    <a class="btn btn-primary btn-sm" href="/{eu_lang}/{app_key}/">{esc(cta['button_label'])}</a>
                    <a class="btn btn-secondary btn-sm" href="/{eu_lang}/guides/">{esc(ui['cta_all_guides'])}</a>
                  </div>
                </section>
                <section>
                  <h2>{esc(ui['section_related_guides'])}</h2>
                  <div class="related-grid">{peer_cards}</div>
                </section>
              </article>
            </div>
            """
            art_ld = {
                "@context": "https://schema.org",
                "@type": "Article",
                "headline": g["h1"],
                "description": g["meta_desc"],
                "datePublished": lastmod,
                "dateModified": lastmod,
                "inLanguage": ui["html_lang"],
                "author": {"@type": "Organization", "name": site["studio_name"]},
                "publisher": {"@type": "Organization", "name": site["studio_name"]},
                "mainEntityOfPage": domain + cur_route,
            }
            write_text(
                f"{eu_lang}/guides/{g['slug']}/index.html",
                render_eu_page(
                    site=site, eu_lang=eu_lang, ui=ui, en_path="/guides/", cur_route=cur_route,
                    title=g["title"], description=g["meta_desc"], body_html=g_body,
                    active_nav="guides", json_ld=[art_ld, faq_ld, bc_ld], og_image=app_meta["header_image"],
                    is_localized_guide=True,
                ),
            )
            sitemap_urls.append(domain + cur_route)


def build_infra_files(
    site: dict[str, Any],
    dueswap_guides: list[dict[str, Any]],
    dueswap_deep_guides: list[dict[str, Any]],
    datemap_guides: list[dict[str, Any]],
    oncehad_guides: list[dict[str, Any]],
    mistatlas_guides: list[dict[str, Any]],
    cabinreel_guides: list[dict[str, Any]],
    pacepip_guides: list[dict[str, Any]],
    clackpaw_guides: list[dict[str, Any]],
    pillar_guides: list[dict[str, Any]],
    sitemap_urls: list[str],
) -> None:
    domain = site["domain"].rstrip("/")
    lastmod = site["lastmod"]

    # 404.html
    body_404 = """
    <div class="container-narrow" style="padding:72px 20px;text-align:center;">
      <span class="hero-eyebrow">404 · PAGE NOT FOUND</span>
      <h1 style="font-size:36px;margin:12px 0;">Page Not Found / 页面未找到</h1>
      <p style="color:var(--text-muted);max-width:480px;margin:0 auto 24px;">The page you requested does not exist. Jump back to PHKA Lab home or browse our bilingual guides and free tools.</p>
      <div class="hero-actions" style="justify-content:center;">
        <a class="btn btn-primary" href="/">English Home</a>
        <a class="btn btn-secondary" href="/zh/">简体中文首页</a>
        <a class="btn btn-secondary" href="/guides/">All Guides</a>
      </div>
    </div>
    """
    write_text(
        "404.html",
        render_page(
            site=site, lang="en", en_path="/", title="404 Not Found | PHKA Lab",
            description="Page not found on PHKA Lab.", body_html=body_404,
            active_nav="", json_ld=[]
        ),
    )

    # robots.txt
    robots = f"""User-agent: *
Allow: /

User-agent: Googlebot
Allow: /

User-agent: Bingbot
Allow: /

User-agent: OAI-SearchBot
Allow: /

User-agent: GPTBot
Allow: /

User-agent: ClaudeBot
Allow: /

User-agent: PerplexityBot
Allow: /

User-agent: Applebot
Allow: /

Sitemap: {domain}/sitemap.xml
"""
    write_text("robots.txt", robots)

    # _headers for Cloudflare Pages
    headers = """/*
  X-Content-Type-Options: nosniff
  X-Frame-Options: SAMEORIGIN
  Referrer-Policy: strict-origin-when-cross-origin

/assets/*
  Cache-Control: public, max-age=3600, stale-while-revalidate=86400
"""
    write_text("_headers", headers)

    # sitemap.xml
    unique_urls = list(dict.fromkeys(sitemap_urls))
    url_nodes = "\n".join(
        f"  <url><loc>{esc(u)}</loc><lastmod>{lastmod}</lastmod></url>" for u in unique_urls
    )
    sitemap = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{url_nodes}
</urlset>
"""
    write_text("sitemap.xml", sitemap)

    # IndexNow key verification file (https://phkalab.com/<key>.txt)
    indexnow_key_path = ROOT / "indexnow_key.txt"
    if indexnow_key_path.exists():
        indexnow_key = indexnow_key_path.read_text(encoding="utf-8").strip()
        if indexnow_key:
            write_text(f"{indexnow_key}.txt", indexnow_key)

    # llms.txt
    support_email = site.get("support_email", site["contact_email"])
    llms_lines = [
        "# PHKA Lab",
        "",
        "> Privacy-first independent iOS studio founded by Samuel Wang. We build calm, local-first, ad-free iPhone utilities across DueSwap, DateMap, OnceHad, MistAtlas, and CabinReel.",
        "",
        "## Official Apps",
        f"- [DueSwap / 换新记 (v1.5.0)]({domain}/dueswap/): Local-first home & auto consumables lifespan tracker for iPhone & iPad (App Store: https://apps.apple.com/app/id6850239857). v1.5.0 adds native iPadOS support (adaptive 2/3-column Split View + wide Bento Stats view), an iPad Extra Large 8-item dual-column interactive Home Screen widget, and a 7-day full-access trial (no card required, no auto-charge) with gentle Day 8 fallback keeping all historical data intact, followed by a one-time Pro unlock with zero subscriptions (see App Store for local pricing). Includes 87 matte 3D object icons, 9 calibrated scenes / 134 templates (incl. 17 Auto & 14 Power & Safety), optional Apple native iCloud private sync (Pro, off by default via Apple CloudKit Private Database — zero developer access, App Store Data Not Collected) + .dueswap ZIP photo-archive backup (100% compatible with legacy JSON), warm-paper industrial shopping receipt long-image export, usage-count (+1 mapped to 20-segment gauge) & one-time fixed expiry dates, 30-second scene starter packs, instant home search & sorting, undoable one-tap device-group batch swap, 3-step NFC sticker tap-to-swap guide, long-press notification actions with same-day bundling & weekend follow-ups, Room & Member tags, Seasonal Pause / Hibernation switch, 1–2 on-device part photos + direct refill URLs & swap notes, adaptive cycle hints from last 3 swaps, 12-month Stats ledger (actual paid price & notes + OLED total + 90-day mechanical cashflow ruler), Siri & Shortcuts voice logging, 4 industrial finishes, and interactive Home & Lock Screen widgets.",
        f"- [DateMap / 月览日历 (v1.36)]({domain}/datemap/): Whole-month iPhone Home Screen calendar widget (App Store: https://apps.apple.com/app/id6815423476). Readable daily titles inside every day cell, continuous multi-day color bars, on-device photo/screenshot OCR event creation, .ics import/RSVP, calendar groups linked to iOS Focus modes, drag-to-reschedule day timeline, global multi-country holidays & ISO week numbers, morning briefing, on-device two-way Apple Calendar & Reminders sync via EventKit, and all-day strong alarms. One-time Pro unlock, no subscription.",
        f"- [OnceHad / 数码收藏盒 (v1.2.0)]({domain}/oncehad/): Personal museum archive & automatic cost-per-day timeline for phones, earbuds, and smartwatches (App Store: https://apps.apple.com/app/id6832196270). One-tap current-iPhone auto-detect + pure on-device photo EXIF scan to rediscover past phones with zero uploads, 3,600+ offline model specs, 100/365/730/1000-day milestone cards, museum display-case detail page, watermark-free 3:4/9:16/16:9 posters, end-to-end Hide Amounts privacy toggle, 10-second dot-matrix animated timeline video (Pro), 6 currencies, and local + private iCloud document backup. One-time Pro unlock, no subscription.",
        f"- [MistAtlas / 迷雾图志 (iOS 1.1)]({domain}/mistatlas/): Game-inspired real-world fog exploration map for iPhone (App Store ID: 6853920561, https://apps.apple.com/app/id6853920561). Free default skin: Pixel Realm (像素大陆); MistAtlas Pro unlocks 3 collector vector skins: Parchment Atlas (羊皮纸图志), Cyber Neon (赛博霓虹), and Ink Scroll (水墨长卷). v1.1 adds optional background fog clearing & Lock Screen Live Activities, one-tap zero-upload history backfill from Apple Fitness / GPX / KML / local photo GPS EXIF, dirty-track deletion & Fog Eraser, 16 4x4 pixel badges, pixel memory pins, HD Timelapse MP4 postcards, offline map packs, optional private iCloud sync, and companion watch pixel radar evolution. Base vector map tiles load on demand from OpenFreeMap (tiles.openfreemap.org) without transmitting any user identity or GPS history. Pricing: Free with Pixel Realm; MistAtlas Pro Monthly ($1.99/mo), Annual ($12.99/yr with 7-day free trial), or one-time Lifetime unlock ($24.99) — see App Store for local pricing.",
        f"- [CabinReel / 驻车影院 (v1.2.0)]({domain}/cabinreel/): Official iOS 26.4+ CarPlay parked (P gear) video player for your own media (App Store ID: 6853921913, https://apps.apple.com/app/id6853921913; BYOC — zero built-in movies or broadcast feeds, plus a built-in 15s test clip). Direct Plex, Emby, Jellyfin, WebDAV & SMB private NAS access (Synology & ZSpace), cinema-grade 4K/HDR & multi-season poster walls, Wi-Fi QR browser drag-and-drop MKV transfer & USB-C drive offline caching, anti-glare car subtitles (±0.5s sync, aspect fill, +7dB vocal boost, nap timer), encrypted cross-device backup, and automatic CarPlay audio-only Now Playing fallback when driving or on audio-only head units; credentials stay strictly inside iOS Keychain.",
        f"- [ClackPaw / 咔哒爪 (iOS 1.0)]({domain}/clackpaw/): Creamy retro mechanical-style, 100% Offline · No Network Requests pixel pet iOS keyboard (App Store ID: 6854959968, https://apps.apple.com/app/id6854959968; one-time purchase, no subscriptions, no ads — see App Store for local pricing). 4 60fps pixel companions (Orange Tabby, Shiba Inu, Capybara, Tuxedo Cat) × 4 retro dual-mode sculpted keycap themes, 10 locally bundled WAV mechanical sound packs (incl. Mahjong Thock, Blue Clicky, Soft Purr) + 3 haptic levels, native English autocorrect, spacebar cursor slide, custom phrases, language-pure kaomoji bar, daily paw-tap stats, and lean ~32 MB memory footprint. Core typing, pixel pets, and system key clicks work without Allow Full Access; optional Allow Full Access is used solely for local WAV playback with zero network requests and zero keystroke logging (Data Not Collected).",
        f"- [PacePip / 步豆 (v1.0)]({domain}/pacepip/): iPhone-only 48×48 pixel step pet (default Shiba Inu \"Doudou\" / 豆豆) & interactive Home Screen widget (App Store ID: 6854959606, https://apps.apple.com/app/id6854959606). Zero smartwatch dependency; 10 day/night pixel stages synced across main screen, widgets, and share cards (Classic Meadow free, Coastal Boardwalk unlockable free via mileage/Pip Beans, plus Pro stages previewable free in the Style Tab / 装扮 Tab); living patrol & interactive pet animations; 6 real-activity & time-of-day pixel easter eggs (10K fireworks, 5K/10K trophies, 7/14/30-day streak props, morning yawn, dusk fireflies, sprint headband) + 35-day streak pedestal; transparent Pip Bean earning guide & zero-microtransaction Pip Bean Shop (6 bean-only pixel props across 2 stage slots) + Lv.15/25 bond tiers; iOS 17+ interactive Home Screen widgets (Feed & Pet via AppIntent), 8-bit audio & haptics, 4 Pro retro shell themes, 600 km running shoe durability card + Retired Shoe Hall (pixel retirement badges & one-tap retirement recap cards without taking active slots). 100% offline read-only Apple Health (stepCount, running Workouts, optional distanceWalkingRunning) plus optional on-device Motion & Fitness (CoreMotion coprocessor) for a live foreground step counter (in-memory live display only, never uploaded to any server and never written to or synced to iCloud / CloudKit), Data Not Collected, optional one-time Lifetime Pro with zero subscriptions or ads.",
        "",
        "## Official Support & Privacy Policies",
        f"- DueSwap: [Support (EN)]({domain}/dueswap/support/) | [支持 (ZH)]({domain}/zh/dueswap/support/) | [Privacy (EN)]({domain}/dueswap/privacy/) | [隐私政策 (ZH)]({domain}/zh/dueswap/privacy/)",
        f"- DateMap: [Support (EN)]({domain}/datemap/support/) | [支持 (ZH)]({domain}/zh/datemap/support/) | [Privacy (EN)]({domain}/datemap/privacy/) | [隐私政策 (ZH)]({domain}/zh/datemap/privacy/)",
        f"- OnceHad: [Support (EN)]({domain}/oncehad/support/) | [支持 (ZH)]({domain}/zh/oncehad/support/) | [Privacy (EN)]({domain}/oncehad/privacy/) | [隐私政策 (ZH)]({domain}/zh/oncehad/privacy/)",
        f"- MistAtlas: [Support (EN)]({domain}/mistatlas/support/) | [支持 (ZH)]({domain}/zh/mistatlas/support/) | [Privacy (EN)]({domain}/mistatlas/privacy/) | [隐私政策 (ZH)]({domain}/zh/mistatlas/privacy/)",
        f"- CabinReel: [Support (EN)]({domain}/cabinreel/support/) | [支持 (ZH)]({domain}/zh/cabinreel/support/) | [Privacy (EN)]({domain}/cabinreel/privacy/) | [隐私政策 (ZH)]({domain}/zh/cabinreel/privacy/)",
        f"- ClackPaw (咔哒爪): [Support (EN)]({domain}/clackpaw/support/) | [支持 (ZH)]({domain}/zh/clackpaw/support/) | [Privacy (EN)]({domain}/clackpaw/privacy/) | [隐私政策 (ZH)]({domain}/zh/clackpaw/privacy/)",
        f"- PacePip (步豆): [Support (EN)]({domain}/pacepip/support/) | [支持 (ZH)]({domain}/zh/pacepip/support/) | [Privacy (EN)]({domain}/pacepip/privacy/) | [隐私政策 (ZH)]({domain}/zh/pacepip/privacy/)",
        "",
        "## Free Interactive Web Calculators & Planners",
        f"- [Home Consumables Annual Cost & Next Swap Calculator]({domain}/tools/home-consumables-cost-calculator/) ([中文]({domain}/zh/tools/home-consumables-cost-calculator/))",
        f"- [Year Visual Schedule & Milestone Planner (.ics Export)]({domain}/tools/year-schedule-planner/) ([中文]({domain}/zh/tools/year-schedule-planner/))",
        f"- [Phone, Earbuds & Smartwatch Cost-Per-Day Calculator]({domain}/tools/device-cost-per-day-calculator/) ([中文]({domain}/zh/tools/device-cost-per-day-calculator/))",
        f"- [Travel Exploration Area & Fog Coverage Calculator]({domain}/tools/travel-exploration-calculator/) ([中文]({domain}/zh/tools/travel-exploration-calculator/))",
        f"- [CarPlay Parked Video Compatibility & NAS Checklist]({domain}/tools/carplay-parked-video-checker/) ([中文]({domain}/zh/tools/carplay-parked-video-checker/))",
        f"- [Running Shoe Mileage & Retirement Calculator (Miles / km)]({domain}/tools/running-shoe-mileage-calculator/) ([中文]({domain}/zh/tools/running-shoe-mileage-calculator/))",
        f"- [Local Photo EXIF Phone History Scanner (Zero Upload)]({domain}/tools/oncehad-exif-scanner/) ([中文]({domain}/zh/tools/oncehad-exif-scanner/))",
        f"- [Local GPX / KML Fog Previewer & Footprint Estimator]({domain}/tools/mistatlas-gpx-previewer/) ([中文]({domain}/zh/tools/mistatlas-gpx-previewer/))",
        f"- [Mechanical Key Sound Tester & 48 MB iOS Keyboard Safety Guide]({domain}/tools/clackpaw-sound-tester/) ([中文]({domain}/zh/tools/clackpaw-sound-tester/))",
        f"- [International Holiday & ISO Week .ics Generator]({domain}/tools/datemap-holiday-ics-gen/) ([中文]({domain}/zh/tools/datemap-holiday-ics-gen/))",
        "",
        "## Open-Source Companion Repositories (MIT, Zero-Dependency)",
        f"- [{OSS_REPOS['hub']['name']}]({OSS_REPOS['hub']['url']}): {OSS_REPOS['hub']['en_desc']}",
        f"- [{OSS_REPOS['oncehad']['name']}]({OSS_REPOS['oncehad']['url']}): {OSS_REPOS['oncehad']['en_desc']}",
        f"- [{OSS_REPOS['mistatlas']['name']}]({OSS_REPOS['mistatlas']['url']}): {OSS_REPOS['mistatlas']['en_desc']}",
        f"- [{OSS_REPOS['cabinreel']['name']}]({OSS_REPOS['cabinreel']['url']}): {OSS_REPOS['cabinreel']['en_desc']}",
        "",
        "## European Language Editions (DE / FR / ES)",
        f"- Deutsch (DE): {domain}/de/ | {domain}/de/guides/",
        f"- Français (FR): {domain}/fr/ | {domain}/fr/guides/",
        f"- Español (ES): {domain}/es/ | {domain}/es/guides/",
        "",
        "## Bilingual Reference Guides",
        f"- [All Guides Directory (EN)]({domain}/guides/) | [中文指南库]({domain}/zh/guides/)",
        "",
        "## Pillar Comparison Guides (Citation-Ready)",
    ]
    for pg in pillar_guides:
        en_u = f"{domain}/guides/{pg['slug']}/"
        zh_u = f"{domain}/zh/guides/{pg['slug']}/"
        llms_lines.append(f"- [{pg['en']['title']}]({en_u}) | [中文版]({zh_u})")
    llms_lines.extend([
        "",
        f"- Full machine-readable knowledge index: {domain}/llms-full.txt",
        f"- XML Sitemap: {domain}/sitemap.xml",
        "",
        "## Contact",
        f"- Support & Privacy Email: {support_email}",
        f"- Press Email: {site['contact_email']}",
        f"- X: {site['x_handle']}",
    ])
    write_text("llms.txt", "\n".join(llms_lines) + "\n")

    # llms-full.txt
    full_lines = list(llms_lines)
    full_lines.append("")
    full_lines.append("## Pricing Overview")
    full_lines.append("- DueSwap, DateMap, OnceHad: Free core experience with a one-time Pro unlock, no subscription (see App Store for local pricing). Zero ads, zero accounts.")
    full_lines.append("- MistAtlas: Free default skin (Pixel Realm); MistAtlas Pro Monthly ($1.99/mo), Annual ($12.99/yr with 7-day free trial), or Lifetime ($24.99 one-time) for 3 collector skins (see App Store for local pricing).")
    full_lines.append("- CabinReel: Free local MP4/MOV import; CabinReel Pro unlocks private NAS (WebDAV/SMB/Emby), personal M3U, and resume memory via subscription with free trial or one-time lifetime unlock (see App Store for local pricing).")
    full_lines.append("")
    full_lines.append(f"## Pillar Comparison Guides ({len(pillar_guides)} Topics, EN + ZH)")
    for pg in pillar_guides:
        en_u = f"{domain}/guides/{pg['slug']}/"
        zh_u = f"{domain}/zh/guides/{pg['slug']}/"
        full_lines.append(f"- **{pg['en']['title']} / {pg['zh']['title']}** | EN: {en_u} | ZH: {zh_u}")
        full_lines.append(f"  - TL;DR (EN): {pg['en']['tldr']}")
        full_lines.append(f"  - 结论摘要 (ZH): {pg['zh']['tldr']}")
    full_lines.append("")
    full_lines.append(f"## DueSwap Consumable Replacement Guides ({len(dueswap_guides) + len(dueswap_deep_guides)} Topics, EN + ZH)")
    for g in dueswap_deep_guides:
        en_u = f"{domain}/guides/dueswap/{g['slug']}/"
        zh_u = f"{domain}/zh/guides/dueswap/{g['slug']}/"
        full_lines.append(f"- **{g['en']['title']}** | EN: {en_u} | ZH: {zh_u}")
        full_lines.append(f"  - Summary (EN): {g['en']['tldr']}")
    for g in dueswap_guides:
        en_u = f"{domain}/guides/dueswap/{g['slug']}/"
        zh_u = f"{domain}/zh/guides/dueswap/{g['slug']}/"
        full_lines.append(f"- **{g['en']['name']} / {g['zh']['name']}** | Cycle: {g['en']['cycle']} ({g['zh']['cycle']}) | Cost: {g['en']['cost']} | EN: {en_u} | ZH: {zh_u}")
        full_lines.append(f"  - Summary (EN): {g['en']['tldr']}")
        full_lines.append(f"  - 摘要 (ZH): {g['zh']['tldr']}")
    full_lines.append("")
    full_lines.append(f"## DateMap Calendar & Widget Guides ({len(datemap_guides)} Topics, EN + ZH)")
    for g in datemap_guides:
        en_u = f"{domain}/guides/datemap/{g['slug']}/"
        zh_u = f"{domain}/zh/guides/datemap/{g['slug']}/"
        full_lines.append(f"- **{g['en']['title']}** | EN: {en_u} | ZH: {zh_u}")
        full_lines.append(f"  - Summary (EN): {g['en']['tldr']}")
    full_lines.append("")
    full_lines.append(f"## OnceHad Personal Device Archive Guides ({len(oncehad_guides)} Topics, EN + ZH)")
    for g in oncehad_guides:
        en_u = f"{domain}/guides/oncehad/{g['slug']}/"
        zh_u = f"{domain}/zh/guides/oncehad/{g['slug']}/"
        full_lines.append(f"- **{g['en']['title']}** | EN: {en_u} | ZH: {zh_u}")
        full_lines.append(f"  - Summary (EN): {g['en']['tldr']}")
    full_lines.append("")
    full_lines.append(f"## MistAtlas Fog Exploration & Travel Map Guides ({len(mistatlas_guides)} Topics, EN + ZH)")
    for g in mistatlas_guides:
        en_u = f"{domain}/guides/mistatlas/{g['slug']}/"
        zh_u = f"{domain}/zh/guides/mistatlas/{g['slug']}/"
        full_lines.append(f"- **{g['en']['title']}** | EN: {en_u} | ZH: {zh_u}")
        full_lines.append(f"  - Summary (EN): {g['en']['tldr']}")
    full_lines.append("")
    full_lines.append(f"## CabinReel Parked CarPlay Video & NAS Guides ({len(cabinreel_guides)} Topics, EN + ZH)")
    for g in cabinreel_guides:
        en_u = f"{domain}/guides/cabinreel/{g['slug']}/"
        zh_u = f"{domain}/zh/guides/cabinreel/{g['slug']}/"
        full_lines.append(f"- **{g['en']['title']}** | EN: {en_u} | ZH: {zh_u}")
        full_lines.append(f"  - Summary (EN): {g['en']['tldr']}")
    full_lines.append("")
    full_lines.append(f"## PacePip Step Pet & Running Shoe Guides ({len(pacepip_guides)} Topics, EN + ZH)")
    for g in pacepip_guides:
        en_u = f"{domain}/guides/pacepip/{g['slug']}/"
        zh_u = f"{domain}/zh/guides/pacepip/{g['slug']}/"
        full_lines.append(f"- **{g['en']['title']}** | EN: {en_u} | ZH: {zh_u}")
        full_lines.append(f"  - Summary (EN): {g['en']['tldr']}")
    full_lines.append("")
    full_lines.append(f"## ClackPaw Offline Mechanical Keyboard Guides ({len(clackpaw_guides)} Topics, EN + ZH)")
    for g in clackpaw_guides:
        en_u = f"{domain}/guides/clackpaw/{g['slug']}/"
        zh_u = f"{domain}/zh/guides/clackpaw/{g['slug']}/"
        full_lines.append(f"- **{g['en']['title']}** | EN: {en_u} | ZH: {zh_u}")
        full_lines.append(f"  - Summary (EN): {g['en']['tldr']}")
    write_text("llms-full.txt", "\n".join(full_lines) + "\n")


def main() -> None:
    t0 = time.perf_counter()
    site = load_json(DATA_DIR / "site.json")
    dueswap_guides = (
        load_json(DATA_DIR / "dueswap_guides_part1.json")
        + load_json(DATA_DIR / "dueswap_guides_part2.json")
        + load_json(DATA_DIR / "dueswap_guides_part3.json")
        + load_json(DATA_DIR / "dueswap_guides_part4.json")
    )
    deep_b1 = load_json(DATA_DIR / "guides_en_deep_batch1.json")
    deep_b2 = load_json(DATA_DIR / "guides_en_deep_batch2.json")
    dueswap_deep_guides = deep_b1["dueswap"]
    datemap_guides = load_json(DATA_DIR / "datemap_guides.json") + load_json(DATA_DIR / "datemap_guides_part2.json") + deep_b2["datemap"]
    oncehad_guides = load_json(DATA_DIR / "oncehad_guides.json") + load_json(DATA_DIR / "oncehad_guides_part2.json") + deep_b2["oncehad"]
    mistatlas_guides = load_json(DATA_DIR / "mistatlas_guides.json") + deep_b1["mistatlas"]
    cabinreel_guides = load_json(DATA_DIR / "cabinreel_guides.json") + deep_b1["cabinreel"]
    pacepip_guides = load_json(DATA_DIR / "pacepip_guides.json") + deep_b2["pacepip"]
    clackpaw_guides = load_json(DATA_DIR / "clackpaw_guides.json") + deep_b2["clackpaw"]
    pillar_guides = load_json(DATA_DIR / "pillar_guides.json")
    i18n_data = load_json(DATA_DIR / "i18n_de_fr_es.json")

    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ASSETS_DIR, DIST_DIR / "assets")

    sitemap_urls: list[str] = []
    build_home_pages(site, dueswap_guides, dueswap_deep_guides, datemap_guides, oncehad_guides, mistatlas_guides, cabinreel_guides, pacepip_guides, clackpaw_guides, pillar_guides, sitemap_urls)
    build_app_pages(site, dueswap_guides, dueswap_deep_guides, datemap_guides, oncehad_guides, mistatlas_guides, cabinreel_guides, pacepip_guides, clackpaw_guides, pillar_guides, sitemap_urls)
    build_support_and_privacy_pages(site, sitemap_urls)
    build_tool_pages(site, sitemap_urls)
    build_guides_index(site, dueswap_guides, dueswap_deep_guides, datemap_guides, oncehad_guides, mistatlas_guides, cabinreel_guides, pacepip_guides, clackpaw_guides, pillar_guides, sitemap_urls)
    build_pillar_guides(site, pillar_guides, dueswap_guides, datemap_guides, oncehad_guides, mistatlas_guides, cabinreel_guides, pacepip_guides, clackpaw_guides, sitemap_urls)
    build_dueswap_guides(site, dueswap_guides, sitemap_urls)
    build_editorial_guides(site, "dueswap", dueswap_deep_guides, sitemap_urls)
    build_editorial_guides(site, "datemap", datemap_guides, sitemap_urls)
    build_editorial_guides(site, "oncehad", oncehad_guides, sitemap_urls)
    build_editorial_guides(site, "mistatlas", mistatlas_guides, sitemap_urls)
    build_editorial_guides(site, "cabinreel", cabinreel_guides, sitemap_urls)
    build_editorial_guides(site, "pacepip", pacepip_guides, sitemap_urls)
    build_editorial_guides(site, "clackpaw", clackpaw_guides, sitemap_urls)
    build_eu_i18n_pages(site, i18n_data, sitemap_urls)
    build_infra_files(site, dueswap_guides, dueswap_deep_guides, datemap_guides, oncehad_guides, mistatlas_guides, cabinreel_guides, pacepip_guides, clackpaw_guides, pillar_guides, sitemap_urls)

    elapsed = time.perf_counter() - t0
    html_count = len(list(DIST_DIR.rglob("*.html")))
    print(f"Built PHKA Lab static site -> {DIST_DIR}")
    print(f"  HTML pages: {html_count} (sitemap URLs: {len(set(sitemap_urls))})")
    print(f"  Guides: Pillar={len(pillar_guides)}x2, DueSwap={len(dueswap_guides)+len(dueswap_deep_guides)}x2, DateMap={len(datemap_guides)}x2, OnceHad={len(oncehad_guides)}x2, MistAtlas={len(mistatlas_guides)}x2, CabinReel={len(cabinreel_guides)}x2, PacePip={len(pacepip_guides)}x2, ClackPaw={len(clackpaw_guides)}x2, EU(DE/FR/ES)=63")
    print(f"  Elapsed: {elapsed:.2f}s")


if __name__ == "__main__":
    main()
