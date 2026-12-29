# PHKA Lab Official Website (`https://phkalab.com`)

Bilingual (English + Simplified Chinese) static website and SEO/GEO knowledge hub for **PHKA Lab** — an independent iOS utility studio crafting offline-first, one-time purchase iPhone apps (**DueSwap**, **DateMap**, and **OnceHad**).

## Architecture

- **Zero dependencies**: Pure Python 3 standard library static site generator (`build.py`). No `npm`, no `pip install`, builds 234+ bilingual HTML pages + `sitemap.xml` + `robots.txt` + `llms.txt` + `llms-full.txt` in under 1 second.
- **Structured data (`data/`)**:
  - `data/site.json` — Studio metadata, 3 apps details, highlights, screenshots, and FAQs.
  - `data/dueswap_guides_part1..4.json` — 65 authoritative household & auto consumable replacement guides (EN + ZH = 130 pages).
  - `data/datemap_guides.json` + `data/datemap_guides_part2.json` — 25 iPhone monthly calendar widget, holiday, exam & shift guides (EN + ZH = 50 pages).
  - `data/oncehad_guides.json` + `data/oncehad_guides_part2.json` — 18 phone, earbuds & smartwatch archive and cost-per-day guides (EN + ZH = 36 pages).
- **Interactive web tools (`assets/js/tools.js`)**:
  - `/tools/home-consumables-cost-calculator/` (EN + ZH)
  - `/tools/year-schedule-planner/` (EN + ZH, 12-month visual ribbons + standard `.ics` export)
  - `/tools/device-cost-per-day-calculator/` (EN + ZH)
- **SEO & GEO ready**:
  - Exact `<link rel="canonical">` and bidirectional `hreflang="en"` / `hreflang="zh-Hans"` / `hreflang="x-default"` on every page.
  - Valid `Organization`, `WebSite`, `SoftwareApplication`, `WebApplication`, `Article`, `FAQPage`, and `BreadcrumbList` JSON-LD.
  - `/llms.txt`, `/llms-full.txt`, `/sitemap.xml`, and `/robots.txt` explicitly allowing major search & AI crawlers.

## Local Build, QA & Preview

```bash
# 1. Build static site into dist/
python3 build.py

# 2. Run automated QA (page count, zero broken links, JSON-LD, hreflang, redline scan, HTTP 200 smoke test)
python3 verify_site.py

# 3. Preview locally
python3 -m http.server 8080 --directory dist
```

## One-Click Deployment Guide (Cloudflare Pages)

1. Buy and configure `phkalab.com` (recommended: Cloudflare Registrar or transfer DNS to Cloudflare).
2. Open **Cloudflare Dashboard → Workers & Pages → Create → Pages → Connect to Git**.
3. Select repository `phkakaka/phkalab-site` (branch: `main`).
4. Set build configuration:
   - **Framework preset**: `None`
   - **Build command**: `python3 build.py`
   - **Build output directory**: `dist`
5. Click **Save and Deploy** (builds in ~2 seconds with zero package installation).
6. In the Pages project → **Custom domains**, add `phkalab.com` (and optionally redirect `www.phkalab.com` → `phkalab.com`).

## Post-Launch Indexing (Google Search Console & Bing Webmaster)

1. **Google Search Console (`https://search.google.com/search-console`)**:
   - Add Domain property `phkalab.com` (auto-verifies via Cloudflare DNS TXT record).
   - Submit sitemap: `https://phkalab.com/sitemap.xml`.
   - Use **URL Inspection** to request immediate indexing on `/`, `/zh/`, `/dueswap/`, `/datemap/`, `/oncehad/`, and both free calculators.
2. **Bing Webmaster Tools (`https://www.bing.com/webmasters`)**:
   - Import directly from Google Search Console (1-click sync).
   - Submit `https://phkalab.com/sitemap.xml` (Bing feeds ChatGPT Search & Copilot discovery).
3. **Verify GEO endpoints**:
   - Confirm `https://phkalab.com/llms.txt`, `https://phkalab.com/llms-full.txt`, `https://phkalab.com/robots.txt`, and `https://phkalab.com/sitemap.xml` all return `HTTP 200`.
