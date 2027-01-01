# PHKA Lab Interactive Tools 4-Pack (Staging)

Directory: `/Users/samuelwang/.orca/bots/bot-3/campaigns/2027-01-ultra-sprint/site-staging/tools_4_pack/`

## Modules

1. `oncehad-exif-scanner/` — Local Photo EXIF Phone History Scanner (OnceHad 1.2.0)
2. `mistatlas-gpx-previewer/` — Local GPX/KML Fog Previewer & Footprint Estimator (MistAtlas)
3. `clackpaw-sound-tester/` — Online Mechanical Key Sound Tester & 48 MB iOS Keyboard Safety Guide (ClackPaw)
4. `datemap-holiday-ics-gen/` — International Holiday & ISO Week Year Calendar `.ics` Generator (DateMap)

## Integration Contract for `build.py`

- Each folder contains:
  - `manifest.json`: Bilingual (`en` / `zh`) SEO metadata, paths, CTA links, and structured FAQ entries.
  - `tool.html`: Zero-CDN, zero-upload, self-contained `<style>` + `<section id="<mount_id>" data-lang="en" ...>` + `<script>` snippet inheriting PHKA Lab CSS custom properties (`--bg`, `--surface`, `--text`, `--accent`, etc.) with standalone fallbacks.
- When embedding into English or Chinese pages in `build.py`, replace `data-lang="en"` with `data-lang="{lang}"` on the root `<section>` (standalone preview also supports `?lang=zh`).
