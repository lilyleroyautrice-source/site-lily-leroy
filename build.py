# -*- coding: utf-8 -*-
"""Générateur du site Lily Leroy.
Usage : python3 build.py            (date du jour)
        python3 build.py 2027-01-05 (simuler une autre date)
Source des livres : donnees/livres.json — textes du site : textes.py
"""
import json, os, sys, datetime, html, shutil, re, hashlib
from textes import LANGS, MOIS, GENRES, ACCROCHES_SERIES, ENVIES, T, BIO_COURTE, BIO_LONGUE, BANDEAU, ROMANCE_DE

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE_URL = 'https://lilyleroyromance.com'
CONTACT = 'contact@lilyleroyromance.com'
RESEAUX = [('Instagram', 'https://www.instagram.com/lilyleroy.autrice/'),
           ('TikTok', 'https://www.tiktok.com/@romancebylilyleroy'),
           ('Facebook', 'https://www.facebook.com/lilyleroy.autrice/'),
           ('Amazon', 'https://www.amazon.fr/stores/Lily-LEROY/author/B0DC46FVGH')]
# Formulaires MailerLite : une URL d'action par langue (chaque formulaire est relié à son groupe).
#   fr -> groupe « LILYLEROY - français », en -> groupe anglais, es -> groupe espagnol
MAILERLITE_ACTION = {'fr': 'https://assets.mailerlite.com/jsonp/1712252/forms/207033659820082191/subscribe', 'en': '', 'es': ''}
def _v(f):
    return hashlib.md5(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), f), 'rb').read()).hexdigest()[:8]
V_CSS = _v('assets/style.css'); V_JS = _v('assets/site.js')
# Langues visibles : passer à True quand les livres traduits seront prêts.
AFFICHER_LANGUES = False
MAJ_LEGALES = datetime.date(2026, 12, 19)  # date de dernière mise à jour des mentions légales
TODAY = datetime.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else datetime.date.today()

DATA = json.load(open(os.path.join(ROOT, 'donnees', 'livres.json'), encoding='utf-8'))
SERIES = DATA['series']
SL = {s['slug']: s for s in SERIES}
e = lambda s: html.escape(s or '', quote=True)
GENERATED = []

# ---------- statut calculé selon la date ----------
for s in SERIES:
    for b in s['books']:
        d = datetime.date.fromisoformat(b['date']) if b.get('date') else None
        b['_d'] = d
        if b.get('asin') and d and d <= TODAY:
            b['st'] = 'disponible'
        elif b.get('asin'):
            b['st'] = 'precommande'
        else:
            b['st'] = 'a-paraitre'

def gcol(s): return GENRES[s['genre']][3]
def glab(s, L): return GENRES[s['genre']][LANGS.index(L)]
def fdate(d, L, jour=True):
    if not d: return ''
    m = MOIS[L][d.month - 1]
    if not jour: return f'{m} {d.year}' if L != 'en' else f'{m} {d.year}'
    if L == 'en': return f'{m} {d.day}, {d.year}'
    if L == 'es': return f'{d.day} de {m} de {d.year}'
    return f"{'1er' if d.day == 1 else d.day} {m} {d.year}"
def month_of(s): return datetime.date.fromisoformat(s['month'] + '-01') if s.get('month') else None

def serie_status(s):
    sts = [b['st'] for b in s['books'] if not b.get('bonus')]
    if all(x == 'disponible' for x in sts): return 'disponible'
    if any(x == 'disponible' for x in sts): return 'en_cours'
    if any(x == 'precommande' for x in sts): return 'precommande'
    return 'a_paraitre'

def amazon(b): return f"https://www.amazon.fr/dp/{b['asin']}" if b.get('asin') else None

# ---------- chemins ----------
def page_path(L, name):  # name like 'index.html' or 'serie/x.html'
    return name if L == 'fr' else f'{L}/{name}'
def rel(frm, to):
    d = os.path.dirname(frm)
    r = os.path.relpath(to, d or '.')
    return r
def url_of(L, name):
    p = page_path(L, name)
    p = re.sub(r'(^|/)index\.html$', r'\1', p)
    return f'{SITE_URL}/{p}'

# ---------- morceaux communs ----------
ICONES = {
 'Lettre': '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3.5 6.5 12 13l8.5-6.5"/>',
 'Cadeau': '<rect x="3.5" y="9" width="17" height="11" rx="1"/><path d="M2.5 9h19M12 9v11"/><path d="M12 9c-1.5-3.5-6-4-6-1.5S10 9 12 9zM12 9c1.5-3.5 6-4 6-1.5S14 9 12 9z"/>',
 'Livres': '<path d="M4 5.5C6.5 4 9.5 4 12 6c2.5-2 5.5-2 8-.5V19c-2.5-1.5-5.5-1.5-8 .5-2.5-2-5.5-2-8-.5z"/><path d="M12 6v13.5"/>',
 'Instagram': '<rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="0.6"/>',
 'TikTok': '<path d="M14 3v11.5a3.5 3.5 0 1 1-3.5-3.5"/><path d="M14 3c.6 2.6 2.4 4.3 5 4.6"/>',
 'Facebook': '<path d="M15 3h-2.5A3.5 3.5 0 0 0 9 6.5V21"/><path d="M6 11h8"/>',
 'Amazon': '<path d="M14.5 13.2V8.6c0-1.9-1.2-3-3.3-3-1.6 0-2.9.8-3.3 2.1"/><path d="M14.5 10.4c-3.6 0-6.6.7-6.6 3.1 0 1.4 1 2.2 2.4 2.2 2.2 0 4.2-1.6 4.2-4.5"/><path d="M14.5 13.4c0 1.1.4 1.9 1.3 2.4"/><path d="M4 18.2c4.6 2.7 11 2.9 16 .2"/><path d="M17.6 17.2l2.6.9-.6 2.6"/>',
}
LOSANGE = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24"><polygon points="5.5,2 18.5,2 24,8 12,23 0,8" fill="#FE2678"/></svg>'
ICO_LIVRE = '<svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M4 21V5"/><path d="M8 7h7"/></svg>'
ICO_CASQUE = '<svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M4 15v-3a8 8 0 0 1 16 0v3"/><rect x="3" y="14" width="4" height="6" rx="1.5"/><rect x="17" y="14" width="4" height="6" rx="1.5"/></svg>'

def head(L, path, title, desc, img=None, alt_name=None):
    a = lambda p: rel(path, p)
    t = T[L]
    alts = ''
    if alt_name and AFFICHER_LANGUES:
        for L2 in LANGS:
            alts += f'<link rel="alternate" hreflang="{L2}" href="{url_of(L2, alt_name)}">'
        alts += f'<link rel="alternate" hreflang="x-default" href="{url_of("fr", alt_name)}">'
    og_img = f"{SITE_URL}/{img}" if img else f"{SITE_URL}/assets/partage.jpg"
    full = title if title.startswith('Lily Leroy') else f'{title} · Lily Leroy'
    return f'''<!doctype html>
<html lang="{L}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(full)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url_of(L, alt_name) if alt_name else SITE_URL + '/' + path}">
{alts}
<meta property="og:title" content="{e(full)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:image" content="{og_img}">
<meta property="og:type" content="website">
<meta name="theme-color" content="#000000">{"" if AFFICHER_LANGUES or L == "fr" else chr(10) + '<meta name="robots" content="noindex">'}
<link rel="icon" href="{rel(path, 'favicon.ico')}" sizes="48x48">
<link rel="icon" type="image/png" href="{a('assets/favicon-96.png')}" sizes="96x96">
<link rel="apple-touch-icon" href="{a('assets/apple-touch-icon.png')}">
<link rel="preload" href="{a('assets/polices/pinyon-script-latin-400-normal.woff2')}" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{a('assets/style.css')}?v={V_CSS}">
<script defer src="https://cloud.umami.is/script.js" data-website-id="0181445d-a4b9-4a93-b435-0ca3c8872bce" data-domains="lilyleroyromance.com"></script>
</head>
<body>
<a class="saut" href="#contenu">{t['skip']}</a>
'''

def header(L, path, current, alt_name):
    t = T[L]; a = lambda p: rel(path, page_path(L, p))
    def cur(k): return ' aria-current="page"' if k == current else ''
    langs = ''
    langnav = ''
    for L2 in LANGS:
        href = rel(path, page_path(L2, alt_name or 'index.html'))
        c = ' aria-current="true"' if L2 == L else ''
        langs += f'<a href="{href}" lang="{L2}" hreflang="{L2}"{c}>{L2.upper()}</a>'
    if AFFICHER_LANGUES:
        langnav = f'''<nav class="langues" aria-label="{t['nav_lang']}"><svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#6B625C" stroke-width="1.7" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M3 12h18"/><path d="M12 3a14 14 0 0 1 0 18"/><path d="M12 3a14 14 0 0 0 0 18"/></svg>{langs}</nav>'''
    return f'''<header class="entete">
<div class="wrap">
<a class="logo" href="{a('index.html')}" aria-label="{t['home_label']}"><img src="{rel(path, 'assets/couronne.png')}" alt="" width="96" height="96"><span class="nom"><span class="ligne"><b>Lily</b><i>LEROY</i></span><span class="sig">{t['sig_a']} <em>{t['sig_b']}</em></span></span></a>
<form class="cherche" role="search" action="{a('recherche.html')}" method="get">
<svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#6B625C" stroke-width="1.8" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>
<label for="q-tete" class="sr">{t['search_label']}</label>
<input id="q-tete" name="q" type="search" placeholder="{e(t['search_ph'])}">
</form>
<div class="nav-droite">
<nav class="nav" aria-label="{t['nav_main']}">
<a href="{a('index.html')}"{cur('home')}>{t['nav_home']}</a>
<a href="{a('livres.html')}"{cur('books')}>{t['nav_books']}</a>
<a href="{a('a-propos.html')}"{cur('about')}>{t['nav_about']}</a>
<a href="{a('epilogues-etendus.html')}"{cur('club')}>{t['nav_epi']}</a>
</nav>
{langnav}
</div>
</div>
</header>
<main id="contenu">
'''

def club_form(L, path, sfx=''):
    t = T[L]
    conf = rel(path, 'confidentialite.html')
    ml = MAILERLITE_ACTION.get(L, '')
    action = ml or '#'
    return f'''<form class="form-club" action="{action}" method="post" data-actif="{'1' if ml else '0'}" data-msg="{e(t['club_bientot'])}" data-coche="{e(t['club_coche'])}" data-merci="{e(t['club_merci'])}" data-erreur="{e(t['club_erreur'])}">
<input type="hidden" name="ml-submit" value="1"><input type="hidden" name="anticsrf" value="true">
<label for="prenom-club{sfx}" class="sr">{t['club_prenom']}</label>
<input id="prenom-club{sfx}" name="fields[name]" type="text" autocomplete="given-name" placeholder="{t['club_prenom']}">
<label for="email-club{sfx}" class="sr">{t['club_email']}</label>
<input id="email-club{sfx}" name="fields[email]" type="email" required autocomplete="email" placeholder="{t['club_email']}">
<button type="submit">{t['club_bouton']}</button>
<label class="ok"><input type="checkbox" name="consentement" required> <span>{t['club_consent'].format(conf=conf)}</span></label>
<p class="msg" role="status" aria-live="polite"></p>
</form>'''

def club_popup(L, path):
    t = T[L]
    return f'''<dialog class="popup-club club" aria-labelledby="popup-titre">
<button type="button" class="fermer" aria-label="{t['fermer']}">×</button>
<img src="{rel(path, 'assets/couronne.png')}" alt="" width="72" height="72">
<h2 id="popup-titre" class="script" tabindex="-1" autofocus>{t['club_titre']}</h2>
{club_form(L, path, '-popup')}
</dialog>
'''

def popup_rdd(L, path):
    t = T[L]
    lien = rel(path, page_path(L, 'livres.html')) + '#dimanche'
    return f'''<dialog class="popup-rdd" tabindex="-1" aria-label="{e(BANDEAU[L]['titre'])}">
<button type="button" class="fermer" aria-label="{t['fermer']}">×</button>
{bandeau(L, path)}
<div class="popup-actions"><a class="btn rose" href="{lien}">{t['decouvrir_rdd']}</a></div>
</dialog>
'''

def reseaux_html(taille=26):
    return ''.join(f'<a href="{u}" aria-label="{n}" title="{n}" target="_blank" rel="noopener"><svg aria-hidden="true" width="{taille}" height="{taille}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">{ICONES[n]}</svg></a>' for n, u in RESEAUX)

LOGO_H = 112
def club(L, path, logo=False):
    t = T[L]
    titre = (f'<h2 id="club-titre" class="club-logo"><img src="{rel(path, "assets/logo-clair.png")}" alt="Lily Leroy – La romance en tous genres" width="440" height="{LOGO_H}"></h2>'
             if logo else f'<h2 id="club-titre" class="script">{t["club_titre"]}</h2>')
    return f'''<section id="club" class="club" aria-labelledby="club-titre">
<div class="in">
{titre}
<p class="club-txt">{t['club_accroche']}</p>
{club_form(L, path)}
<a class="club-mail" href="mailto:{CONTACT}">{CONTACT}</a>
<div class="club-reseaux">{reseaux_html()}</div>
</div>
</section>
'''

def footer(L, path):
    t = T[L]
    return f'''</main>
<footer class="pied">
<div class="wrap">
<span class="nom" aria-label="Lily Leroy"><b>Lily</b><i>LEROY</i></span>
<span>{t['pied_amazon']}</span>
<span class="droite"><span class="liens"><a href="{rel(path, 'mentions-legales.html')}">{t['mentions']}</a> · <a href="{rel(path, 'confidentialite.html')}">{t['confidentialite']}</a> · <a href="mailto:{CONTACT}">{t['contact']}</a> · © {TODAY.year} Lily Leroy</span></span>
</div>
</footer>
<script src="{rel(path, 'assets/site.js')}?v={V_JS}" defer></script>
</body>
</html>
'''

def write(path, content):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full) or ROOT, exist_ok=True)
    with open(full, 'w', encoding='utf-8') as f:
        f.write(content)
    GENERATED.append(path)

# ---------- couverture ----------
def cover(path, s, b, L, href=None, leg=None, blank=False, eager=False):
    t = T[L]
    if b.get('cover'):
        alt = f"{b['title']}" + (f" – {b['subtitle']}" if b.get('subtitle') else '')
        img = f'<img src="{rel(path, b["cover"])}" alt="{e(alt)}" width="600" height="960"{"" if eager else " loading=\"lazy\""}>'
    else:
        img = f'<span class="vide" role="img" aria-label="{e(b["title"])}"><b>{e(b["title"])}</b><small>LILY LEROY</small></span>'
    inner = f'<span class="cadre">{img}</span>' + (f'<span class="leg">{leg}</span>' if leg else '')
    style = f' style="--c:{gcol(s)}"'
    if href:
        ext = ' target="_blank" rel="noopener"' if blank else ''
        return f'<a class="couv" href="{href}"{ext}{style}>{inner}</a>'
    return f'<div class="couv"{style}>{inner}</div>'

def livre3d(path, s, b, href, leg):
    alt = b['title'] + (f" – {b['subtitle']}" if b.get('subtitle') else '')
    img = (f'<img src="{rel(path, b["cover"])}" alt="{e(alt)}" width="600" height="960">' if b.get('cover')
           else f'<span class="vide"><b>{e(b["title"])}</b><small>LILY LEROY</small></span>')
    return f'<a class="l3d" href="{href}"><span class="scene"><span class="livre">{img}</span></span><span class="leg">{leg}</span></a>'

def serie_href(path, L, s, b=None):
    h = rel(path, page_path(L, f"serie/{s['slug']}.html"))
    return h  # toujours en haut de la page de la série (bannière visible)

def statut_label(s, L):
    t = T[L]; st = serie_status(s)
    lab = t['serie_complete'] if st == 'disponible' else t[st]
    if st == 'a_paraitre' and s.get('month'):
        lab += ' · ' + fdate(month_of(s), L, jour=False)
    if st == 'a_paraitre' and s['format'] == 'saga':
        pass
    return lab, st in ('disponible', 'en_cours', 'precommande')

def banniere(path, s, L, kicker, title_tag='h1', sous=''):
    bg = f" style=\"--c:{gcol(s)};background-image:url('{rel(path, s['banner'])}')\"" if s.get('banner') else f' style="--c:{gcol(s)}"'
    return f'''<section class="banniere"{bg}>
<div class="wrap"><div class="cartouche">
<span class="sur">{kicker}</span>
<{title_tag} class="titre">{e(s['name'])}</{title_tag}>
{f'<span class="sous">{sous}</span>' if sous else ''}
</div></div>
</section>
'''

ICO_HORLOGE = '<svg aria-hidden="true" width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="#FE2678" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9.5"/><path d="M12 6.5V12l-3.5 2"/></svg>'
ICO_OUVERT = '<svg aria-hidden="true" width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="#FE2678" stroke-width="1.7" stroke-linejoin="round"><path d="M12 7C10 5.3 6.5 4.6 2.5 5v13.5c4-.4 7.5.3 9.5 2 2-1.7 5.5-2.4 9.5-2V5c-4-.4-7.5.3-9.5 2z"/><path d="M12 7v13.5"/></svg>'
ICO_COEUR = '<svg aria-hidden="true" width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="#FE2678" stroke-width="1.7" stroke-linejoin="round"><path d="M12 21C7 17 2.5 13.4 2.5 8.6A5 5 0 0 1 12 6.3a5 5 0 0 1 9.5 2.3C21.5 13.4 17 17 12 21z"/></svg>'

# ordre des paires de carrés (gauche, droite), qui défilent à chaque tour
PAIRES = [('bratva-volkov', 'delta-force'), ('cowboys-dawson', 'monster-havens'), ('summer-loves', 'wolves-de-toronto')]

def bandeau(L, path):
    b = BANDEAU[L]; i = LANGS.index(L)
    def carre(slug):
        s = SL[slug]
        return (f'<a class="br-carre" href="{serie_href(path, L, s)}" style="--c:{gcol(s)}" title="{e(ROMANCE_DE[slug][i])} · {e(s["name"])}">'
                f'<img src="{rel(path, "assets/carres/" + slug + ".jpg")}" alt="{e(ROMANCE_DE[slug][i])} · {e(s["name"])}" width="640" height="640" loading="lazy"></a>')
    centres = [
        f'<div class="br-txt"><span class="br-titre">{b["titre_html"]}</span><span class="br-l">{e(b["l1"])}</span></div>',
        f'<div class="br-txt br-icones"><span>{ICO_HORLOGE}{e(b["i1"])}</span><span>{ICO_OUVERT}{e(b["i2"])}</span><span>{ICO_COEUR}{e(b["i3"])}</span></div>',
        f'<div class="br-txt"><span class="br-grand">{e(b["l2a"])}</span><span class="br-grand rose">{e(b["l2b"])}</span></div>',
    ]
    tpl = lambda lst: ''.join(f'<template>{x}</template>' for x in lst)
    g0, d0 = PAIRES[0]
    lien = rel(path, page_path(L, 'livres.html')) + '#dimanche'
    return f'''<section class="bandeau-rdd" aria-label="{e(b['titre'])}">
<div class="wrap br-rang">
<div class="br-cellule br-gauche"><div class="br-prisme"><div class="br-face br-avant">{carre(g0)}</div><div class="br-face br-dessous"></div></div>{tpl([carre(g) for g, d in PAIRES])}</div>
<a class="br-cellule br-centre" href="{lien}"><div class="br-prisme"><div class="br-face br-avant">{centres[0]}</div><div class="br-face br-dessous"></div></div>{tpl(centres)}</a>
<div class="br-cellule br-droite"><div class="br-prisme"><div class="br-face br-avant">{carre(d0)}</div><div class="br-face br-dessous"></div></div>{tpl([carre(d) for g, d in PAIRES])}</div>
</div>
</section>
'''

# ---------- pages ----------
def featured_series():
    m = TODAY.replace(day=1)
    dims = [s for s in SERIES if s['format'] == 'dimanche']
    for s in dims:
        if month_of(s) == m: return s
    fut = [s for s in dims if month_of(s) > m]
    return fut[0] if fut else dims[-1]

CARTE = json.load(open(os.path.join(ROOT, 'donnees', 'carte.json'), encoding='utf-8'))

def carte_monde(L, path):
    # Carte « Où partir ce soir ? » : un point par série (romances du dimanche),
    # un point par livre pour les sagas et les séries qui changent de lieu.
    items = []
    for s in SERIES:
        par_livre = s['format'] != 'dimanche' or len({lieu_de(s, b) for b in s['books']}) > 1
        groupes = [(b, [b]) for b in s['books']] if par_livre else [(s['books'][0], s['books'])]
        for b, livres in groupes:
            lieu = lieu_de(s, b)
            if lieu not in CARTE['lieux']:
                continue
            x, y = CARTE['lieux'][lieu]
            couv = next((x_['cover'] for x_ in livres if x_.get('cover')), None)
            items.append({'x': x, 'y': y, 'c': gcol(s), 'l': lieu,
                          'n': b['title'] if par_livre else s['name'],
                          'sub': (s['name'] if par_livre else glab(s, L)) + (' · tome ' + str(b['n']) if par_livre and s['format'] != 'dimanche' else ''),
                          'g': glab(s, L),
                          'img': rel(path, couv) if couv else '',
                          'h': rel(path, page_path(L, f"serie/{s['slug']}.html"))})
    data = json.dumps(items, ensure_ascii=False).replace('</', '<\\/')
    W, H = CARTE['w'], CARTE['h']
    ile = (CARTE['lieux'].get('Monster Havens, monde imaginaire') or [0, 0])
    return f'''<section class="bloc bord-haut" aria-labelledby="carte-t"><div class="wrap" style="display:flex;flex-direction:column;gap:22px">
<h2 id="carte-t" class="titre-script">Où partir ce soir ?</h2>
<p class="carte-i">Choisissez votre romance selon la destination : cliquez sur un point pour découvrir les histoires qui s’y déroulent.</p>
<div class="carte-monde" data-carte>
<div class="carte-vues" role="group" aria-label="Zoom"><button type="button" data-vue="0 0 {W} {H}" aria-pressed="true">Monde</button><button type="button" data-vue="85 55 340 170" aria-pressed="false">Amérique du Nord</button><button type="button" data-vue="437 84 180 90" aria-pressed="false">Europe</button></div>
<div class="carte-cadre"><svg class="carte-svg" viewBox="0 0 {W} {H}" role="img" aria-label="Carte du monde des lieux de mes romances">
<image href="{rel(path, 'assets/carte-fond.svg')}" x="0" y="0" width="{W}" height="{H}"/>
<g class="carte-ile" transform="translate({ile[0]} {ile[1]})"><path d="M-14 2c2-7 9-10 15-8s11 1 13 5-1 9-6 10-6 4-12 3-12-4-10-10z" fill="#3a3235" stroke="#5a4c52" stroke-width=".6"/><text x="0" y="22" text-anchor="middle">Quelque part, ailleurs…</text></g>
<g class="carte-pts"></g></svg>
<div class="carte-pop" hidden></div></div>
<script type="application/json" class="carte-data">{data}</script>
</div></div></section>
'''

def page_index(L):
    t = T[L]; path = page_path(L, 'index.html')
    f = featured_series(); i = LANGS.index(L)
    out = head(L, path, 'Lily Leroy · ' + {'fr': 'Romance', 'en': 'Romance author', 'es': 'Novela romántica'}[L], t['site_desc'], alt_name='index.html')
    out += header(L, path, 'home', 'index.html')
    books = [b for b in f['books'] if not b.get('bonus')]
    grid = 'grille5' if len(books) == 5 else 'grille4'
    covs = ''.join(livre3d(path, f, b, serie_href(path, L, f, b),
                         f"<strong>{e(b['title'])}</strong>{t['dimanche']} {fdate(b['_d'], L)}" if b['_d'] else f"<strong>{e(b['title'])}</strong>") for b in books)
    out += f'''<section class="bloc"><div class="wrap vedette">
<div class="txt">
<p class="kicker">{t['romance_du_mois']}</p>
<h1 style="margin:0;font-family:var(--serif);font-weight:500;font-size:clamp(38px,5vw,52px);line-height:1.05">{e(f['name'])}</h1>
<p>{e(ACCROCHES_SERIES[f['slug']][i])}</p>
<div class="boutons"><a class="btn" href="{serie_href(path, L, f)}">{t['decouvrir_serie']}</a><a class="btn ligne" href="#club">{t['rejoindre_club']}</a></div>
<p class="genre-mois"><span>{e(glab(f, L))}</span> · {t['une_novella']}</p>
</div>
<div class="couvs livres3d {grid}">{covs}</div>
</div></section>
'''
    # deux façons
    out += f'''<section class="bloc section-creme" aria-labelledby="deux"><div class="wrap" style="display:flex;flex-direction:column;gap:28px">
<h2 id="deux" class="titre-script">{t['deux_facons']}</h2>
<div class="deux">
<a href="{rel(path, page_path(L, 'livres.html'))}#dimanche"><span class="k">{t['novellas']}</span><span class="s">{t['rdd']}</span><span class="d">{t['rdd_desc']}</span><span class="l">{t['voir_novellas']}</span></a>
<a href="{rel(path, page_path(L, 'livres.html'))}#sagas"><span class="k">{t['romans']}</span><span class="s">{t['sagas']}</span><span class="d">{t['sagas_desc']}</span><span class="l">{t['voir_romans']}</span></a>
</div></div></section>
'''
    out += carte_monde(L, path)
    # prochains dimanches
    up = sorted([(b['_d'], s, b) for s in SERIES if s['format'] == 'dimanche' for b in s['books'] if b['_d'] and b['_d'] >= TODAY], key=lambda x: x[0])[:6]
    if up:
        cards = ''.join(cover(path, s, b, L, serie_href(path, L, s, b), f"<strong>{e(b['title'])}</strong>{fdate(d, L)}") for d, s, b in up)
        out += f'''<section class="bloc bord-haut" aria-labelledby="prochains"><div class="wrap" style="display:flex;flex-direction:column;gap:28px">
<h2 id="prochains" class="titre-script">{t['prochaines']}</h2>
<div class="prochaines">{cards}</div>
<a class="btn ligne" style="align-self:center" href="{rel(path, page_path(L, 'programme.html'))}">{t['voir_programme']}</a>
</div></section>
'''
    # bio courte
    bio = ''.join(f'<p>{e(p)}</p>' for p in BIO_COURTE[L])
    out += f'''<section class="bloc bord-haut" aria-labelledby="qui"><div class="wrap bio-courte">
<img src="{rel(path, 'assets/couronne.png')}" alt="" width="120" height="120" style="width:120px;margin:0 auto">
<div class="txt"><h2 id="qui" class="script" style="margin:0 0 16px;font-size:52px">{t['qui_suis_je']}</h2>{bio}
<a class="btn ligne" href="{rel(path, page_path(L, 'a-propos.html'))}">{t['lire_suite']}</a></div>
</div></section>
'''
    out += club(L, path) + popup_rdd(L, path) + footer(L, path)
    write(path, out)

def page_livres(L):
    t = T[L]; path = page_path(L, 'livres.html')
    out = head(L, path, t['mes_livres'], t['site_desc'], alt_name='livres.html')
    out += header(L, path, 'books', 'livres.html')
    tabs = ''
    for tid, k, lab, desc in [('dimanche', t['novellas'], t['rdd'], t['rdd_desc']), ('sagas', t['romans'], t['sagas'], t['sagas_desc'])]:
        sel = 'true' if tid == 'dimanche' else 'false'
        tabs += f'''<button type="button" role="tab" class="onglet" id="tab-{tid}" aria-controls="panneau-{tid}" aria-selected="{sel}" data-tab="{tid}" data-on="{e(t['vous_etes_ici'])}" data-off="{e(t['cliquez'])}">
<span class="k">{k}</span><span class="s">{lab}</span><span class="d">{desc}</span><span class="cta">{t['vous_etes_ici'] if sel == 'true' else t['cliquez']}</span></button>'''

    def groups(fmt):
        out = ''; order = []
        for s in SERIES:
            if s['format'] == fmt and s['genre'] not in order: order.append(s['genre'])
        for g in order:
            col = GENRES[g][3]; lab = GENRES[g][LANGS.index(L)]
            rows = ''
            for s in [x for x in SERIES if x['format'] == fmt and x['genre'] == g]:
                sl, on = statut_label(s, L)
                books = s['books']
                grid = 'grille5' if len(books) >= 5 else 'grille4'
                covs = ''.join(cover(path, s, b, L, serie_href(path, L, s, b)) for b in books)
                rows += f'''<div class="ligne-serie">
<div class="nom"><a href="{serie_href(path, L, s)}">{e(s['name'])}</a><span class="statut{' on' if on else ''}">{sl}</span><a class="voir" href="{serie_href(path, L, s)}">{t['voir_serie']}</a></div>
<div class="couvs {grid}">{covs}</div>
</div>'''
            out += f'<div class="genre" data-genre="{e(g)}" style="--c:{col}"><h2>{e(lab)}</h2>{rows}</div>\n'
        return out

    envies = ''
    for eid, gs, *labs in ENVIES:
        lab, hint = labs[LANGS.index(L)]
        envies += f'<button type="button" class="envie" aria-pressed="{"true" if eid == "tout" else "false"}" data-genres="{e("|".join(gs) if gs else "")}"><b>{e(lab)}</b><small>{e(hint)}</small></button>'

    out += f'''<section class="bloc"><div class="wrap" style="display:flex;flex-direction:column;gap:40px">
<div style="display:flex;flex-direction:column;align-items:center;gap:10px;text-align:center">
<h1 class="script" style="margin:0;font-size:clamp(56px,9vw,80px)">{t['mes_livres']}</h1>
<p style="margin:0;font-size:18px">{t['deux_facons_choix']} <span style="color:var(--rose);font-weight:400">{t['choisissez']}</span></p>
</div>
<div class="onglets" role="tablist" aria-label="{t['mes_livres']}">{tabs}</div>

<div id="panneau-dimanche" role="tabpanel" aria-labelledby="tab-dimanche" style="display:flex;flex-direction:column;gap:44px">
<div class="intro-onglet"><p>{t['rdd_intro']}</p><a class="btn" href="{rel(path, page_path(L, 'programme.html'))}">{t['voir_le_programme']}</a></div>
<div style="display:flex;flex-direction:column;gap:16px">
<h2 class="titre-script" style="font-size:clamp(40px,6vw,54px)">{t['envie']}</h2>
<div class="envies">{envies}</div>
<p class="aucune" hidden style="text-align:center;color:var(--doux)">{t['aucune_envie']}</p>
</div>
{groups('dimanche')}
</div>

<div id="panneau-sagas" role="tabpanel" aria-labelledby="tab-sagas" hidden style="display:flex;flex-direction:column;gap:44px">
<div class="intro-onglet"><p>{t['sagas_intro']}</p><a class="btn" href="{rel(path, page_path(L, 'programme-sagas.html'))}">{t['voir_le_programme']}</a></div>
{groups('saga')}
</div>
</div></section>
'''
    out += club(L, path) + footer(L, path)
    write(path, out)

def page_serie(L, s):
    t = T[L]; name = f"serie/{s['slug']}.html"; path = page_path(L, name); i = LANGS.index(L)
    desc = ACCROCHES_SERIES[s['slug']][i]
    first_cover = next((b['cover'] for b in s['books'] if b.get('cover')), None)
    out = head(L, path, s['name'], desc, img=first_cover, alt_name=name)
    out += header(L, path, 'books', name)
    n = len([b for b in s['books'] if not b.get('bonus')])
    sl, _ = statut_label(s, L)
    kind = t['rdd'] if s['format'] == 'dimanche' else t['sagas']
    out += banniere(path, s, L, f"{e(glab(s, L))} · {kind}", 'h1', f"{n} {t['romances']} · {n} {t['histoires_indep']} · {sl}")
    ref = next((b for b in s['books'] if b.get('savoir')), None)
    infos = ''
    if ref:
        sav = [x for x in ref['savoir'] if 'écart' not in x.lower() or True]
        # retirer les détails propres à un tome (écart d'âge précis…)
        sav = [re.sub(r",? ?écart d'âge de \d+ ans entre deux adultes consentants", '', x) for x in sav]
        lis = ''.join(f'<li>{e(x)}</li>' for x in sav)
        fans = ref.get('fans', '')
        fans_txt = re.sub(r'^Parfait pour les fans de\s*', '', fans).rstrip('.')
        fans_txt = fans_txt[:1].upper() + fans_txt[1:]
        infos = f'''<div class="infos" style="--c:{gcol(s)}">
<div class="carte"><span class="etiquette">{t['a_savoir']}</span><ul lang="fr">{lis}</ul></div>
{f'<div class="carte"><span class="etiquette" style="color:var(--doux)">{t["parfait_pour"]}</span><p lang="fr">{e(fans_txt)}.</p></div>' if fans_txt else ''}
</div>'''
    back = rel(path, page_path(L, 'livres.html')) + ('#sagas' if s['format'] == 'saga' else '#dimanche')
    out += f'''<section class="bloc" style="padding-bottom:40px"><div class="wrap" style="max-width:900px;display:flex;flex-direction:column;gap:24px">
<a class="retour" href="{back}">{t['retour_livres']}</a>
<p class="phrase">{e(desc)}</p>
<p style="margin:0;text-align:center;color:var(--doux);font-size:15px">{t['chaque_tome'] if s['format'] == 'dimanche' else t['chaque_tome_saga']}</p>
{infos}
</div></section>
<section aria-label="{e(s['name'])}" style="padding-bottom:64px"><div class="wrap" style="max-width:1100px;display:flex;flex-direction:column;gap:28px">
'''
    for b in s['books']:
        num = t['bonus'] if b.get('bonus') else f"{t['tome']} {b['n']}"
        if b['st'] == 'disponible':
            date = f"{t['sorti_le']} {fdate(b['_d'], L)}" if b['_d'] else ''
        elif b['_d']:
            date = f"<b>{t['precommande'] if b['st'] == 'precommande' else t['a_paraitre']}</b> · {t['sortie_le']} {fdate(b['_d'], L)}"
        else:
            date = f"<b>{t['a_paraitre']}</b> · {t['date_a_venir']}"
        hl = ''
        if b.get('highlights'):
            items = ''.join(f'<li>{LOSANGE}<span>' + (f'<span class="lab">{e(h["label"])} :</span> ' if h['label'] else '') + f'<span class="t">{e(h["text"])}</span></span></li>' for h in b['highlights'])
            hl = f'<div style="display:flex;flex-direction:column;gap:12px"><span class="etiquette">{t["ce_qui_attend"]}</span><ul class="points" lang="fr">{items}</ul></div>'
        tr = ''
        lieu = lieu_de(s, b)
        if b.get('tropes') or lieu:
            tr = ('<ul class="tropes" lang="fr" aria-label="Tropes">'
                  + (f'<li class="lieu"><svg aria-hidden="true" width="12" height="12" viewBox="0 0 24 24" fill="currentColor"><path d="M12 2a7 7 0 0 0-7 7c0 5 7 13 7 13s7-8 7-13a7 7 0 0 0-7-7zm0 9.5A2.5 2.5 0 1 1 12 6.5a2.5 2.5 0 0 1 0 5z"/></svg>{e(lieu)}</li>' if lieu else '')
                  + ''.join(f'<li>{e(x)}</li>' for x in b.get('tropes', [])) + '</ul>')
        res = ''
        if b.get('body'):
            ps = (f'<p class="regle">{e(b["rule"])}</p>' if b.get('rule') else '') + ''.join(f'<p>{e(p)}</p>' for p in b['body'])
            res = f'<details class="resume" lang="fr"><summary>{t["lire_resume"]}</summary>{ps}</details>'
        hook = b.get('hook') or ''
        if not hook:
            hook_html = f'<p class="accroche" style="color:var(--doux)">{t["resume_a_venir"]}</p>'
        else:
            hook_html = f'<p class="accroche" lang="fr">{e(hook)}</p>'
        acts = ''
        if b['st'] in ('disponible', 'precommande'):
            lab = t['lire'] if b['st'] == 'disponible' else t['precommander']
            acts += f'<a class="btn" href="{amazon(b)}" target="_blank" rel="noopener">{ICO_LIVRE}{lab}<span class="sr"> {e(b["title"])} {t["sur_amazon"]}</span></a>'
            acts += f'<span class="btn ligne" aria-disabled="true">{ICO_CASQUE}{t["ecouter_bientot"]}</span>'
        a_href = amazon(b) if b['st'] in ('disponible', 'precommande') else None
        sub = f'<small>{e(b["subtitle"])}</small>' if b.get('subtitle') else ''
        out += f'''<article class="tome" id="{b['slug']}">
{cover(path, s, b, L, a_href, None, blank=True)}
<div class="contenu">
<span class="num">{num}</span>
<h2 lang="fr">{e(b['title'])}{sub}</h2>
{hook_html}
<span class="date">{date}</span>
{hl}
{tr}
{res}
<div class="actions">{acts}</div>
</div>
</article>
'''
    out += '</div></section>\n'
    # même genre
    same = [x for x in SERIES if x['genre'] == s['genre'] and x['slug'] != s['slug']]
    others = [x for x in SERIES if x['slug'] != s['slug'] and x not in same]
    k = SERIES.index(s)
    others = sorted(others, key=lambda x: (SERIES.index(x) - k) % len(SERIES))
    pick = (same + others)[:2]
    cards = ''
    for x in pick:
        bg = f"background-image:url('{rel(path, x['banner'])}');" if x.get('banner') else ''
        cards += f'<a href="{serie_href(path, L, x)}" style="--c:{gcol(x)};{bg}"><span><span class="k">{e(glab(x, L))} · {t["rdd"] if x["format"] == "dimanche" else t["sagas"]}</span><span class="n">{e(x["name"])}</span></span></a>'
    out += f'''<section class="bloc bord-haut"><div class="wrap" style="max-width:1100px;display:flex;flex-direction:column;gap:20px">
<p class="kicker">{t['meme_genre'] if same else t['autres_univers']}</p>
<div class="meme-genre">{cards}</div>
</div></section>
'''
    out += club(L, path) + footer(L, path)
    write(path, out)

def page_programme(L):
    t = T[L]; path = page_path(L, 'programme.html')
    out = head(L, path, t['prog_titre'] + ' · ' + t['rdd'], t['prog_intro'], alt_name='programme.html')
    out += header(L, path, 'books', 'programme.html')
    body = ''
    for s in [x for x in SERIES if x['format'] == 'dimanche']:
        bg = f"background-image:url('{rel(path, s['banner'])}');" if s.get('banner') else ''
        books = [b for b in s['books']]
        covs = ''.join(cover(path, s, b, L, serie_href(path, L, s, b),
                             f"<strong>{e(b['title'])}</strong>" + (f"{t['dimanche']} {fdate(b['_d'], L)}" if b['_d'] else t['bonus'])) for b in books)
        body += f'''<div class="mois" style="--c:{gcol(s)}">
<a class="mois-tete" href="{serie_href(path, L, s)}" style="{bg}"><span><span class="m">{fdate(month_of(s), L, jour=False)} · {e(glab(s, L))}</span><span class="n">{e(s['name'])}</span></span></a>
<div class="dimanches">{covs}</div>
</div>'''
    out += f'''<section class="bloc"><div class="wrap" style="display:flex;flex-direction:column;gap:48px">
<div style="text-align:center;display:flex;flex-direction:column;gap:12px;align-items:center">
<p class="kicker">{t['rdd']}</p>
<h1 class="script" style="margin:0;font-size:clamp(56px,9vw,80px)">{t['prog_titre']}</h1>
<p style="margin:0;max-width:640px;font-size:17px">{t['prog_intro']}</p>
</div>
{body}
<a class="btn ligne" style="align-self:center" href="{rel(path, page_path(L, 'programme-sagas.html'))}">{t['voir_programme_sagas']}</a>
</div></section>
'''
    out += club(L, path) + footer(L, path)
    write(path, out)

def page_programme_sagas(L):
    t = T[L]; path = page_path(L, 'programme-sagas.html')
    out = head(L, path, t['prog_sagas_titre'], t['prog_sagas_intro'], alt_name='programme-sagas.html')
    out += header(L, path, 'books', 'programme-sagas.html')
    items = []
    for s in [x for x in SERIES if x['format'] == 'saga']:
        for b in s['books']:
            items.append((b['_d'] or datetime.date(9999, 1, 1), s, b))
    items.sort(key=lambda x: (x[0], x[1]['slug'], x[2]['n']))
    lis = ''
    for d, s, b in items:
        when = fdate(b['_d'], L) if b['_d'] else t['date_a_venir']
        stat = t['disponible'] if b['st'] == 'disponible' else (t['precommande'] if b['st'] == 'precommande' else t['a_paraitre'])
        lis += f'''<li style="--c:{gcol(s)}"><a href="{serie_href(path, L, s, b)}"><span class="d">{when} · {stat}</span><br><span class="t" lang="fr">{e(b['title'])}</span><br><span class="s">{e(s['name'])} · {t['tome']} {b['n']}</span></a></li>'''
    out += f'''<section class="bloc"><div class="wrap" style="max-width:760px;display:flex;flex-direction:column;gap:40px">
<div style="text-align:center;display:flex;flex-direction:column;gap:12px;align-items:center">
<p class="kicker">{t['romans']}</p>
<h1 class="script" style="margin:0;font-size:clamp(56px,9vw,80px)">{t['prog_sagas_titre']}</h1>
<p style="margin:0;font-size:17px">{t['prog_sagas_intro']}</p>
</div>
<ol class="frise" style="padding:0;margin:0 0 0 8px">{lis}</ol>
</div></section>
'''
    out += club(L, path) + footer(L, path)
    write(path, out)

def page_apropos(L):
    t = T[L]; path = page_path(L, 'a-propos.html')
    out = head(L, path, t['apropos_titre'], ' '.join(BIO_COURTE[L]), alt_name='a-propos.html')
    out += header(L, path, 'about', 'a-propos.html')
    if L == 'fr':
        return page_apropos_fr(L)
    ps = ''
    for k, p in enumerate(BIO_LONGUE[L]):
        cls = ' class="lettrine"' if k == 0 else ''
        if p.startswith(('Règle', 'Rule', 'Regla')):
            ps += f'<p style="font-family:var(--serif);font-size:26px;font-style:italic;text-align:center;margin:28px 0">{e(p)}</p>'
        else:
            ps += f'<p{cls}>{e(p)}</p>'
    out += f'''<article class="texte">
<img src="{rel(path, 'assets/couronne.png')}" alt="" width="100" height="100" style="width:100px;margin:0 auto 8px">
<h1>{t['apropos_titre']}</h1>
{ps}
<p class="signature">Lily</p>
<div class="boutons" style="justify-content:center;margin-top:28px"><a class="btn" href="{rel(path, page_path(L, 'livres.html'))}">{t['tous_livres']}</a><a class="btn ligne" href="#club">{t['rejoindre_club']}</a></div>
</article>
'''
    out += club(L, path) + footer(L, path)
    write(path, out)

SUR_MOI = [
    ('LECTRICE SUR LE TARD', 'j’ai découvert la romance à 22 ans, avec les Harlequin. Jusque-là, j’étais une vraie enfant de la télé.'),
    ('MA FAIBLESSE', 'les mâles alpha qui ne fondent que pour une seule personne.'),
    ('INCAPABLE DE LÂCHER UN LIVRE', 'des nuits blanches à n’en plus finir… d’où la naissance des Romances du dimanche, des histoires complètes à lire le temps d’un film.'),
    ('PLUME DU SOIR', 'j’écris en soirée, avec de la musique sur les oreilles pour plonger tout entière dans l’histoire.'),
    ('ÂME VOYAGEUSE', 'j’ai vécu aux États-Unis, au Canada, en Angleterre, en Irlande et en Asie. S’évader, en vrai ou dans sa tête, m’est essentiel.'),
    ('UNE SEULE RÈGLE', 'de l’action, de l’émotion, de l’amour… et toujours une fin heureuse.'),
    ('CE QUE JE PRÉFÈRE', 'vos messages. Chaque avis, chaque mot me donne envie d’écrire la suite. Alors n’hésitez pas à m’écrire : je réponds à tout le monde !'),
]

def page_apropos_fr(L):
    t = T[L]; path = page_path(L, 'a-propos.html')
    out = head(L, path, t['apropos_titre'], ' '.join(BIO_COURTE[L]), alt_name='a-propos.html')
    out += header(L, path, 'about', 'a-propos.html')
    ps = ''.join('<p>' + e(p) + '</p>' for p in BIO_COURTE[L])
    items = ''.join(f'<li>{LOSANGE}<span><span class="lab">{e(l)} :</span> <span class="t">{e(x)}</span></span></li>' for l, x in SUR_MOI)
    out += f'''<article class="texte apropos">
<img src="{rel(path, 'assets/couronne.png')}" alt="" width="100" height="100" style="width:100px;margin:0 auto 8px">
<h1>{t['apropos_titre']}</h1>
{ps}
<div class="sur-moi"><span class="etiquette">Ce qu’il faut savoir sur moi</span><ul class="points">{items}</ul></div>
</article>
'''
    out += club(L, path) + footer(L, path)
    write(path, out)

def page_recherche(L):
    t = T[L]; path = page_path(L, 'recherche.html')
    out = head(L, path, t['rech_titre'], t['rech_intro'], alt_name='recherche.html')
    out += header(L, path, 'books', 'recherche.html')
    sugg = ''.join(f'<button type="button">{e(x)}</button>' for x in t['rech_sugg'])
    out += f'''<section class="bloc"><div class="wrap" style="display:flex;flex-direction:column;gap:24px">
<h1 class="script" style="margin:0;text-align:center;font-size:clamp(56px,9vw,80px)">{t['rech_titre']}</h1>
<p style="margin:0;text-align:center;font-size:17px">{t['rech_intro']}</p>
<form class="grand-cherche" role="search" id="form-recherche">
<label for="q" class="sr">{t['search_label']}</label>
<input id="q" name="q" type="search" placeholder="{e(t['search_ph'])}" autocomplete="off">
</form>
<div class="suggestions"><span style="color:var(--doux);font-size:13px;align-self:center">{t['rech_idees']}</span>{sugg}</div>
<p id="rech-compte" role="status" aria-live="polite" style="margin:0;text-align:center;color:var(--doux)"></p>
<div id="resultats" class="resultats" data-index="{rel(path, 'assets/index-recherche.json')}" data-base="{rel(path, page_path(L, 'serie/x.html'))[:-6]}" data-racine="{rel(path, 'assets/x')[:-1]}" data-vide="{e(t['rech_vide'])}" data-n="{e(t['rech_n'])}" data-lang="{L}"></div>
</div></section>
'''
    out += club(L, path) + footer(L, path)
    write(path, out)

def page_merci():
    # Page « fin de livre » (QR code dans les ebooks) : lilyleroyromance.com/merci/
    L = 'fr'; t = T[L]; path = 'merci/index.html'
    out = head(L, path, 'Merci de m’avoir lue !', 'Retrouvez Lily Leroy : l’Accès privé, les épilogues étendus, tous ses livres et ses réseaux.')
    out += header(L, path, '', 'index.html')
    ico = lambda n: f'<svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">{ICONES[n]}</svg>'
    R = dict(RESEAUX)
    liens = [
        ('#club', ico('Lettre'), 'Rejoindre l’Accès privé', 'Mes nouvelles sorties en avant-première', ''),
        (rel(path, 'epilogues-etendus.html'), ico('Cadeau'), 'Lire les épilogues étendus', 'Retrouvez vos couples préférés, quelques années plus tard', ''),
        (rel(path, 'livres.html'), ico('Livres'), 'Découvrir tous mes livres', 'Romances du dimanche et sagas', ''),
        (R['Amazon'], ico('Amazon'), 'Me suivre sur Amazon', 'Pour être prévenue de chaque nouveauté', ' target="_blank" rel="noopener"'),
        (R['Instagram'], ico('Instagram'), 'Instagram', '@lilyleroy.autrice', ' target="_blank" rel="noopener"'),
        (R['TikTok'], ico('TikTok'), 'TikTok', '@romancebylilyleroy', ' target="_blank" rel="noopener"'),
        (R['Facebook'], ico('Facebook'), 'Facebook', 'Lily Leroy autrice', ' target="_blank" rel="noopener"'),
    ]
    items = ''.join(f'<a class="lien" href="{h}"{x}><span class="lien-ico">{i}</span><span class="lien-txt"><b>{l}</b><small>{d}</small></span></a>' for h, i, l, d, x in liens)
    out += f'''<section class="bloc merci"><div class="merci-in">
<img src="{rel(path, 'assets/couronne.png')}" alt="" width="96" height="96">
<h1 class="script">Merci de m’avoir lue !</h1>
<p class="merci-i">J’espère que cette histoire vous a fait vibrer. Si vous avez un instant, un avis sur Amazon m’aide énormément à faire découvrir mes livres.</p>
<nav class="merci-liens" aria-label="Retrouver Lily Leroy">{items}</nav>
</div></section>
'''
    out += club(L, path, logo=True) + footer(L, path)
    write(path, out.replace(f'{SITE_URL}/merci/index.html', f'{SITE_URL}/merci/'))

def suite_de(s, b):
    # Livre à proposer après b : tome suivant, sinon tome 1 de la série du mois suivant (romances du dimanche)
    bs = sorted([x for x in s['books'] if not x.get('bonus')], key=lambda x: x['n'])
    nxt = [x for x in s['books'] if x['n'] > b['n']]
    if nxt:
        x = min(nxt, key=lambda x: x['n']); return s, x, 'La suite'
    if s['format'] == 'dimanche' and s.get('month'):
        apres = sorted([x for x in SERIES if x['format'] == 'dimanche' and x.get('month') and x['month'] > s['month']], key=lambda x: x['month'])
        if apres:
            s2 = apres[0]; return s2, min(s2['books'], key=lambda x: x['n']), 'Le mois prochain'
    return None

def page_merci_livre(s, b):
    L = 'fr'; t = T[L]; path = f"merci/{b['slug']}/index.html"
    titre = b['title']
    out = head(L, path, f'Merci d’avoir lu {titre}', f'Merci d’avoir lu {titre} de Lily Leroy.', img=b.get('cover'))
    out = out.replace('<meta name="theme-color"', '<meta name="robots" content="noindex">\n<meta name="theme-color"', 1)
    out += header(L, path, '', 'index.html')
    couv = (f'<img src="{rel(path, b["cover"])}" alt="{e(titre)}" width="600" height="960">' if b.get('cover') else '')
    cartes = ''
    if b.get('epilogue'):
        cartes += f'''<div class="ml-carte ml-cadeau"><span class="ml-k">Cadeau</span>
<h2>L’épilogue étendu</h2>
<p>Retrouvez <b>{e(b.get('couple',''))}</b> quelques années plus tard, dans une scène inédite réservée aux membres de l’Accès privé.</p>
<a class="btn rose" href="{b['epilogue']}" target="_blank" rel="noopener">Recevoir l’épilogue</a></div>'''
    if b.get('asin'):
        cartes += f'''<div class="ml-carte"><span class="ml-k">Votre avis</span>
<h2 class="ml-etoiles" aria-label="5 étoiles">★★★★★</h2>
<p>Vous avez aimé <i>{e(titre)}</i> ? Quelques étoiles sur Amazon, et même une phrase, aident énormément d’autres lectrices à découvrir cette histoire.</p>
<a class="btn" href="https://www.amazon.fr/review/create-review?asin={b['asin']}" target="_blank" rel="noopener">Noter {e(titre)}</a></div>'''
    sx = suite_de(s, b)
    if sx:
        s2, b2, lab = sx
        dispo = b2.get('asin') and b2['st'] != 'a-paraitre'
        h2 = amazon(b2) if dispo else rel(path, f"serie/{s2['slug']}.html")
        ext = ' target="_blank" rel="noopener"' if dispo else ''
        quand = '' if b2['st'] == 'disponible' else (f" · le {fdate(b2['_d'], 'fr')}" if b2.get('_d') else '')
        mini = f'<img src="{rel(path, b2["cover"])}" alt="" width="120" height="192">' if b2.get('cover') else ''
        cartes += f'''<div class="ml-carte ml-suite"><span class="ml-k">{lab}</span>
<a class="ml-livre" href="{h2}"{ext}>{mini}<span><b>{e(b2['title'])}</b><small>{e(b2.get('subtitle') if b2.get('subtitle') not in (None, '—') else '')}</small><small>{e(s2['name'])} · tome {b2['n']}{quand}</small></span></a>
<a class="btn ligne" href="{h2}"{ext}>{('Lire la suite' if b2['st'] == 'disponible' else 'Précommander') if dispo else 'Découvrir'}</a></div>'''
    R = dict(RESEAUX)
    out += f'''<section class="bloc merci ml"><div class="ml-in">
<div class="ml-tete">{f'<div class="ml-couv">{couv}</div>' if couv else ''}
<div><p class="kicker">{e(s['name'])} · tome {b['n']}</p>
<h1 class="script">Merci d’avoir lu<br>{e(titre)} !</h1>
<p class="merci-i">J’espère que cette histoire vous a fait vibrer.</p></div></div>
<div class="ml-cartes">{cartes}</div>
<p class="ml-plus"><a href="{rel(path, 'livres.html')}">Tous mes livres</a> · <a href="{R['Amazon']}" target="_blank" rel="noopener">Me suivre sur Amazon</a></p>
</div></section>
'''
    out += club(L, path, logo=True) + footer(L, path)
    write(path, out)

def page_rejoindre():
    # Page d'inscription courte (lien en début de livre) : lilyleroyromance.com/acces-prive/
    L = 'fr'; path = 'acces-prive/index.html'
    out = head(L, path, 'Accès privé', 'L’Accès privé de Lily Leroy : nouvelles sorties, épilogues étendus et surprises.')
    out += header(L, path, '', 'index.html')
    out += (f'<section class="bloc merci"><div class="merci-in">'
            f'<p class="kicker">Restons en contact</p>'
            f'<h1 class="script">Bienvenue !</h1>'
            f'<p class="merci-i">Inscrivez-vous en une minute pour recevoir mes nouvelles sorties, les épilogues étendus de mes couples et quelques surprises réservées aux membres.</p>'
            f'</div></section>\n')
    out += club(L, path, logo=True).replace('class="club"', 'class="club club-seul"', 1) + footer(L, path)
    write(path, out.replace(f'{SITE_URL}/acces-prive/index.html', f'{SITE_URL}/acces-prive/'))

def page_404(L='fr'):
    # 404 servie depuis n'importe quel chemin : liens absolus
    t = T[L]
    out = head(L, '404.html', t['p404_titre'], t['p404_texte'])
    out = out.replace('href="assets/', 'href="/assets/')
    hdr = header(L, 'index.html', '', 'index.html')
    hdr = re.sub(r'(href|src|action)="(?!#|https?:|mailto:)([^"]*)"', lambda m: f'{m.group(1)}="/{m.group(2)}"', hdr)
    out += hdr
    out += f'''<section class="texte" style="text-align:center"><h1>{t['p404_titre']}</h1><p>{t['p404_texte']}</p>
<p><a class="btn" href="/">{t['nav_home']}</a> <a class="btn ligne" href="/livres.html">{t['tous_livres']}</a></p></section>'''
    ft = footer(L, 'index.html')
    ft = re.sub(r'(href|src)="(?!#|https?:|mailto:)([^"]*)"', lambda m: f'{m.group(1)}="/{m.group(2)}"', ft)
    out += ft
    write('404.html', out)

LEGAL_MENTIONS = '''
<h2>1 – Éditeur du site lilyleroyromance.com</h2>
<p><strong>Éditions Horizons</strong><br>
Société par actions simplifiée unipersonnelle (SASU) au capital de 100 €<br>
SIRET : 913 592 283 00018<br>
Siège social : 149 avenue du Maine, 75014 Paris, France<br>
E-mail : <a href="mailto:{contact}">{contact}</a></p>
<p>Lily Leroy est le nom de plume sous lequel l'éditeur publie ses romances.</p>

<h2>2 – Directeur de la publication</h2>
<p>Le président de la société éditrice.</p>

<h2>3 – Hébergement</h2>
<p>Le site est hébergé par GitHub, Inc. (service GitHub Pages), 88 Colin P. Kelly Jr. Street, San Francisco, CA 94107, États-Unis – <a href="https://github.com" target="_blank" rel="noopener">github.com</a>.</p>
<p>Le nom de domaine est enregistré auprès d'OVH SAS, 2 rue Kellermann, 59100 Roubaix, France.</p>

<h2>4 – Propriété intellectuelle</h2>
<p>Tous les contenus présents sur ce site – textes, résumés, titres, couvertures, illustrations, logo, charte graphique – sont la propriété de l'éditeur ou font l'objet d'une autorisation d'utilisation. Ils sont protégés par le droit d'auteur et par les lois françaises et internationales relatives à la propriété intellectuelle.</p>
<p>Toute reproduction, représentation, modification, traduction, adaptation ou diffusion de tout ou partie de ces contenus, par quelque procédé que ce soit, est interdite sans l'autorisation écrite préalable de l'éditeur, sauf dans les limites prévues par la loi (courte citation, usage privé).</p>
<p>Toute utilisation non autorisée constitue une contrefaçon sanctionnée par le Code de la propriété intellectuelle.</p>

<h2>5 – Liens hypertextes</h2>
<p>Le site contient des liens vers d'autres sites, notamment la boutique Amazon et les réseaux sociaux de Lily Leroy (Instagram, TikTok, Facebook). L'éditeur n'exerce aucun contrôle sur ces sites et ne peut être tenu responsable de leur contenu ni de leurs conditions d'utilisation, qu'il appartient à chacun de consulter.</p>
<p>Les livres ne sont pas vendus sur ce site : les boutons « Lire » et « Précommander » renvoient vers Amazon, seul responsable de la vente, du paiement et de la livraison.</p>
<p>La création d'un lien vers ce site est libre, à condition de ne pas porter atteinte à l'image de Lily Leroy ou de son éditeur. L'éditeur se réserve le droit de demander la suppression d'un lien qu'il jugerait contraire à ses intérêts.</p>

<h2>6 – Données personnelles</h2>
<p>Ce site ne dépose aucun cookie. Il utilise un outil de mesure d’audience anonyme et sans cookie (Umami). Les informations sur les données recueillies figurent dans la <a href="confidentialite.html">politique de confidentialité</a>.</p>

<h2>7 – Contact</h2>
<p>Pour toute question : <a href="mailto:{contact}">{contact}</a>.</p>
'''

LEGAL_CONF = '''
<p>Votre vie privée compte. Ce site a été conçu pour collecter le moins de données possible.</p>
<h2>Responsable du traitement</h2>
<p>Éditions Horizons, SASU, 149 avenue du Maine, 75014 Paris – <a href="mailto:{contact}">{contact}</a>.</p>
<h2>Navigation sur le site</h2>
<p>Ce site ne dépose <strong>aucun cookie</strong> et n'utilise aucun outil de publicité.</p>
<h2>Mesure d'audience</h2>
<p>Pour savoir quelles pages et quels livres intéressent les visiteurs, ce site utilise <strong>Umami</strong>, un outil de statistiques respectueux de la vie privée, hébergé dans l'Union européenne. Il ne dépose <strong>aucun cookie</strong>, ne collecte aucune donnée permettant de vous identifier, ne suit pas votre navigation sur d'autres sites, et votre adresse IP n'est pas conservée. Les statistiques obtenues sont uniquement globales et anonymes (nombre de visites, pages consultées, site d'origine, type d'appareil, clics vers Amazon ou vers les épilogues). Elles ne sont ni revendues ni partagées.</p>
<p> Comme tout hébergeur, GitHub peut enregistrer des données techniques de connexion (adresse IP, date, page demandée) pour assurer la sécurité du service, selon sa propre <a href="https://docs.github.com/fr/site-policy/privacy-policies/github-general-privacy-statement" target="_blank" rel="noopener">politique de confidentialité</a>.</p>
<h2>L’Accès privé (lettre d'information)</h2>
<p>Si vous vous inscrivez à l’Accès privé, nous recueillons votre adresse e-mail, avec votre consentement, uniquement pour vous envoyer la lettre de l’Accès privé et les nouvelles de Lily Leroy. La lettre est envoyée avec le service MailerLite (UAB « MailerLite », Lituanie, Union européenne), qui agit comme sous-traitant.</p>
<p>Votre adresse est conservée tant que vous êtes inscrite. Chaque lettre contient un lien de désinscription en un clic ; vos données sont alors supprimées de la liste d'envoi. Elles ne sont jamais vendues ni cédées.</p>
<p>Les cadeaux réservés aux membres peuvent être remis via le service BookFunnel, qui peut vous demander votre adresse e-mail pour vous envoyer le fichier.</p>
<h2>Liens externes</h2>
<p>Les liens vers Amazon, Instagram, TikTok et Facebook ouvrent ces sites, qui appliquent leurs propres règles de confidentialité et de cookies.</p>
<h2>Vos droits</h2>
<p>Conformément au RGPD et à la loi Informatique et Libertés, vous pouvez accéder à vos données, les rectifier, les effacer, vous opposer à leur traitement, en demander la limitation ou la portabilité, et retirer votre consentement à tout moment, en écrivant à <a href="mailto:{contact}">{contact}</a>. Vous pouvez aussi adresser une réclamation à la CNIL (<a href="https://www.cnil.fr" target="_blank" rel="noopener">cnil.fr</a>).</p>
<p>Dernière mise à jour : {maj}.</p>
'''

def page_club(L):
    t = T[L]; path = page_path(L, 'epilogues-etendus.html')
    out = head(L, path, t['epi_titre'], t['epi_intro2'], alt_name='epilogues-etendus.html')
    out += header(L, path, 'club', 'epilogues-etendus.html')
    blocs = ''
    for fmt, lab in [('dimanche', t['rdd']), ('saga', t['sagas'])]:
        for s in [x for x in SERIES if x['format'] == fmt]:
            bs = [b for b in s['books'] if b.get('epilogue')]
            if not bs: continue
            cartes = ''
            for b in bs:
                cartes += f'''<div class="epi">
{livre3d(path, s, b, b['epilogue'], '').replace('<a class="l3d"', '<a class="l3d" target="_blank" rel="noopener" tabindex="-1" aria-hidden="true"', 1)}
<span class="epi-titre" lang="fr">{e(b['title'])}</span>
<span class="epi-couple">{t['epi_seul']} {e(b['couple'])}</span>
<a class="btn" href="{b['epilogue']}" target="_blank" rel="noopener">{t['epi_bouton']}<span class="sr"> – {e(b['title'])}</span></a>
</div>'''
            blocs += f'''<section class="epi-serie" style="--c:{gcol(s)}">
<h2><span>{e(lab)}</span>{e(s['name'])}</h2>
<div class="epi-grille">{cartes}</div>
</section>
'''
    note = f'<p class="epi-note">{t["epi_note"]}</p>' if t['epi_note'] else ''
    out += f'''<section class="bloc"><div class="wrap" style="display:flex;flex-direction:column;gap:56px">
<div class="epi-tete">
<p class="kicker">{t['epi_kicker']}</p>
<h1 class="script">{t['epi_titre']}</h1>
<p class="epi-i1">{t['epi_intro1']}</p>
<p>{t['epi_intro2']}</p>
{note}
</div>
{blocs}
</div></section>
'''
    out += club(L, path) + footer(L, path)
    write(path, out)

def page_legale(fname, titre, contenu):
    path = fname; L = 'fr'
    out = head(L, path, titre, titre + ' du site de Lily Leroy.')
    out += header(L, path, '', 'index.html')
    out += f'<article class="texte"><h1 style="font-size:clamp(46px,7vw,64px)">{titre}</h1>{contenu.format(contact=CONTACT, maj=fdate(MAJ_LEGALES, "fr"))}</article>'
    out += footer(L, path)
    write(path, out)

def lieu_de(s, b):
    return b.get('lieu') or s.get('lieu') or ''

SYN_LIEUX = {'États-Unis': 'USA Amérique', 'Angleterre': 'Royaume-Uni UK', 'Écosse': 'Royaume-Uni UK', 'Fayetteville': 'Caroline du Nord', 'Austin': 'Texas', 'Napa': 'Californie',
             'Russie': 'Europe', 'Italie': 'Europe', 'Espagne': 'Europe', 'France': 'Europe', 'Grèce': 'Europe'}
def lieu_cles(s, b):
    l = lieu_de(s, b)
    return [l] + [v for k, v in SYN_LIEUX.items() if k in l] if l else []

def index_recherche():
    items = []
    for s in SERIES:
        for b in s['books']:
            items.append({
                't': b['title'], 'st': b.get('subtitle', ''), 's': s['name'], 'sl': s['slug'], 'b': b['slug'],
                'g': [GENRES[s['genre']][0], GENRES[s['genre']][1], GENRES[s['genre']][2], s['genre']] + s.get('mots_cles', []) + lieu_cles(s, b),
                'f': s['format'], 'c': b.get('cover'), 'col': gcol(s),
                'tr': b.get('tropes', []), 'h': b.get('hook', ''),
                'k': ' '.join(h['label'] for h in b.get('highlights', [])),
                'd': b['date'], 'x': b['st']})
    write('assets/index-recherche.json', json.dumps(items, ensure_ascii=False, separators=(',', ':')))

def sitemap():
    urls = [p for p in GENERATED if p.endswith('.html') and p != '404.html' and not (p.startswith('merci/') and p.count('/') > 1) and (AFFICHER_LANGUES or not p.startswith(('en/', 'es/')))]
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    for p in urls:
        u = re.sub(r'(^|/)index\.html$', r'\1', p)
        xml += f'<url><loc>{SITE_URL}/{u.removesuffix("index.html") if u.endswith("/index.html") else u}</loc></url>\n'
    xml += '</urlset>\n'
    write('sitemap.xml', xml)
    write('robots.txt', f'User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n')

if __name__ == '__main__':
    for L in LANGS:
        page_index(L); page_livres(L); page_programme(L); page_programme_sagas(L)
        page_apropos(L); page_recherche(L); page_club(L)
        for s in SERIES: page_serie(L, s)
    page_legale('mentions-legales.html', 'Mentions légales', LEGAL_MENTIONS)
    page_legale('confidentialite.html', 'Confidentialité', LEGAL_CONF)
    page_404()
    page_merci()
    page_rejoindre()
    for s_ in SERIES:
        for b_ in s_['books']: page_merci_livre(s_, b_)
    index_recherche()
    sitemap()
    print(f'{len(GENERATED)} fichiers générés (date de référence : {TODAY.isoformat()})')
