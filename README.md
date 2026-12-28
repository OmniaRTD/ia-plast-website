# TIA-PLAST website

Static website in English, Greek and Italian for TIA-PLAST (Erasmus+ KA210-ADU, 2026-1-IT02-KA210-ADU-000469118).

## Change the content

1. Edit `content/website-content.xlsx`: one sheet per tab, languages side by side. Do not change the "Key" column.
2. News photos go in `static/news/`, documents in `static/downloads/`. Write their file names in the sheets "News articles" and "Files".
3. Run `pip install openpyxl` once, then `python3 build.py`.
4. Upload everything in `dist/` to the web server.

The build lists anything missing. `python3 build.py --preview` writes all pages into one file in `preview/` for review.

## Publish the draft on GitHub Pages

`.github/workflows/pages.yml` builds the site and publishes it at every push to `main`. Turn it on once: repository Settings > Pages > Source: GitHub Actions. The draft asks search engines not to list it; set `DRAFT = False` in `build.py` at launch.

## Documents

Files whose name ends in `-draft.pdf` are shown as "Draft translation". When a final version arrives, add it without `-draft` and change the name in the "Files" sheet.

## Design

Follows the TIA-PLAST Visual Identity Manual v1.1. Montserrat and Atkinson Hyperlegible have no Greek letters, so Noto Sans is used for Greek. Fonts are served from the site itself. No cookies or tracking.
