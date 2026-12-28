#!/usr/bin/env python3
"""Builds the TIA-PLAST website from content/website-content.xlsx.

  python3 build.py            -> dist/     the website, ready to upload to a server
  python3 build.py --preview  -> preview/  the same pages in one file, for review
"""
import datetime, html, re, shutil, sys
from pathlib import Path
from openpyxl import load_workbook

ROOT = Path(__file__).parent
PREVIEW = '--preview' in sys.argv
OUT = ROOT / ('preview' if PREVIEW else 'dist')
LANGS = {'en': 'English', 'el': 'Ελληνικά', 'it': 'Italiano'}
COL = {'en': 2, 'el': 3, 'it': 4}
PROJECT_NO = '2026-1-IT02-KA210-ADU-000469118'
OMNIA, ULISSE = 'https://www.omnia.cy', 'https://www.associazioneulisse.com'
MONTHS = {
    'en': 'January February March April May June July August September October November December'.split(),
    'el': 'Ιανουαρίου Φεβρουαρίου Μαρτίου Απριλίου Μαΐου Ιουνίου Ιουλίου Αυγούστου Σεπτεμβρίου Οκτωβρίου Νοεμβρίου Δεκεμβρίου'.split(),
    'it': 'gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre'.split()}
SHORT = {
    'en': 'Oct Nov Dec Jan Feb Mar Apr May Jun Jul Aug Sep'.split(),
    'el': 'Οκτ Νοέ Δεκ Ιαν Φεβ Μάρ Απρ Μάι Ιούν Ιούλ Αύγ Σεπ'.split(),
    'it': 'ott nov dic gen feb mar apr mag giu lug ago set'.split()}
# While True, search engines are asked not to list the site. Set to False at launch.
DRAFT = True
# EU emblem per language
EMBLEM = {'en': 'eu-cofunded-en.png', 'el': 'eu-cofunded-el.png', 'it': 'eu-cofunded-it.png'}
warnings = []

# ---------- content ----------
wb = load_workbook(ROOT / 'content/website-content.xlsx', data_only=True)
TEXT, NEWS, FILES = {}, [], {}
for ws in wb:
    rows = [r for r in ws.iter_rows(min_row=2, values_only=True) if r[0]]
    if ws.title == 'News articles':
        for r in rows:
            date, slug, photo, *t = (list(r) + [None] * 9)[:9]
            if isinstance(date, datetime.datetime):
                date = date.date()
            elif isinstance(date, str):
                date = datetime.date.fromisoformat(date.strip())
            slug = re.sub(r'[^a-z0-9-]+', '-', str(slug or date).lower()).strip('-')
            NEWS.append(dict(date=date, slug=slug, photo=photo,
                             title=dict(zip(LANGS, t[:3])), body=dict(zip(LANGS, t[3:]))))
    elif ws.title == 'Files':
        FILES = {r[0]: dict(zip(LANGS, r[2:5])) for r in rows}
    elif ws.title != 'Tabs':
        for r in rows:
            TEXT[r[0]] = {l: r[COL[l]] for l in LANGS}
NEWS.sort(key=lambda n: n['date'], reverse=True)

def pick(values, lang, what):
    if not values.get(lang):
        warnings.append(f'{what}: no {LANGS[lang]} text, English shown')
    return html.escape(str(values.get(lang) or values.get('en') or ''), quote=True)

def icon(name):
    svg = (ROOT / f'src/icons/{name}.svg').read_text()
    svg = re.sub(r'<!--.*?-->', '', svg, flags=re.S)
    return re.sub(r'\s+', ' ', svg.replace('<svg', '<svg aria-hidden="true"', 1)).strip()

# ---------- links ----------
PAGES = [('home', 'index'), ('project', 'project'), ('training', 'training'), ('science', 'citizen-science'),
         ('easy', 'easy-read'), ('news', 'news'), ('partners', 'partners')]
SLUG = dict(PAGES)

def url(lang, page):
    slug = SLUG.get(page, page)          # news articles pass their own slug
    return f'#{lang}-{slug}' if PREVIEW else f'../{lang}/{slug}.html'

def asset(path):
    return path if PREVIEW else f'../{path}'

class Page:
    """Text and shared fragments for one language."""
    def __init__(self, lang):
        self.lang = lang
    def t(self, key):
        if key not in TEXT:
            sys.exit(f'Key "{key}" is missing from website-content.xlsx')
        return pick(TEXT[key], self.lang, key)
    def date(self, d):
        return f'<time datetime="{d}">{d.day} {MONTHS[self.lang][d.month - 1]} {d.year}</time>'
    def emblem(self):
        f, alt = EMBLEM[self.lang], self.t('ui.eu_alt')
        if not (ROOT / 'static/img' / f).exists():
            warnings.append(f'EU emblem {f} is missing, English emblem shown')
            f, alt = EMBLEM['en'], html.escape(TEXT['ui.eu_alt']['en'])
        return f'<img class="eu" src="{asset("img/" + f)}" alt="{alt}">'
    def ulisse(self):
        if (ROOT / 'static/img/ulisse-logo.png').exists():
            return f'<img class="omnia" src="{asset("img/ulisse-logo.png")}" alt="Associazione Ulisse">'
        warnings.append('Logo ulisse-logo.png is missing from static/img, the name is shown instead')
        return '<b>Associazione Ulisse ETS</b>'
    def download(self, key):
        out = []
        for l, name in LANGS.items():
            f = FILES[key].get(l)
            if f and not (ROOT / 'static/downloads' / f).exists():
                sys.exit(f'"{f}" is named in the Files sheet but is not in static/downloads')
            if f:
                size = f'{(ROOT / "static/downloads" / f).stat().st_size / 1e6:.1f} MB'
                note = f'<br>{self.t("ui.draft")}' if f.endswith('-draft.pdf') else ''
                inner = f'{icon("download")}<b lang="{l}">{name}</b><small>PDF, {size}{note}</small>'
                out.append(f'<li><span class="dl">{inner}</span></li>' if PREVIEW else
                           f'<li><a class="dl" href="{asset("downloads/" + f)}" download aria-label="{self.t("ui.download")}, {name}, {size}{note.replace("<br>", ", ")}">{inner}</a></li>')
            else:
                out.append(f'<li><span class="dl soon"><b lang="{l}">{name}</b><small>{self.t("ui.soon")}</small></span></li>')
        return f'<ul class="dls">{"".join(out)}</ul>'
    def news_card(self, n, tag='h3'):
        return (f'<article class="card">{self.date(n["date"])}<{tag}><a href="{url(self.lang, n["slug"])}">'
                f'{pick(n["title"], self.lang, n["slug"])}</a></{tag}>'
                f'<p>{pick(n["body"], self.lang, n["slug"]).split(chr(10))[0]}</p></article>')

WAVES = ('<svg class="waves" viewBox="0 0 1440 150" preserveAspectRatio="none" aria-hidden="true">'
         '<path fill="#0E84B9" d="M0 48C240-10 470-8 760 44s460 46 680-22v128H0z"/>'
         '<path fill="#005A8A" d="M0 86c260-46 480-34 760 6s470 34 680-22v80H0z"/>'
         '<path fill="#063A66" d="M0 122c280-34 500-24 780 4s450 20 660-16v40H0z"/></svg>')

def beach(p):
    t = p.t
    return f'''<svg class="beach" viewBox="0 0 560 560" role="img" aria-label="{t('home.pic_alt')}">
<g fill="none" stroke-width="13" stroke-linecap="round"><path stroke="#CE9239" d="M118 500A273 273 0 0 1 218 14"/><path stroke="#005A8A" d="M342 14a273 273 0 0 1 100 486"/></g>
<clipPath id="c-{p.lang}"><circle cx="280" cy="280" r="244"/></clipPath>
<g clip-path="url(#c-{p.lang})">
<path fill="#F7ECDA" d="M0 0h560v560H0z"/>
<path fill="#EBD3A8" d="M0 0h560v190c-70 34-128-4-196 14s-112 52-186 32S60 226 0 252z"/>
<path fill="#fff" d="M0 0h560v158c-70 34-128-4-196 14s-112 52-186 32S60 194 0 220z"/>
<path fill="#0E84B9" d="M0 0h560v138c-70 34-128-4-196 14s-112 52-186 32S60 174 0 200z"/>
<path fill="#005A8A" d="M0 0h560v78c-80 30-130-6-200 10s-110 44-180 26S60 104 0 128z"/>
<g fill="#CE9239" opacity=".55"><circle cx="96" cy="300" r="4"/><circle cx="112" cy="388" r="5"/><circle cx="455" cy="262" r="4"/><circle cx="474" cy="352" r="5"/><circle cx="300" cy="502" r="4"/><circle cx="190" cy="488" r="4"/><circle cx="402" cy="476" r="4"/></g>
<g transform="translate(-2 -14) rotate(-5 282 366) translate(28 37) scale(.9)">
<g stroke="#CE9239" stroke-width="2.5" stroke-dasharray="7 7"><path d="M282 262v210M146 366h272"/></g>
<rect x="140" y="256" width="284" height="220" rx="6" fill="none" stroke="#8A5C17" stroke-width="13"/>
<g fill="#063A66" transform="translate(43 60) scale(.79)"><path d="M193 272h18v13l8 13v44q0 7-7 7h-20q-7 0-7-7v-44l8-13z"/><path fill="#fff" d="M185 308h34v18h-34z"/><path fill="#3D722E" d="M191 265h22v9h-22z"/></g>
<g><circle cx="351" cy="308" r="20" fill="#3D722E"/><circle cx="351" cy="308" r="12.5" fill="none" stroke="#fff" stroke-width="2.5"/></g>
<path d="M168 424c14-34 36 26 50-6s34 22 46-8" fill="none" stroke="#005A8A" stroke-width="10" stroke-linecap="round"/><path d="M168 424c14-34 36 26 50-6s34 22 46-8" fill="none" stroke="#fff" stroke-width="2.5" stroke-dasharray="4 8"/>
<path fill="#fff" stroke="#005A8A" stroke-width="3" stroke-linejoin="round" d="M322 390q0-14 8-14t8 14h24q0-14 8-14t8 14l6 46q-32 9-68 0z"/>
<g font-size="18" font-weight="700" fill="#16293A" text-anchor="middle"><text x="202" y="357">{t('home.pic_bottle')}</text><text x="351" y="350">{t('home.pic_cap')}</text><text x="212" y="456">{t('home.pic_rope')}</text><text x="350" y="462">{t('home.pic_bag')}</text></g>
</g></g></svg>'''

# ---------- pages ----------
def head(p, title, intro=''):
    return f'<header class="top"><div class="wrap"><h1>{title}</h1>{f"<p class=lead>{intro}</p>" if intro else ""}</div></header>'

def home(p):
    t, u = p.t, lambda x: url(p.lang, x)
    pillar = lambda cls, name, key, ic: f'<div class="{cls}"><div>{icon(ic)}<h2 lang="en">{name}</h2><p>{t(key)}</p></div></div>'
    return f'''<section class="hero"><div class="wrap"><div><h1>{t('home.title')}</h1><p class="lead">{t('home.intro')}</p>
<p class="btns"><a class="btn" href="{u('training')}">{t('home.cta1')}</a><a class="btn line" href="{u('easy')}">{t('home.cta2')}</a></p>{p.emblem()}</div>{beach(p)}</div>{WAVES}</section>
<section class="pillars">{pillar('train', 'Train', 'home.train', 'graduation-cap')}{pillar('include', 'Include', 'home.include', 'handshake')}{pillar('act', 'Act', 'home.act', 'waves')}</section>
<section class="wrap two"><div class="now"><h2>{t('home.now_title')}</h2><p>{t('home.now_text')}</p></div>
<div><h2>{t('home.news_title')}</h2>{''.join(p.news_card(n) for n in NEWS[:2])}<p><a href="{u('news')}">{t('ui.allnews')}</a></p></div></section>'''

def project(p):
    t = p.t
    plan = [('a1', 0, 12), ('a2', 0, 4), ('a3', 4, 3), ('a4', 7, 3), ('a5', 10, 2)]
    s = SHORT[p.lang]
    bars = ''.join(f'<li><span>{t("project." + k)}</span><div class="track"><b style="left:{a / .12:.2f}%;width:{n / .12:.2f}%"></b></div>'
                   f'<small>{s[a]} {2026 if a < 3 else 2027} – {s[a + n - 1]} 2027</small></li>' for k, a, n in plan)
    return head(p, t('project.title'), t('project.intro')) + f'''<div class="wrap">
<section class="two"><div><h2>{t('project.why_title')}</h2><p>{t('project.why')}</p></div><div><h2>{t('project.who_title')}</h2><p>{t('project.who')}</p></div></section>
<section><h2>{t('project.goals_title')}</h2><div class="three"><div class="box train"><h3 lang="en">Train</h3><p>{t('project.goal1')}</p></div><div class="box include"><h3 lang="en">Include</h3><p>{t('project.goal3')}</p></div><div class="box act"><h3 lang="en">Act</h3><p>{t('project.goal2')}</p></div></div></section>
<section><h2>{t('project.plan_title')}</h2><ol class="plan">{bars}</ol></section>
<section><h2>{t('project.facts_title')}</h2><dl><dt>{t('project.f_prog')}</dt><dd>{t('project.f_prog_v')}</dd><dt>{t('footer.number')}</dt><dd>{PROJECT_NO}</dd><dt>{t('project.f_dates')}</dt><dd>{t('project.f_dates_v')}</dd><dt>{t('project.f_coord')}</dt><dd>Associazione Ulisse ETS</dd><dt>{t('project.f_partner')}</dt><dd>Strategic Omnia Research and Technology Development Ltd</dd></dl></section></div>'''

def training(p):
    t = p.t
    unit = lambda k, f, i: (f'<section class="unit"><div><h2>{t("training." + k)}</h2><p>{t(f"training.{k}_text")}</p>{p.download(f)}</div>'
                            f'<div class="box train"><h3>{t("training.act_title")}</h3><ul>' + ''.join(f'<li>{t(f"training.act{i}{n}")}</li>' for n in (1, 2, 3)) + '</ul></div></section>')
    return head(p, t('training.title'), t('training.intro')) + f'''<div class="wrap"><p class="note">{t('training.version')}</p>
{unit('u1', 'unit1', 1)}{unit('u2', 'unit2', 2)}{unit('u3', 'unit3', 3)}
<section class="hb"><h2>{t('training.hb')}</h2><p>{t('training.hb_text')}</p>{p.download('handbook')}</section></div>'''

def science(p):
    t = p.t
    steps = ''.join(f'<li>{icon(i)}<p>{t(f"science.s{n}")}</p></li>' for n, i in enumerate(('map-pin', 'hand', 'shapes', 'clipboard-list'), 1))
    return head(p, t('science.title'), t('science.intro')) + f'''<div class="wrap"><section><h2>{t('science.steps_title')}</h2><ol class="steps">{steps}</ol></section>
<section class="two"><div><h2>{t('science.kit_title')}</h2><ul class="ticks">{''.join(f'<li>{t(f"science.k{n}")}</li>' for n in range(1, 7))}</ul></div>
<div><div class="box act"><h2>{t('science.when_title')}</h2><p>{t('science.when')}</p></div><div class="box train"><h2>{t('science.data_title')}</h2><p>{t('science.data')}</p></div></div></section></div>'''

def easy(p):
    t = p.t
    icons = [('recycle', 'handshake', 'sun'), ('shopping-basket', 'waves', 'fish'), ('book-open', 'search', 'clipboard-list'), ('shopping-bag', 'milk', 'trash-2')]
    body = ''.join(f'<section><h2>{t(f"easy.h{a}")}</h2><ul>' + ''.join(f'<li><span>{icon(i)}</span><p>{t(f"easy.l{a}{b}")}</p></li>' for b, i in enumerate(row, 1)) + '</ul></section>'
                   for a, row in enumerate(icons, 1))
    return head(p, t('easy.title')) + f'<div class="wrap easy">{body}</div>'

def news(p):
    return head(p, p.t('news.title'), p.t('news.intro')) + f'<div class="wrap list">{"".join(p.news_card(n, "h2") for n in NEWS)}</div>'

def article(n):
    def render(p):
        title = pick(n['title'], p.lang, n['slug'])
        photo = f'<img src="{asset("news/" + n["photo"])}" alt="{title}">' if n['photo'] else ''
        body = ''.join(f'<p>{x}</p>' for x in pick(n['body'], p.lang, n['slug']).split('\n') if x.strip())
        return head(p, title) + f'<article class="wrap post{" pic" if photo else ""}"><div>{p.date(n["date"])}{body}<p><a href="{url(p.lang, "news")}">{p.t("ui.allnews")}</a></p></div>{photo}</article>'
    return render

def partners(p):
    t = p.t
    return head(p, t('partners.title'), t('partners.intro')) + f'''<div class="wrap"><section class="two">
<div class="partner"><h2>Associazione Ulisse</h2><p class="role">{t('partners.ulisse_role')}</p><p>{t('partners.ulisse')}</p><p><a href="{ULISSE}">{t('partners.visit')}: associazioneulisse.com</a></p></div>
<div class="partner"><h2>Omnia</h2><p class="role">{t('partners.omnia_role')}</p><p>{t('partners.omnia')}</p><p><a href="{OMNIA}">{t('partners.visit')}: omnia.cy</a></p></div></section>
<section class="box train"><h2>{t('partners.contact_title')}</h2><p>{t('partners.contact')}</p></section></div>'''

RENDER = dict(home=home, project=project, training=training, science=science, easy=easy, news=news, partners=partners)

# ---------- frame ----------
def frame(p, page, body):
    t, top = p.t, page if page in SLUG else 'news'
    nav = ''.join(f'<li><a href="{url(p.lang, k)}"{" aria-current=page" if k == top else ""}>{t("nav." + k)}</a></li>' for k, _ in PAGES)
    langs = ''.join(f'<li><a href="{url(l, page)}" lang="{l}" hreflang="{l}"{" aria-current=true" if l == p.lang else ""}>{n}</a></li>' for l, n in LANGS.items())
    main = f'main-{p.lang}-{SLUG.get(page, page)}' if PREVIEW else 'main'
    skip = '' if PREVIEW else f'<a class="skip" href="#main">{t("ui.skip")}</a>'
    return f'''{skip}<header class="site"><div class="wrap"><a class="logo" href="{url(p.lang, 'home')}"><img src="{asset('img/tia-plast-logo.png')}" alt="{t('ui.logo_alt')}" width="160" height="122"></a>
<div class="tools"><ul class="langs" aria-label="{t('ui.language')}">{langs}</ul><button type="button" class="larger" aria-pressed="false" aria-label="{t('ui.larger')}"><span>{t('ui.larger')}</span><span class="short">A+</span></button><button type="button" class="menu" aria-expanded="false">{t('ui.menu')}</button></div>
<nav aria-label="{t('ui.menu')}"><ul>{nav}</ul></nav></div></header>
<main id="{main}">{body}</main>
<footer>{WAVES}<div class="wrap"><div class="logos">{p.emblem()}{p.ulisse()}<img class="omnia" src="{asset('img/omnia-logo.png')}" alt="Omnia"></div>
<p>{t('footer.disclaimer')}</p><p>{t('footer.number')}: {PROJECT_NO}</p></div></footer>'''

ROBOTS = '<meta name="robots" content="noindex">' if DRAFT else ''
DESC = {l: pick(TEXT['home.intro'], l, 'home.intro') for l in LANGS}
def document(lang, title, body, css, js, extra=''):
    return f'''<!DOCTYPE html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>{ROBOTS}{extra}
<link rel="stylesheet" href="{css}"></head><body>{body}<script src="{js}"></script></body></html>'''

def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / 'static', OUT, ignore=shutil.ignore_patterns('downloads') if PREVIEW else None)
    for f in ('style.css', 'site.js'):
        shutil.copy(ROOT / 'src' / f, OUT / f)
    everything = [(k, RENDER[k]) for k, _ in PAGES] + [(n['slug'], article(n)) for n in NEWS]
    views = []
    for lang in LANGS:
        p = Page(lang)
        for key, render in everything:
            slug = SLUG.get(key, key)
            name = p.t('nav.' + key) if key in SLUG else pick(next(n for n in NEWS if n['slug'] == key)['title'], lang, key)
            title = 'TIA-PLAST' if key == 'home' else f'{name} | TIA-PLAST'
            content = frame(p, key, render(p))
            if PREVIEW:
                views.append(f'<div class="view" id="{lang}-{slug}" lang="{lang}" data-title="{title}"{"" if (lang, key) == ("en", "home") else " hidden"}>{content}</div>')
            else:
                alt = ''.join(f'<link rel="alternate" hreflang="{l}" href="../{l}/{slug}.html">' for l in LANGS)
                f = OUT / lang / f'{slug}.html'
                f.parent.mkdir(exist_ok=True)
                f.write_text(document(lang, title, content, '../style.css', '../site.js', f'<meta name="description" content="{DESC[lang]}">{alt}'), encoding='utf-8')
    if PREVIEW:
        about = ('<meta name="claude:search" content="Draft website for TIA-PLAST, an Erasmus+ project on plastic pollution and adult education. Seven pages in English, Greek and Italian: home, project, training material, citizen science, easy read, news, partners. White, navy and sea blue with waves and a drawing of a beach survey.">')
        (OUT / 'index.html').write_text(document('en', 'TIA-PLAST website', ''.join(views), 'style.css', 'site.js', about), encoding='utf-8')
    else:
        (OUT / 'index.html').write_text(f'''<!DOCTYPE html><html lang="en"><head>{ROBOTS}<meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>TIA-PLAST</title>
<script>var l=(navigator.language||'en').slice(0,2);location.replace((l==='el'||l==='it'?l:'en')+'/index.html')</script></head>
<body><p><a href="en/index.html">English</a> | <a href="el/index.html">Ελληνικά</a> | <a href="it/index.html">Italiano</a></p></body></html>''', encoding='utf-8')
    print(f'{len(everything) * len(LANGS)} pages written to {OUT.name}/')
    for w in dict.fromkeys(warnings):
        print('  check:', w)

main()
