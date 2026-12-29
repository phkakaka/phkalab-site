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

    if lang == "zh":
        nav_items = [
            ("home", "/zh/", "首页"),
            ("dueswap", "/zh/dueswap/", "换新记 DueSwap"),
            ("datemap", "/zh/datemap/", "月览日历 DateMap"),
            ("oncehad", "/zh/oncehad/", "数码收藏盒 OnceHad"),
            ("tools", "/zh/tools/", "免费工具"),
            ("guides", "/zh/guides/", "指南库"),
        ]
        lang_btn_label = "EN"
        lang_btn_title = "Switch to English"
        footer_tagline = "独立 iOS 工具工作室。离线优先、买断制无订阅、零广告，打造耐用多年的日常精密小工具。"
        footer_apps = "产品矩阵"
        footer_tools = "免费工具与指南"
        footer_links = "资源与索引"
        menu_label = "菜单"
        copyright_line = f"© 2026 {site['studio_name']} · 离线优先 · 一次性买断无订阅 · 联系：{site['contact_email']}"
    else:
        nav_items = [
            ("home", "/", "Home"),
            ("dueswap", "/dueswap/", "DueSwap"),
            ("datemap", "/datemap/", "DateMap"),
            ("oncehad", "/oncehad/", "OnceHad"),
            ("tools", "/tools/", "Free Tools"),
            ("guides", "/guides/", "Guides"),
        ]
        lang_btn_label = "中文"
        lang_btn_title = "切换到简体中文"
        footer_tagline = "Independent iOS utility studio crafting offline-first, one-time purchase tools with zero subscriptions and zero ads."
        footer_apps = "Apps"
        footer_tools = "Tools & Guides"
        footer_links = "Resources"
        menu_label = "Menu"
        copyright_line = f"© 2026 {site['studio_name']} · Offline-First · Zero Subscriptions · Contact: {site['contact_email']}"

    nav_html = "".join(
        f'<a href="{href}" class="{"active" if key == active_nav else ""}">{esc(label)}</a>'
        for key, href, label in nav_items
    )

    tools_prefix = "/zh" if lang == "zh" else ""
    t_home_calc = "全屋耗材年花费计算器" if lang == "zh" else "Home Consumables Calculator"
    t_dev_calc = "数码产品日均成本计算器" if lang == "zh" else "Device Cost-Per-Day Calculator"
    t_year_plan = "全年视觉月历排期规划器" if lang == "zh" else "Year Visual Schedule Planner"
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
  <link rel="alternate" hreflang="zh-Hans" href="{esc(zh_url)}">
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
  <link rel="icon" type="image/png" href="/assets/img/icon-dueswap.png">
  <link rel="stylesheet" href="/assets/css/style.css">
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
        <a class="lang-switch" href="{alt_route}" title="{esc(lang_btn_title)}">{esc(lang_btn_label)}</a>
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
            <li><a href="{tools_prefix}/dueswap/">{esc(site['apps']['dueswap'][lang]['name'])}</a></li>
            <li><a href="{tools_prefix}/datemap/">{esc(site['apps']['datemap'][lang]['name'])}</a></li>
            <li><a href="{tools_prefix}/oncehad/">{esc(site['apps']['oncehad'][lang]['name'])}</a></li>
          </ul>
        </div>
        <div class="footer-col">
          <h4>{esc(footer_tools)}</h4>
          <ul>
            <li><a href="{tools_prefix}/tools/home-consumables-cost-calculator/">{esc(t_home_calc)}</a></li>
            <li><a href="{tools_prefix}/tools/year-schedule-planner/">{esc(t_year_plan)}</a></li>
            <li><a href="{tools_prefix}/tools/device-cost-per-day-calculator/">{esc(t_dev_calc)}</a></li>
            <li><a href="{tools_prefix}/guides/">{esc(t_guides)}</a></li>
          </ul>
        </div>
        <div class="footer-col">
          <h4>{esc(footer_links)}</h4>
          <ul>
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


def app_cta_box(site: dict[str, Any], app_key: str, lang: str, extra_link: tuple[str, str] | None = None) -> str:
    app = site["apps"][app_key]
    loc = app[lang]
    prefix = "/zh" if lang == "zh" else ""
    dl_label = "App Store 下载" if lang == "zh" else "Download on App Store"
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
        <a class="btn btn-primary btn-sm" href="{app['app_store_url']}" target="_blank" rel="noopener">{esc(dl_label)}</a>
        <a class="btn btn-secondary btn-sm" href="{prefix}/{app_key}/">{esc(learn_label)}</a>
        {extra_btn}
      </div>
    </aside>
    """


def build_home_pages(site: dict[str, Any], dueswap_guides: list[dict[str, Any]], datemap_guides: list[dict[str, Any]], oncehad_guides: list[dict[str, Any]], sitemap_urls: list[str]) -> None:
    domain = site["domain"].rstrip("/")
    for lang in ("en", "zh"):
        is_zh = lang == "zh"
        prefix = "/zh" if is_zh else ""
        en_path = "/"
        title = (
            "PHKA Lab — 离线优先、买断制无订阅的独立 iOS 工具工作室"
            if is_zh
            else "PHKA Lab — Offline-First, No-Subscription Indie iOS Utilities"
        )
        desc = (
            "PHKA Lab 独立 iOS 工具工作室官网：换新记 DueSwap（全屋与爱车耗材寿命）、月览日历 DateMap（整月桌面小组件）、数码收藏盒 OnceHad（手机耳机手表换机时间线），附免费在线计算器与实用指南库。"
            if is_zh
            else "PHKA Lab builds offline-first, one-time purchase iOS utilities with zero subscriptions: DueSwap (home & auto filter tracker), DateMap (whole-month calendar widgets), and OnceHad (phone, earbuds & watch timeline archive)."
        )

        app_cards = []
        for idx, key in enumerate(("dueswap", "datemap", "oncehad")):
            app = site["apps"][key]
            loc = app[lang]
            gauge = gauge_bar_html(17 if idx == 0 else (14 if idx == 1 else 19), "green" if idx != 1 else "amber")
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
                <span class="pill">iOS</span>
                <span class="pill">{'纯本机离线' if is_zh else '100% Offline'}</span>
                <span class="pill pill-accent">{'一次性买断无订阅' if is_zh else 'One-Time Unlock'}</span>
              </div>
              <div class="hero-actions" style="margin-top:auto;padding-top:6px;">
                <a class="btn btn-primary btn-sm" href="{app['app_store_url']}" target="_blank" rel="noopener">{'App Store 下载' if is_zh else 'App Store'}</a>
                <a class="btn btn-secondary btn-sm" href="{prefix}/{key}/">{'产品详情' if is_zh else 'Learn More'}</a>
              </div>
            </article>
            """)

        featured_guides = [
            (dueswap_guides[0], "dueswap"),
            (dueswap_guides[9], "dueswap"),
            (dueswap_guides[15], "dueswap"),
            (dueswap_guides[24], "dueswap"),
            (datemap_guides[0], "datemap"),
            (oncehad_guides[0], "oncehad"),
        ]
        guide_cards = []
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

        total_guides = len(dueswap_guides) + len(datemap_guides) + len(oncehad_guides)
        if is_zh:
            body = f"""
            <section class="hero">
              <div class="container">
                <span class="hero-eyebrow">PHKA LAB · 独立 iOS 精密工具工作室</span>
                <h1>离线优先、买断制无订阅的日常 iPhone 精密工具</h1>
                <p class="hero-lead">我们只做三件事：把高频生活痛点做成打开即用的原生工具，把数据 100% 留在你的 iPhone 本机，用透明的一次性买断替代无休止的自动续费。</p>
                <div class="hero-actions">
                  <a class="btn btn-primary" href="#apps">浏览三款 iOS App</a>
                  <a class="btn btn-secondary" href="/zh/tools/">打开 3 款免费在线工具</a>
                  <a class="btn btn-secondary" href="/zh/guides/">阅读 {total_guides} 篇实用指南</a>
                </div>
                <div class="principles">
                  <div class="principle-item"><strong>100% 本机离线</strong><span>免注册、无云端追踪、飞行模式秒开可用。</span></div>
                  <div class="principle-item"><strong>一次性永久买断</strong><span>核心功能免费体验，零订阅、零开屏广告。</span></div>
                  <div class="principle-item"><strong>工业仪表美学</strong><span>高对比度等宽数字与直观进度条，一眼读懂状态。</span></div>
                  <div class="principle-item"><strong>原生桌面小组件</strong><span>主屏直接掌控耗材寿命、整月日程与现役数码。</span></div>
                </div>
              </div>
            </section>

            <section id="apps" class="section">
              <div class="container">
                <div class="section-head">
                  <div>
                    <h2>三款独立 iOS 应用</h2>
                    <p class="section-sub">从全屋耗材寿命、整月日程网格，到个人历代数码档案——均可在 App Store 免费下载体验。</p>
                  </div>
                </div>
                <div class="grid-3">{"".join(app_cards)}</div>
              </div>
            </section>

            <section class="section">
              <div class="container">
                <div class="section-head">
                  <div>
                    <h2>3 款免费在线实用工具</h2>
                    <p class="section-sub">无需登录、纯浏览器本机运行：耗材年花费计算、全年视觉月历排期（支持导出 .ics）与数码日均持有成本计算。</p>
                  </div>
                  <a class="btn btn-secondary btn-sm" href="/zh/tools/">查看全部工具 →</a>
                </div>
                <div class="grid-3">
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
                </div>
              </div>
            </section>

            <section class="section">
              <div class="container">
                <div class="section-head">
                  <div>
                    <h2>精选权威指南库</h2>
                    <p class="section-sub">涵盖 {len(dueswap_guides)} 篇全屋与爱车耗材更换周期指南、{len(datemap_guides)} 篇 iPhone 整月日历技巧与 {len(oncehad_guides)} 篇数码档案指南。</p>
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
                <h1>Offline-first iPhone instruments built to last — with zero subscriptions.</h1>
                <p class="hero-lead">We craft calm, tactile native iOS utilities that keep your data 100% local on your iPhone, respect your attention with zero ads, and unlock permanently with a single one-time purchase.</p>
                <div class="hero-actions">
                  <a class="btn btn-primary" href="#apps">Explore Our 3 Apps</a>
                  <a class="btn btn-secondary" href="/tools/">Try 3 Free Web Tools</a>
                  <a class="btn btn-secondary" href="/guides/">Read {total_guides} Practical Guides</a>
                </div>
                <div class="principles">
                  <div class="principle-item"><strong>100% Offline & Local</strong><span>No accounts, no cloud trackers, instant launch in Airplane Mode.</span></div>
                  <div class="principle-item"><strong>One-Time Pro Unlock</strong><span>Try the core app free; zero recurring subscriptions or ad banners.</span></div>
                  <div class="principle-item"><strong>Precision Instrument UI</strong><span>Tabular numbers, crisp color gauges, and zero visual noise.</span></div>
                  <div class="principle-item"><strong>Native Home Widgets</strong><span>Track swaps, full-month schedules, and active gear right on your Home Screen.</span></div>
                </div>
              </div>
            </section>

            <section id="apps" class="section">
              <div class="container">
                <div class="section-head">
                  <div>
                    <h2>Three Focused iOS Utilities</h2>
                    <p class="section-sub">Household & auto consumables, whole-month calendar widgets, and personal phone/earbuds/watch archives.</p>
                  </div>
                </div>
                <div class="grid-3">{"".join(app_cards)}</div>
              </div>
            </section>

            <section class="section">
              <div class="container">
                <div class="section-head">
                  <div>
                    <h2>3 Free Interactive Web Tools</h2>
                    <p class="section-sub">Client-side, private, zero login. Estimate annual consumable costs, map a full-year visual schedule with .ics export, or calculate real device cost per day.</p>
                  </div>
                  <a class="btn btn-secondary btn-sm" href="/tools/">All Tools →</a>
                </div>
                <div class="grid-3">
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
                </div>
              </div>
            </section>

            <section class="section">
              <div class="container">
                <div class="section-head">
                  <div>
                    <h2>Featured Reference Guides</h2>
                    <p class="section-sub">{len(dueswap_guides)} home & auto replacement cycle guides, {len(datemap_guides)} iPhone monthly calendar guides, and {len(oncehad_guides)} personal device archive guides.</p>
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
    datemap_guides: list[dict[str, Any]],
    oncehad_guides: list[dict[str, Any]],
    sitemap_urls: list[str],
) -> None:
    domain = site["domain"].rstrip("/")
    guides_map = {
        "dueswap": dueswap_guides[:6],
        "datemap": datemap_guides[:6],
        "oncehad": oncehad_guides[:6],
    }
    tool_links = {
        "dueswap": ("全屋耗材年花费计算器", "Home Consumables Calculator", "/tools/home-consumables-cost-calculator/"),
        "datemap": ("全年视觉月历排期规划器", "Year Visual Schedule Planner", "/tools/year-schedule-planner/"),
        "oncehad": ("数码产品日均成本计算器", "Device Cost-Per-Day Calculator", "/tools/device-cost-per-day-calculator/"),
    }

    for app_key in ("dueswap", "datemap", "oncehad"):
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
            related_html = "".join(
                f'<a class="related-card" href="{prefix}/guides/{app_key}/{g["slug"]}/"><strong>{esc(g[lang]["title"])}</strong><span>{esc(g[lang]["tldr"][:95])}…</span></a>'
                for g in guides_map[app_key]
            )

            banner_html = ""
            if app_key == "dueswap":
                banner_html = f'<div class="hero-banner"><img src="{app["header_image"]}" alt="{esc(loc["full_name"])}"></div>'

            tool_btn = ""
            if app_key in tool_links:
                zh_l, en_l, t_path = tool_links[app_key]
                tool_btn = f'<a class="btn btn-secondary" href="{prefix}{t_path}">{esc(zh_l if is_zh else en_l)}</a>'

            body = f"""
            <div class="container">
              {bc_html}
              <section class="hero" style="padding-top:20px;">
                <div class="app-card-head" style="margin-bottom:18px;">
                  <img class="app-icon app-icon-lg" src="{app['icon']}" alt="{esc(loc['name'])} icon" width="76" height="76">
                  <div>
                    <span class="hero-eyebrow" style="margin-bottom:6px;">iOS · {'离线无订阅' if is_zh else 'OFFLINE · NO SUBSCRIPTION'}</span>
                    <h1 style="margin:0;">{esc(loc['full_name'])}</h1>
                  </div>
                </div>
                <p class="hero-lead">{esc(loc['hero_desc'])}</p>
                <p style="font-size:14px;color:var(--text-light);margin:-12px 0 24px;">{esc(loc['pricing_note'])}</p>
                <div class="hero-actions">
                  <a class="btn btn-primary" href="{app['app_store_url']}" target="_blank" rel="noopener">{'前往 App Store 下载' if is_zh else 'Download on the App Store'}</a>
                  {tool_btn}
                  <a class="btn btn-secondary" href="{prefix}/guides/">{'查看相关指南' if is_zh else 'Browse Guides'}</a>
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
                  <h2>{'产品界面实拍' if is_zh else 'App Screenshots'}</h2>
                </div>
                <div class="shot-grid">{shots_html}</div>
              </section>

              <section class="section">
                {faq_block}
              </section>

              <section class="section">
                <div class="section-head">
                  <h2>{'精选实用指南' if is_zh else 'Related Practical Guides'}</h2>
                  <a class="btn btn-secondary btn-sm" href="{prefix}/guides/">{'全部指南 →' if is_zh else 'All Guides →'}</a>
                </div>
                <div class="related-grid">{related_html}</div>
              </section>
            </div>
            """

            soft_ld = {
                "@context": "https://schema.org",
                "@type": "SoftwareApplication",
                "name": loc["full_name"],
                "operatingSystem": "iOS",
                "applicationCategory": "UtilitiesApplication",
                "url": domain + f"{prefix}/{app_key}/",
                "downloadUrl": app["app_store_url"],
                "description": loc["short_desc"],
                "author": {"@type": "Organization", "name": site["studio_name"]},
                "offers": {
                    "@type": "Offer",
                    "price": "0",
                    "priceCurrency": "USD",
                    "description": loc["pricing_note"],
                },
            }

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


def build_tool_pages(site: dict[str, Any], sitemap_urls: list[str]) -> None:
    domain = site["domain"].rstrip("/")

    # 1. Tools Index
    for lang in ("en", "zh"):
        is_zh = lang == "zh"
        prefix = "/zh" if is_zh else ""
        bc_html, bc_ld = breadcrumb_html_and_ld(
            domain, [("首页" if is_zh else "Home", f"{prefix}/"), ("免费工具" if is_zh else "Free Tools", f"{prefix}/tools/")]
        )
        title = "免费实用在线工具 — 全屋耗材计算器、全年视觉月历规划器与数码日均成本计算器 | PHKA Lab" if is_zh else "3 Free Offline-Style Web Tools & Calculators | PHKA Lab"
        desc = (
            "纯前端、免登录、零追踪的 3 款免费在线工具：全屋耗材年花费计算器、全年视觉月历排期规划器（支持导出 .ics）与手机/耳机/手表日均持有成本计算器。"
            if is_zh
            else "3 free client-side web tools with zero sign-up: Home Consumables Cost Calculator, Year Visual Schedule & Milestone Planner (.ics export), and Phone/Earbuds/Watch Cost-Per-Day Calculator."
        )
        body = f"""
        <div class="container">
          {bc_html}
          <section class="hero" style="padding-top:16px;">
            <span class="hero-eyebrow">{'免费工具 · 纯浏览器本机运算' if is_zh else 'FREE TOOLS · 100% CLIENT-SIDE'}</span>
            <h1>{'3 款免费实用在线工具' if is_zh else '3 Free Interactive Web Tools'}</h1>
            <p class="hero-lead">{'所有计算与排期均在你的浏览器本地完成，不上传任何个人数据。支持复制摘要或一键导出标准 .ics 日历文件，并可搭配 PHKA Lab 原生 iOS 工具长期追踪。' if is_zh else 'Every calculation and calendar export runs locally in your browser with zero server uploads. Copy summaries, export standard .ics files, or pair with our offline iOS apps.'}</p>
            <div class="grid-3" style="margin-top:24px;">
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


def build_guides_index(
    site: dict[str, Any],
    dueswap_guides: list[dict[str, Any]],
    datemap_guides: list[dict[str, Any]],
    oncehad_guides: list[dict[str, Any]],
    sitemap_urls: list[str],
) -> None:
    domain = site["domain"].rstrip("/")
    total = len(dueswap_guides) + len(datemap_guides) + len(oncehad_guides)

    for lang in ("en", "zh"):
        is_zh = lang == "zh"
        prefix = "/zh" if is_zh else ""
        bc_html, bc_ld = breadcrumb_html_and_ld(
            domain, [("首页" if is_zh else "Home", f"{prefix}/"), ("指南库" if is_zh else "Guides", f"{prefix}/guides/")]
        )
        title = f"实用指南库（{total} 篇）：全屋耗材更换周期、iPhone 月历技巧与数码档案 | PHKA Lab" if is_zh else f"Practical Guides ({total}): Home Swap Cycles, iPhone Calendar & Device Archives | PHKA Lab"
        desc = (
            f"PHKA Lab 原创实用知识库：35 篇全屋与爱车耗材更换周期指南、10 篇 iPhone 整月日历与强闹钟教程、8 篇手机耳机手表归档指南。"
            if is_zh
            else f"Browse {total} zero-fluff reference guides covering 35 home & auto replacement intervals, 10 iPhone monthly calendar guides, and 8 personal device archive guides."
        )

        cards = []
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

        body = f"""
        <div class="container">
          {bc_html}
          <section class="article-header">
            <span class="hero-eyebrow">{f'PHKA LAB 知识库 · 共 {total} 篇双语指南' if is_zh else f'PHKA LAB KNOWLEDGE HUB · {total} GUIDES'}</span>
            <h1>{'全屋耗材、iPhone 日历与数码归档指南库' if is_zh else 'Reference Guides: Swap Cycles, Monthly Calendars & Device Archives'}</h1>
            <p class="hero-lead" style="margin-bottom:0;">{'每篇指南顶部直给核心结论、周期参数与避坑清单，零水文、即查即用。' if is_zh else 'Every guide opens with a crisp quick-answer summary box, reference specs, and practical FAQs — zero filler.'}</p>
          </section>

          <div class="filter-bar" role="tablist">
            <button type="button" class="filter-tab active" data-filter="all">{f'全部 ({total})' if is_zh else f'All ({total})'}</button>
            <button type="button" class="filter-tab" data-filter="dueswap">{f'耗材换新指南 ({len(dueswap_guides)})' if is_zh else f'Consumables & Swaps ({len(dueswap_guides)})'}</button>
            <button type="button" class="filter-tab" data-filter="datemap">{f'iPhone 月历技巧 ({len(datemap_guides)})' if is_zh else f'DateMap Calendar ({len(datemap_guides)})'}</button>
            <button type="button" class="filter-tab" data-filter="oncehad">{f'数码收藏与成本 ({len(oncehad_guides)})' if is_zh else f'OnceHad Archives ({len(oncehad_guides)})'}</button>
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


def build_infra_files(
    site: dict[str, Any],
    dueswap_guides: list[dict[str, Any]],
    datemap_guides: list[dict[str, Any]],
    oncehad_guides: list[dict[str, Any]],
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
  Cache-Control: public, max-age=31536000, immutable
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

    # llms.txt
    llms_lines = [
        "# PHKA Lab",
        "",
        "> Independent iOS utility studio founded by Samuel Wang. We build offline-first, ad-free iPhone apps with a free core experience and a single one-time Pro unlock (zero subscriptions).",
        "",
        "## Official Apps",
        f"- [DueSwap / 换新记]({domain}/dueswap/): Offline home & auto consumables lifespan tracker for iPhone (App Store: https://apps.apple.com/app/id6850239857). 87 matte 3D icons, 9 scenes / 134 templates (incl. 17 Auto & 14 Power & Safety), 20-segment red-amber-green lifespan bars, spare stock tracking, one-tap restock list, whole-home ledger & 90-day cashflow forecast, interactive Home Screen widgets.",
        f"- [DateMap / 月览日历]({domain}/datemap/): Whole-month iPhone Home Screen calendar widget (App Store: https://apps.apple.com/app/id6815423476). Readable daily titles inside every day cell, continuous multi-day color bars, lunar dates & public holiday/workday badges, on-device two-way Apple Calendar & Reminders sync via EventKit, per-event strong alarm toggle.",
        f"- [OnceHad / 数码收藏盒]({domain}/oncehad/): Offline personal archive & timeline for phones, earbuds, and smartwatches (App Store: https://apps.apple.com/app/id6832196270). 3,400+ offline model spec catalog, real daily ownership cost analytics, watermark-free HD timeline posters, Home Screen widgets, 100% local backup & restore.",
        "",
        "## Free Interactive Web Calculators & Planners",
        f"- [Home Consumables Annual Cost & Next Swap Calculator]({domain}/tools/home-consumables-cost-calculator/) ([中文]({domain}/zh/tools/home-consumables-cost-calculator/))",
        f"- [Year Visual Schedule & Milestone Planner (.ics Export)]({domain}/tools/year-schedule-planner/) ([中文]({domain}/zh/tools/year-schedule-planner/))",
        f"- [Phone, Earbuds & Smartwatch Cost-Per-Day Calculator]({domain}/tools/device-cost-per-day-calculator/) ([中文]({domain}/zh/tools/device-cost-per-day-calculator/))",
        "",
        "## Bilingual Reference Guides",
        f"- [All Guides Directory (EN)]({domain}/guides/) | [中文指南库]({domain}/zh/guides/)",
        f"- Full machine-readable knowledge index: {domain}/llms-full.txt",
        f"- XML Sitemap: {domain}/sitemap.xml",
        "",
        "## Contact",
        f"- Email: {site['contact_email']}",
        f"- X: {site['x_handle']}",
    ]
    write_text("llms.txt", "\n".join(llms_lines) + "\n")

    # llms-full.txt
    full_lines = list(llms_lines)
    full_lines.append("")
    full_lines.append("## Pricing Policy (All 3 Apps)")
    full_lines.append("- Free core experience — one-time purchase, no subscription (see App Store for local pricing). Zero ads, zero accounts.")
    full_lines.append("")
    full_lines.append(f"## DueSwap Consumable Replacement Guides ({len(dueswap_guides)} Topics, EN + ZH)")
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
    datemap_guides = load_json(DATA_DIR / "datemap_guides.json") + load_json(DATA_DIR / "datemap_guides_part2.json")
    oncehad_guides = load_json(DATA_DIR / "oncehad_guides.json") + load_json(DATA_DIR / "oncehad_guides_part2.json")

    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ASSETS_DIR, DIST_DIR / "assets")

    sitemap_urls: list[str] = []
    build_home_pages(site, dueswap_guides, datemap_guides, oncehad_guides, sitemap_urls)
    build_app_pages(site, dueswap_guides, datemap_guides, oncehad_guides, sitemap_urls)
    build_tool_pages(site, sitemap_urls)
    build_guides_index(site, dueswap_guides, datemap_guides, oncehad_guides, sitemap_urls)
    build_dueswap_guides(site, dueswap_guides, sitemap_urls)
    build_editorial_guides(site, "datemap", datemap_guides, sitemap_urls)
    build_editorial_guides(site, "oncehad", oncehad_guides, sitemap_urls)
    build_infra_files(site, dueswap_guides, datemap_guides, oncehad_guides, sitemap_urls)

    elapsed = time.perf_counter() - t0
    html_count = len(list(DIST_DIR.rglob("*.html")))
    print(f"Built PHKA Lab static site -> {DIST_DIR}")
    print(f"  HTML pages: {html_count} (sitemap URLs: {len(set(sitemap_urls))})")
    print(f"  Guides: DueSwap={len(dueswap_guides)}x2, DateMap={len(datemap_guides)}x2, OnceHad={len(oncehad_guides)}x2")
    print(f"  Elapsed: {elapsed:.2f}s")


if __name__ == "__main__":
    main()
