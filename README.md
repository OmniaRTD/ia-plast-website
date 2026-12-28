# TIA-PLAST website

Static website in English, Greek and Italian for TIA-PLAST (Erasmus+ KA210-ADU, 2026-1-IT02-KA210-ADU-000469118).

## Change the content

1. Edit `content/website-content.xlsx`: one sheet per tab, languages side by side. Do not change the "Key" column.
2. News photos go in `static/news/`, documents in `static/downloads/`. Write their file names in the sheets "News articles" and "Files".
3. Run `pip install openpyxl` once, then `python3 build.py`.
4. Upload everything in `dist/` to the web server.

The build lists anything missing. `python3 build.py --preview` writes all pages into one file in `preview/` for review.

## Files still needed

- `static/img/ulisse-logo.png`: official logo from Associazione Ulisse
- `static/img/eu-cofunded-it.png`: official Italian EU emblem, RGB
- `static/img/eu-cofunded-el.png`: replace with the official RGB version (the current one is converted from the CMYK print file)

They are picked up automatically at the next build.

## Design

Follows the TIA-PLAST Visual Identity Manual v1.1. Montserrat and Atkinson Hyperlegible have no Greek letters, so Noto Sans is used for Greek. Fonts are served from the site itself. No cookies or tracking.
