#!/usr/bin/env python3
"""Build medellinconcierge.net (static site, no dependencies).

    python3 _build/build.py

index.html (English home page) is the hand-edited source. This script then:
  1. refreshes index.html: latest blog cards + structured data (business, website, FAQ)
  2. writes es/index.html from index.html + the Spanish strings in es_home.py
  3. writes the blog in both languages from _build/posts/*.json (one file per post)
  4. writes the area / foreign-owner landing pages from landing.py, and the rental listings
     pages (/rentals/, /es/arriendos/) that embed the live Hostflow listings
  5. writes sitemap.xml and robots.txt
It stops with a clear message if an English string in es_home.py no longer exists in index.html.
"""
import datetime, glob, hashlib, html, json, os, re, subprocess, sys, unicodedata, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from es_home import HOME_ES, BLOG_UI
from site_config import SITE, BUSINESS, SAME_AS, NEWSLETTER_ENDPOINT
from landing import PAGES, AREAS
from es_medellin import ES_ONLY
from team import TEAM
from faq import FAQ, RENTER_FAQ, QUICK_FAQ
from fees import FEES
from calculator import CALC
from diamond_card import VENUES, DIAMOND, SINMENTE_SIGNUP
from rentals_feed import load_listings
from trm import load_trm, usd, SOURCE_URL as TRM_SOURCE

TODAY = datetime.date.today().isoformat()
LANGS = ('en', 'es')
ARROW = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>'
CHECK = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m5 12 5 5 9-10"/></svg>'
MONTHS = {'en': 'January February March April May June July August September October November December'.split(),
          'es': 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split()}
SITEMAP = []   # (en_url, es_url, lastmod) for every indexable page pair
SITEMAP_ES = []   # (es_url, lastmod) for Spanish pages without an English twin (es_medellin.py)


def owner_links(lang, root='../'):
    """One line in the renters' 'Own a property?' box linking the owner cluster (Lupa, Dec 22 2026: the rentals
    pages did not link the fees pages, and no page linked the main Spanish owner page from the other language).
    root is the relative path to the page's language home (../ or ../../). Jan 1 2027: also links the foreign-owner
    page of the same language and prints the Google rating (renter pages did not link it; GEO/AEO cross-cluster)."""
    if lang == 'en':
        return (f'<p>See how our <a href="{root}rental-property-management-medellin/">rental property management in Medellín</a> '
                f'works and our <a href="{root}property-management-fees-medellin/">property management fees in Medellín</a>, '
                f'from 12% + IVA of rental income with no upfront fees. <em>En español:</em> '
                f'<a href="{root}es/administracion-de-propiedades-medellin/" hreflang="es" lang="es">administración de propiedades en Medellín</a>. '
                f'Living outside Colombia? See <a href="{root}property-management-colombia/">property management in Colombia for foreign owners</a>; '
                f'Medellín Concierge is {rating_link(lang)}.</p>')
    return (f'<p>Vea cómo funciona nuestra <a href="{root}administracion-de-propiedades-medellin/">administración de propiedades en Medellín</a> '
            f'y <a href="{root}tarifas-administracion-de-propiedades-medellin/">cuánto cobra una administradora de propiedades en Medellín</a>: '
            f'desde el 12% de los ingresos por renta + IVA, sin costos iniciales. <em>In English:</em> '
            f'<a href="{root}../rental-property-management-medellin/" hreflang="en" lang="en">rental property management in Medellín</a>. '
            f'¿Vive fuera de Colombia? Vea cómo <a href="{root}administracion-de-propiedades-colombia/">administrar su apartamento en Colombia desde el exterior</a>; '
            f'Medellín Concierge tiene {rating_link(lang)}.</p>')


def read(p): return open(os.path.join(ROOT, p), encoding='utf-8').read()

# Cache busting: every page links site.css / nav.js as "?v=<fingerprint of the file>", so after a style or script
# change browsers fetch the new file at once instead of using a cached copy for up to 10 minutes (GitHub Pages).
ASSET_V = {f: hashlib.sha1(open(os.path.join(ROOT, 'assets', f), 'rb').read()).hexdigest()[:8] for f in ('site.css', 'nav.js')}
def stamp(s):
    return re.sub(r'assets/(site\.css|nav\.js)(?:\?v=[0-9a-f]+)?"', lambda m: f'assets/{m.group(1)}?v={ASSET_V[m.group(1)]}"', s)

# Live Google rating (off unless site_config BUSINESS has places_api_key and place_id): a small script that asks the
# Places API (New) for rating + userRatingCount and swaps the built numbers inside the rating elements.
def live_rating_js():
    k, pid = BUSINESS.get('places_api_key', ''), BUSINESS.get('place_id', '')
    if not (k and pid): return ''
    r, n = BUSINESS['google_rating'], BUSINESS['google_reviews']
    return ('<script>(function(){var K=' + json.dumps(k) + ',P=' + json.dumps(pid) + ',R0=' + json.dumps(str(r)) + ',N0=' + json.dumps(str(n)) + ',C="mcGoogleRating";'
            'function sw(el,r,n){var rs=String(r),es=rs.replace(".",","),re1=new RegExp("\\\\b"+N0+"\\\\b","g");'
            'var w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT),t;while(t=w.nextNode()){t.nodeValue=t.nodeValue.split(R0).join(rs).split(R0.replace(".",",")).join(es).replace(re1,n)}'
            'var a=el.getAttribute&&el.getAttribute("aria-label");if(a)el.setAttribute("aria-label",a.split(R0).join(rs).split(R0.replace(".",",")).join(es).replace(re1,n))}'
            'function ap(r,n){if(!(r>=1&&r<=5&&n>0&&n%1===0))return;if(String(r)===R0&&String(n)===N0)return;'
            'document.querySelectorAll(\'a[href*="Z1Edu7BPoXGiPpqh8"],.score-num,.score-meta,.stars[role=img]\').forEach(function(e){sw(e,r,n)});'
            'document.querySelectorAll(".stars[role=img] > span").forEach(function(s){s.style.width=Math.round(r/5*100)+"%"})}'
            'try{var c=JSON.parse(localStorage.getItem(C)||"null");if(c&&Date.now()-c.t<432e5){ap(c.r,c.n);return}}catch(e){}'
            'fetch("https://places.googleapis.com/v1/places/"+P,{headers:{"X-Goog-Api-Key":K,"X-Goog-FieldMask":"rating,userRatingCount"}})'
            '.then(function(x){return x.ok?x.json():null}).then(function(d){if(!d)return;ap(d.rating,d.userRatingCount);'
            'try{localStorage.setItem(C,JSON.stringify({r:d.rating,n:d.userRatingCount,t:Date.now()}))}catch(e){}}).catch(function(){})})();</script>')

def write(p, s):
    if p.endswith('.html'): s = stamp(s)
    if p.endswith('.html'):
        s = re.sub(r'<script>\(function\(\)\{var K=.*?</script>', '', s, flags=re.S)
        js = live_rating_js()
        if js and 'Z1Edu7BPoXGiPpqh8' in s and '</body>' in s: s = s.replace('</body>', js + '\n</body>', 1)
    full = os.path.join(ROOT, p); os.makedirs(os.path.dirname(full) or ROOT, exist_ok=True)
    old = open(full, encoding='utf-8').read() if os.path.exists(full) else None
    if old != s:
        open(full, 'w', encoding='utf-8').write(s); print('  wrote', p)

def human_date(iso, lang):
    y, m, d = map(int, iso.split('-'))
    return f'{d} {MONTHS[lang][m-1]} {y}' if lang == 'en' else f'{d} de {MONTHS[lang][m-1]} de {y}'

def jsonld(obj):
    return '<script type="application/ld+json">\n' + json.dumps(obj, ensure_ascii=False, indent=1) + '\n</script>'

def strip_tags(h):
    t = html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h))).strip()
    return re.sub(r'\s+([.,;:!?)])', r'\1', re.sub(r'([(])\s+', r'\1', t))


# Google rating line (top of landing and fees pages). Numbers live in site_config.BUSINESS; shown as plain text
# linked to the Google profile, never as AggregateRating schema.
_ES_MON = {'Jan': 'ene.', 'Feb': 'feb.', 'Mar': 'mar.', 'Apr': 'abr.', 'May': 'may.', 'Jun': 'jun.',
           'Jul': 'jul.', 'Aug': 'ago.', 'Sep': 'sep.', 'Oct': 'oct.', 'Nov': 'nov.', 'Dec': 'dic.'}
def es_month(d):
    # 'Dec 2026' -> 'dic. 2026' for Spanish pages
    m, _, y = d.partition(' ')
    return f'{_ES_MON.get(m, m)} {y}'.strip()
def rating_text(lang):
    r, n, d = BUSINESS['google_rating'], BUSINESS['google_reviews'], BUSINESS['rating_checked']
    if lang == 'es':
        return f'{str(r).replace(".", ",")} de 5 en Google con {n} reseñas ({es_month(d)})'
    return f'rated {r} out of 5 on Google from {n} reviews ({d})'
def rating_link(lang):
    # Linked rating sentence for landing copy: '{RATING}' in a block or FAQ answer becomes this.
    return f'<a href="{BUSINESS["map"]}" target="_blank" rel="noopener">{rating_text(lang)}</a>'
def facts_table(lang):
    # '{FACTS}' in landing copy: the company's entity facts as one quotable table, built from site_config so the
    # name, NIT, address, contact and rating match the JSON-LD and llms.txt everywhere (GEO/AEO, Dec 7 2026).
    B = BUSINESS
    tel = B['telephone']; tel_href = 'tel:' + tel.replace(' ', '')
    mail = f'<a href="mailto:{B["email"]}">{B["email"]}</a>'
    if lang == 'es':
        rows = [
            ('Razón social', f'{B["legal_name"]}, NIT {B["tax_id"]}. Puede consultarla en el <a href="https://ruesfront.rues.org.co/" target="_blank" rel="noopener">RUES</a>.'),
            ('Qué hace', 'Administración de propiedades: arrienda y opera apartamentos y casas amoblados por noches (Airbnb, Booking.com, Expedia y VRBO) o por meses (30 noches o más).'),
            ('Oficina', f'{B["street"]}, {B["locality"]}, {B["region"]}, Colombia.'),
            ('Zonas', 'El Poblado, Laureles, Envigado, Sabaneta y el resto de Medellín.'),
            ('Tarifas', 'Plan Básico: 12% + IVA de los ingresos por renta en estancias de 30 noches o más y 17% + IVA en renta corta. Plan Premium: 15% y 20% + IVA. Sin costos iniciales.'),
            ('Pagos al propietario', 'Lo del mes anterior en los primeros 5 días hábiles, con estados financieros bajo GAAP en el portal de propietario.'),
            ('Registros', 'Gestiona el RNT, el reporte SIRE y la TRA. No presta asesoría tributaria ni legal.'),
            ('Calificación', f'<a href="{B["map"]}" target="_blank" rel="noopener">{rating_text(lang)}</a>.'),
            ('Idiomas', 'Español e inglés.'),
            ('Contacto', f'<a href="{tel_href}">{tel}</a> (también WhatsApp) · {mail}'),
            ('Lo que no hace', 'No administra propiedad horizontal (las zonas comunes de edificios y conjuntos): eso lo hace la administración de cada copropiedad.'),
        ]
        head, note = ('Dato', 'Medellín Concierge'), f'Datos a {es_month(B["rating_checked"])}.'
    else:
        rows = [
            ('Legal name', f'{B["legal_name"]}, NIT {B["tax_id"]} (Colombian tax ID). You can look it up in the <a href="https://ruesfront.rues.org.co/" target="_blank" rel="noopener">RUES</a> business register.'),
            ('What it does', 'Property management: rents and runs furnished apartments and houses by the night (Airbnb, Booking.com, Expedia and VRBO) or by the month (30 nights or more).'),
            ('Office', f'{B["street"]}, {B["locality"]}, {B["region"]}, Colombia.'),
            ('Areas', 'El Poblado, Laureles, Envigado, Sabaneta and the rest of Medellín.'),
            ('Fees', 'Basic plan: 12% + IVA of rental income for stays of 30 nights or more and 17% + IVA for short stays. Premium plan: 15% and 20% + IVA. No upfront fees.'),
            ('Owner payouts', 'The previous month’s earnings within the first 5 business days, with GAAP statements in the owner portal.'),
            ('Registrations', 'Manages the RNT, SIRE reporting and TRA. Does not give tax or legal advice.'),
            ('Rating', f'<a href="{B["map"]}" target="_blank" rel="noopener">{rating_text(lang)}</a>.'),
            ('Languages', 'English and Spanish.'),
            ('Contact', f'<a href="{tel_href}">{tel}</a> (WhatsApp too) · {mail}'),
            ('What it does not do', 'It does not run buildings’ common areas (propiedad horizontal administration); each building has its own administration for that.'),
        ]
        head, note = ('Fact', 'Medellín Concierge'), f'Facts as of {B["rating_checked"]}.'
    body = ''.join(f'<tr><th>{k}</th><td>{v}</td></tr>' for k, v in rows)
    return (f'<div class="table-scroll"><table class="price-table"><thead><tr><th>{head[0]}</th><th>{head[1]}</th></tr></thead>'
            f'<tbody>{body}</tbody></table></div><p>{note}</p>')
def renter_facts(lang):
    # '{RENTER_FACTS}' on the monthly rentals pages: the renter-side entity facts as one quotable table (GEO/AEO,
    # Dec 10 2026), from site_config plus the live feed placeholders ({N_MONTH}, {MIN_MONTH}...), so AI answers to
    # 'who rents furnished apartments directly in Medellín' read the same name, office, prices and rating everywhere.
    B = BUSINESS
    tel = B['telephone']; tel_href = 'tel:' + tel.replace(' ', '')
    mail = f'<a href="mailto:{B["email"]}">{B["email"]}</a>'
    rating = f'<a href="{B["map"]}" target="_blank" rel="noopener">{rating_text(lang)}</a>'
    if lang == 'es':
        rows = [
            ('Quién arrienda', f'{B["legal_name"]} (NIT {B["tax_id"]}, consultable en el <a href="https://ruesfront.rues.org.co/" target="_blank" rel="noopener">RUES</a>), empresa de administración de propiedades que arrienda cada apartamento en nombre de su dueño.'),
            ('Oficina', f'{B["street"]}, {B["locality"]}, {B["region"]}, Colombia.'),
            ('Amoblados por meses', '{N_MONTH} apartamentos y casas en {MONTH_AREAS}, al {AS_OF}.'),
            ('Precio', 'De {MIN_MONTH} a {MAX_MONTH} COP al mes, más una tarifa de aseo única; cada propiedad muestra el suyo.'),
            ('Estadía mínima', '30 noches. Para menos, vea los <a href="../apartamentos-por-dias-medellin/">apartamentos por días</a>.'),
            ('Cómo reservar', f'Directo, por correo ({mail}) o WhatsApp (<a href="{tel_href}">{tel}</a>): le confirmamos por escrito el precio, las fechas y qué incluye.'),
            ('Durante la estadía', 'Equipo local 24/7, en español o en inglés.'),
            ('Calificación', rating + '.'),
        ]
        head = ('Dato', 'Medellín Concierge')
        note = f'Propiedades y precios al {{AS_OF}}; calificación a {es_month(B["rating_checked"])}. Las ofertas en <a href="../arriendos/">todos nuestros arriendos amoblados</a>.'
    else:
        rows = [
            ('Who rents it', f'{B["legal_name"]} (NIT {B["tax_id"]}, listed in the <a href="https://ruesfront.rues.org.co/" target="_blank" rel="noopener">RUES</a> business register), a property management company that rents each apartment on behalf of its owner.'),
            ('Office', f'{B["street"]}, {B["locality"]}, {B["region"]}, Colombia.'),
            ('Furnished by the month', '{N_MONTH} apartments and homes in {MONTH_AREAS}, as of {AS_OF}.'),
            ('Price', '{MIN_MONTH} to {MAX_MONTH} COP a month, plus a one-time cleaning fee; each listing shows its own.'),
            ('Minimum stay', '30 nights. For shorter stays, see our <a href="../short-term-rentals-medellin/">short-term rentals</a>.'),
            ('How to book', f'Direct, by email ({mail}) or WhatsApp (<a href="{tel_href}">{tel}</a>): we confirm the price, your dates and what is included in writing.'),
            ('During the stay', 'Local team 24/7, in English or Spanish.'),
            ('Rating', rating + '.'),
        ]
        head = ('Fact', 'Medellín Concierge')
        note = f'Listings and prices as of {{AS_OF}}; rating as of {B["rating_checked"]}. See <a href="../rentals/">all our furnished rentals</a>.'
    body = ''.join(f'<tr><th>{k}</th><td>{v}</td></tr>' for k, v in rows)
    return (f'<div class="table-scroll"><table class="price-table"><thead><tr><th>{head[0]}</th><th>{head[1]}</th></tr></thead>'
            f'<tbody>{body}</tbody></table></div>\n      <p>{note}</p>')
def rating_line(lang):
    r, n = BUSINESS['google_rating'], BUSINESS['google_reviews']
    num = str(r).replace('.', ',') if lang == 'es' else str(r)
    label = (f'<strong>{num}</strong> en Google · {n} reseñas · Ver reseñas' if lang == 'es'
             else f'<strong>{num}</strong> on Google · {n} reviews · Read reviews')
    return (f'<p class="rating-line"><a href="{BUSINESS["map"]}" target="_blank" rel="noopener" '
            f'aria-label="{html.escape(rating_text(lang)[:1].upper() + rating_text(lang)[1:])}"><span class="star" aria-hidden="true">★</span> {label}</a></p>')

# FAQ accordion icon (landing, FAQ and fees pages)
PLUS = '<span class="plus" aria-hidden="true"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg></span>'

# ---------------- landing pages: complete or not ----------------
def lang_complete(c):
    return not (c['description'] is None or c['intro'] is None or any(t is None for _, t in c['blocks']))
COMPLETE = {pg['key']: lang_complete(pg['en']) and lang_complete(pg['es']) for pg in PAGES}
# Where an unfinished page sends visitors instead (home-page section)
PENDING_TARGET = {}   # all unfinished landing pages go to the top of the home page

def set_landing_links(s):
    """Links to landing pages carry data-landing="<key>". Finished pages get their href; unfinished ones lose it
    (CSS hides them, or shows area cards as plain text). Reversible: the source keeps data-landing."""
    slug = {pg['key']: pg['en']['slug'] for pg in PAGES}
    def fix(m):
        attrs = re.sub(r'\s*href="[^"]*"', '', m.group(1))
        key = re.search(r'data-landing="([^"]+)"', attrs).group(1)
        return '<a' + (f' href="{slug[key]}/"' if COMPLETE[key] else '') + attrs + '>'
    return re.sub(r'<a((?:\s+[\w-]+="[^"]*")*?\s+data-landing="[^"]+"(?:\s+[\w-]+="[^"]*")*)>', fix, s)


# ---------------- shared pieces ----------------
def lang_switch(en_href, es_href, current):
    cur = lambda l: ' aria-current="true"' if l == current else ''
    label = 'Idioma' if current == 'es' else 'Language'
    # ES first, matching the switch inside the Hostflow forms and listings
    return (f'<div class="lang-switch" role="group" aria-label="{label}">\n'
            f'      <a href="{es_href}" lang="es" hreflang="es" aria-label="Español"{cur("es")} data-lang="es">ES</a>'
            f'<a href="{en_href}" lang="en" hreflang="en" aria-label="English"{cur("en")} data-lang="en">EN</a>\n    </div>')

def set_switch(s, en_href, es_href, current):
    s, n = re.subn(r'<div class="lang-switch".*?</div>', lambda m: lang_switch(en_href, es_href, current), s, count=1, flags=re.S)
    assert n == 1, 'language switch not found'
    return s

def alternates(en_url, es_url, lang):
    if en_url is None:   # Spanish-only page: canonical to itself, no hreflang
        return f'<link rel="canonical" href="{es_url}">'
    return (f'<link rel="canonical" href="{es_url if lang == "es" else en_url}">\n'
            f'<link rel="alternate" hreflang="en" href="{en_url}">\n'
            f'<link rel="alternate" hreflang="es" href="{es_url}">\n'
            f'<link rel="alternate" hreflang="x-default" href="{en_url}">')

def set_alternates(s, en_url, es_url, lang):
    s, n = re.subn(r'<link rel="canonical"[^>]*>\n<link rel="alternate" hreflang="en"[^>]*>\n<link rel="alternate" hreflang="es"[^>]*>\n<link rel="alternate" hreflang="x-default"[^>]*>',
                   lambda m: alternates(en_url, es_url, lang), s, count=1)
    assert n == 1, 'canonical/hreflang block not found'
    return s

def business_id(): return SITE + '#business'

# Furnished rentals are the second service cluster (James, Nov 28 2026). Added here, not in site_config, so the
# entity data (home JSON-LD, provider nodes, llms.txt) names both clusters the same way everywhere (backlog G2).
RENTALS_SERVICE = {'en': 'Furnished rentals (monthly and nightly)', 'es': 'Apartamentos amoblados en arriendo (por meses y por días)'}

# Other spellings people (and AI answers) use for the brand: without the accent and with 'SAS'. One list for every
# business node, the WebSite node (Google reads WebSite.alternateName for the site name) and llms.txt. Dec 23 2026.
ALT_NAMES = ['Medellin Concierge', 'Medellín Concierge S.A.S.', 'Medellin Concierge SAS']
BUSINESS_DESC = {
    'en': 'Medellín Concierge S.A.S. is a bilingual property management company in Medellín, Colombia. It manages '
          'furnished apartments and houses for Airbnb / short stays and monthly stays for owners in Colombia and abroad, '
          'in El Poblado, Laureles, Envigado and Sabaneta, and rents furnished apartments direct by the month or by the night.',
    'es': 'Medellín Concierge S.A.S. es una empresa bilingüe de administración de propiedades en Medellín, Colombia. '
          'Administra apartamentos y casas amoblados en renta corta (Airbnb) y por meses para propietarios que viven en '
          'Colombia o en el exterior, en El Poblado, Laureles, Envigado y Sabaneta, y arrienda apartamentos amoblados '
          'directo por meses o por días.',
}

def area_served():
    return [{'@type': 'Country' if a == 'Colombia' else 'Place', 'name': a} for a in BUSINESS['area_served']]

def provider_ref():
    """Compact business node for Service.provider / publisher: crawlers don't join @ids across pages, so every page
    repeats the same entity facts as the home page (name, legal name, NAP, email, areas, sameAs). Backlog G2."""
    b = BUSINESS
    return {'@type': ['RealEstateAgent', 'LocalBusiness'], '@id': business_id(), 'name': b['name'],
            'alternateName': ALT_NAMES, 'legalName': b['legal_name'], 'url': SITE, 'logo': SITE + 'assets/logo.png',
            'telephone': b['telephone'], 'email': b['email'],
            'address': {'@type': 'PostalAddress', 'streetAddress': b['street'], 'addressLocality': b['locality'],
                        'addressRegion': b['region'], 'addressCountry': b['country']},
            'areaServed': area_served(), 'sameAs': SAME_AS}

# Dec 26 2026 (GEO/AEO entity data, both clusters): each service in the home business node names the page that
# answers it (EN on /, ES on /es/) and says what it is in one sentence of site facts, fees exactly as the home page.
# A service with no page of its own (channel management) keeps only its name. No rating/review markup.
_PM_EN = ('listings on Airbnb, Booking.com, Expedia and VRBO, dynamic pricing, 24/7 guest support, cleaning, '
          'maintenance, RNT, SIRE and TRA, and a monthly payout with GAAP statements')
_PM_ES = ('anuncios en Airbnb, Booking.com, Expedia y VRBO, precios dinámicos, atención al huésped 24/7, aseo, '
          'mantenimiento, RNT, SIRE y TRA, y un pago mensual con estados financieros bajo GAAP')
SERVICE_PAGES = {
    'en': {
        'Property management': ('rental-property-management-medellin/',
            f'Management of furnished apartments and houses in Medellín for short stays and stays of 30 nights or '
            f'more: {_PM_EN}. From 12% of rental income + IVA, no upfront fees.'),
        'Airbnb management': ('airbnb-management-medellin/',
            'Airbnb, Booking.com, Expedia and VRBO management in Medellín: 17% of rental income + IVA on Basic, '
            '20% + IVA on Premium, no upfront fees.'),
        'Short-term rental management': ('airbnb-management-medellin/',
            'Management of stays under 30 nights in furnished apartments in Medellín, run by our team in El Poblado; '
            'short stays need an active RNT, which we manage with SIRE and TRA.'),
        'Long-term rental management': ('long-term-property-management-medellin/',
            'Management of furnished stays of 30 nights or more in Medellín: 12% of rental income + IVA on Basic, '
            '15% + IVA on Premium, no upfront fees.'),
        'Vacation rental management': ('airbnb-management-medellin/',
            'Vacation rentals in Medellín, Envigado and Sabaneta listed and run for the owner.'),
        RENTALS_SERVICE['en']: ('rentals/',
            'Furnished apartments and houses for rent in Medellín, El Poblado, Laureles, Envigado and Sabaneta, by '
            'the month or by the night, booked directly with the team that manages them.'),
    },
    'es': {
        'Administración de propiedades': ('es/administracion-de-propiedades-medellin/',
            f'Administración de apartamentos y casas amoblados en Medellín para renta corta y estancias de 30 noches '
            f'o más: {_PM_ES}. Desde el 12% de los ingresos por renta + IVA, sin costos iniciales.'),
        'Administración de Airbnb': ('es/administracion-de-airbnb-medellin/',
            'Administración en Airbnb, Booking.com, Expedia y VRBO en Medellín: 17% de los ingresos por renta + IVA '
            'en el plan Básico y 20% + IVA en el Premium, sin costos iniciales.'),
        'Administración de rentas cortas': ('es/administracion-de-airbnb-medellin/',
            'Administración de estadías de menos de 30 noches en apartamentos amoblados en Medellín, operadas por '
            'nuestro equipo en El Poblado; la renta corta necesita un RNT activo, que gestionamos junto con el SIRE y la TRA.'),
        'Administración de rentas largas': ('es/administracion-de-rentas-largas-medellin/',
            'Administración de estancias amobladas de 30 noches o más en Medellín: 12% de los ingresos por renta + '
            'IVA en el plan Básico y 15% + IVA en el Premium, sin costos iniciales.'),
        'Administración de alquileres vacacionales': ('es/administracion-de-airbnb-medellin/',
            'Alquileres vacacionales en Medellín, Envigado y Sabaneta publicados y operados por nosotros para el propietario.'),
        RENTALS_SERVICE['es']: ('es/arriendos/',
            'Apartamentos y casas amoblados en arriendo en Medellín, El Poblado, Laureles, Envigado y Sabaneta, por '
            'meses o por días, directo con el equipo que los administra.'),
    },
}

def service_offer(s, lang):
    svc = {'@type': 'Service', 'serviceType': s, 'name': s, 'areaServed': area_served(), 'provider': {'@id': business_id()}}
    if s in SERVICE_PAGES[lang]:
        path, desc = SERVICE_PAGES[lang][s]
        svc.update(url=SITE + path, description=desc)
    return {'@type': 'Offer', 'itemOffered': svc}

def home_contact_points():
    """Customer service line for owners (phone, WhatsApp, email, both languages) plus the renters' reservations box."""
    return [{'@type': 'ContactPoint', 'contactType': 'customer service', 'telephone': BUSINESS['telephone'],
             'email': BUSINESS['email'], 'availableLanguage': ['en', 'es'], 'areaServed': 'CO'},
            {'@type': 'ContactPoint', 'contactType': 'reservations', 'email': BUSINESS['email'],   # = mail_contact_point()
             'telephone': BUSINESS['telephone'], 'availableLanguage': ['en', 'es'], 'areaServed': 'CO'}]

def business(lang):
    b = BUSINESS
    services = (b['services_es'] if lang == 'es' else b['services_en']) + [RENTALS_SERVICE[lang]]
    return {
        '@type': ['RealEstateAgent', 'LocalBusiness'], '@id': business_id(),
        'name': b['name'], 'alternateName': ALT_NAMES, 'legalName': b['legal_name'], 'taxID': b['tax_id'],
        'description': BUSINESS_DESC[lang],
        'url': SITE + ('es/' if lang == 'es' else ''),
        'logo': SITE + 'assets/logo.png', 'image': SITE + 'assets/mark.png',
        'telephone': b['telephone'], 'email': b['email'],
        'address': {'@type': 'PostalAddress', 'streetAddress': b['street'], 'addressLocality': b['locality'],
                    'addressRegion': b['region'], 'addressCountry': b['country']},
        'geo': {'@type': 'GeoCoordinates', 'latitude': b['lat'], 'longitude': b['lng']},
        'hasMap': b['map'],
        'areaServed': area_served(),
        'knowsLanguage': ['en', 'es'],
        'priceRange': b['price_range_es'] if lang == 'es' else b['price_range_en'],
        'knowsAbout': services + ['Registro Nacional de Turismo (RNT)', 'SIRE', 'TRA'],
        'contactPoint': home_contact_points(),
        'makesOffer': [service_offer(s, lang) for s in services],
        'sameAs': SAME_AS,
    }

def faq_schema(page_html):
    qa = re.findall(r'<details><summary>(.*?)<span class="plus".*?</summary><p>(.*?)</p></details>', page_html, flags=re.S)
    assert qa, 'FAQ not found'
    return {'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': strip_tags(q),
            'acceptedAnswer': {'@type': 'Answer', 'text': strip_tags(a)}} for q, a in qa]}

def set_home_jsonld(s, lang):
    graph = {'@context': 'https://schema.org', '@graph': [
        business(lang),
        {'@type': 'WebSite', '@id': SITE + '#website', 'url': SITE, 'name': BUSINESS['name'], 'alternateName': ALT_NAMES,
         'inLanguage': ['en', 'es'], 'publisher': {'@id': business_id()}}]}
    if '<section id="faq">' in s:   # home FAQ block (index.html) → FAQPage, text identical to the visible answers
        graph['@graph'].append(faq_schema(s[s.index('<section id="faq">'):]))
    s, n = re.subn(r'<script type="application/ld\+json">.*?</script>', lambda m: jsonld(graph), s, count=1, flags=re.S)
    assert n == 1, 'JSON-LD block not found in home page'
    return s


# ---------------- posts ----------------
POSTS = []
for f in sorted(glob.glob(os.path.join(HERE, 'posts', '*.json'))):
    p = json.load(open(f, encoding='utf-8'))
    for k in ('slug', 'date', 'en', 'es'):
        assert k in p, f'{os.path.basename(f)} is missing "{k}"'
    for lang in LANGS:
        for k in ('title', 'description', 'minutes', 'body'):
            assert p[lang].get(k), f'{os.path.basename(f)}: "{lang}.{k}" is empty'
    POSTS.append(p)
POSTS.sort(key=lambda p: (p['date'], p['slug']), reverse=True)

def cards(lang, prefix, posts, reveal=True, tag='h3'):
    ui = BLOG_UI[lang]; r = ' reveal' if reveal else ''
    out = ''
    for p in posts:
        t = p[lang]
        out += (f'      <a class="post-card{r}" href="{prefix}{p["slug"]}.html">\n'
                f'        <p class="post-meta"><time datetime="{p["date"]}">{human_date(p["date"], lang)}</time> · {t["minutes"]} {ui["min_read"]}</p>\n'
                f'        <{tag}>{t["title"]}</{tag}>\n'
                f'        <p>{t["description"]}</p>\n'
                f'        <span class="read">{ui["read"]} {ARROW}</span>\n'
                f'      </a>\n')
    return out

# (The home page no longer shows a blog teaser; the blog is linked from the menu and footer.)


# ======================= 1. English home =======================
print('Building…')
en = read('index.html')
# Google rating + review count: one place (site_config.BUSINESS) for every page. The home page hero and the
# reviews block are rewritten from it on each build, so updating the count there updates the whole site (EN + ES).
_gr, _gn = BUSINESS['google_rating'], BUSINESS['google_reviews']
en, _n1 = re.subn(r'<strong>[\d.]+</strong> on Google · \d+ reviews</a>', f'<strong>{_gr}</strong> on Google · {_gn} reviews</a>', en)
en, _n2 = re.subn(r'</svg>\d+ Google reviews</p>', f'</svg>{_gn} Google reviews</p>', en)
assert _n1 == 1 and _n2 == 1, 'index.html: hero rating line or reviews-block count not found; keep "<strong>R</strong> on Google · N reviews</a>" and "N Google reviews</p>"'
en, _n3 = re.subn(r'<span class="score-num">[\d.]+</span>', f'<span class="score-num">{_gr}</span>', en)
en, _n4 = re.subn(r'aria-label="[\d.]+ out of 5 stars"><span style="width:[\d.]+%">',
                  f'aria-label="{_gr} out of 5 stars"><span style="width:{round(_gr / 5 * 100)}%">', en)
assert _n3 == 1 and _n4 == 1, 'index.html reviews block: score-num or stars aria-label not found'
# Linked rating text inside the home FAQ ('Who is the best…'): <a data-rating …>text</a>, synced from site_config (ES below).
RATING_A = r'(<a data-rating href=")[^"]*(" target="_blank" rel="noopener">)[^<]*(</a>)'
en, _n5 = re.subn(RATING_A, lambda m: m.group(1) + BUSINESS['map'] + m.group(2) + rating_text('en') + m.group(3), en)
assert _n5 == 6, 'index.html: expected 6 <a data-rating …> rating links (hero lead, 2 FAQ answers, which-company, best-company and reviews sections)'
en = set_landing_links(en)
en, _n = re.subn(r'<div class="newsletter" data-newsletter data-endpoint="[^"]*"(?: hidden)?>',
                lambda m: f'<div class="newsletter" data-newsletter data-endpoint="{html.escape(NEWSLETTER_ENDPOINT, quote=True)}"' + ('' if NEWSLETTER_ENDPOINT else ' hidden') + '>', en)
assert _n == 1, 'newsletter block not found in index.html footer'
en = set_home_jsonld(en, 'en')
write('index.html', en)
SITEMAP.append((SITE, SITE + 'es/', TODAY))

# ======================= 2. Spanish home =======================
es = en
# English-only blocks of the home page (e.g. 'Who is the best…'): the Spanish answer has its own page.
es, _n = re.subn(r'<!-- EN-ONLY -->.*?<!-- /EN-ONLY -->\n*', '', es, flags=re.S)
assert _n == 1, 'index.html: expected 1 <!-- EN-ONLY --> block'
missing = [a for a, b in HOME_ES if a not in es]
if missing:
    sys.exit('These English strings in _build/es_home.py are no longer in index.html. Update es_home.py:\n  - '
             + '\n  - '.join(m[:100] for m in missing))
for a, b in HOME_ES:
    es = es.replace(a, b)
es = es.replace(f'href="{FEES["en"]["slug"]}/"', f'href="{FEES["es"]["slug"]}/"')
es = es.replace('href="airbnb-revenue-calculator/"', f'href="{CALC["es"]["slug"]}/"')
es = es.replace('href="short-term-rentals-medellin/"', 'href="apartamentos-por-dias-medellin/"').replace('href="monthly-rentals-medellin/"', 'href="arriendos-por-meses-medellin/"').replace('href="rentals/"', 'href="arriendos/"').replace('href="team/"', 'href="equipo/"').replace('href="faq/"', 'href="preguntas-frecuentes/"').replace('href="commercial/"', 'href="comercial/"')
for pg in PAGES:   # landing page links point to the Spanish versions
    es = es.replace(f'href="{pg["en"]["slug"]}/"', f'href="{pg["es"]["slug"]}/"')
es = re.sub(RATING_A, lambda m: m.group(1) + BUSINESS['map'] + m.group(2) + rating_text('es') + m.group(3), es)
es = set_home_jsonld(es, 'es')
es = re.sub(r"<script>document\.documentElement\.classList\.add\('js'\);.*?</script>",
            "<script>document.documentElement.classList.add('js')</script>", es, count=1, flags=re.S)
es = es.replace(f'<meta property="og:url" content="{SITE}">', f'<meta property="og:url" content="{SITE}es/">')
es = es.replace('assets/share-en.jpg', 'assets/share-es.jpg')
es = set_alternates(es, SITE, SITE + 'es/', 'es')
es = set_switch(es, '../', './', 'es')
es = es.replace('src="assets/', 'src="../assets/').replace('href="assets/', 'href="../assets/')
write('es/index.html', es)

text = re.sub(r'<(script|style)[^>]*>.*?</\1>', ' ', es, flags=re.S)
eng = [t.strip() for t in re.sub(r'<[^>]+>', '\n', text).split('\n')
       if re.search(r"\b(the|and|your|our|we|you|with|for)\b", t.strip()) and len(t.strip()) > 3]
if eng:
    print('  check these lines on es/index.html, they may still be English:'); [print('    ·', t[:90]) for t in eng[:15]]


# ======================= sub-page template =======================
HOME = {'en': en, 'es': es}

def chrome(lang):
    """Header, footer and WhatsApp button from the home page of `lang`, relinked for a page one folder deeper."""
    home = HOME[lang]
    hdr = home[home.index('<header id="top">'):home.index('</header>') + len('</header>')]
    ftr = home[home.index('<footer>'):home.index('</footer>') + len('</footer>')]
    i = home.index('<a class="wa-float"'); wa = home[i:home.index('</a>', i) + 4]
    def rel(h):
        h = h.replace('href="#top"', 'href="../"')
        h = re.sub(r'href="#(?=[a-z])', 'href="../#', h)
        h = re.sub(r'(src|href)="(?!https?:|mailto:|tel:|#|\.\./#|\./"|\.\./"|data:)', lambda m: f'{m.group(1)}="../', h)
        return h
    return rel(hdr), rel(ftr), rel(wa)

def page(lang, *, title, desc, en_url, es_url, en_href, es_href, body, schema, og_type='website', noindex=False):
    assets = '../assets/' if lang == 'en' else '../../assets/'
    hdr, ftr, wa = chrome(lang)
    hdr = set_switch(hdr, en_href, es_href, lang)
    url = es_url if lang == 'es' else en_url
    d = html.escape(desc, quote=True); t = html.escape(title, quote=True)
    robots = '<meta name="robots" content="noindex, follow">\n' if noindex else ''
    return f'''<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t}</title>
<meta name="description" content="{d}">
{robots}{alternates(en_url, es_url, lang)}
<meta property="og:type" content="{og_type}">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{d}">
<meta property="og:image" content="{SITE}assets/share-{lang}.jpg">
<meta property="og:image:secure_url" content="{SITE}assets/share-{lang}.jpg">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{'Medellín Concierge: administración de propiedades en Medellín' if lang == 'es' else 'Medellín Concierge: property management in Medellín'}">
<meta property="og:site_name" content="Medellín Concierge">
<meta property="og:locale" content="{'es_CO' if lang == 'es' else 'en_US'}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{SITE}assets/share-{lang}.jpg">
<meta name="twitter:title" content="{t}">
<meta name="twitter:description" content="{d}">
<link rel="icon" type="image/png" href="{assets}favicon.png">
<link rel="apple-touch-icon" href="{assets}apple-touch-icon.png">
<meta name="theme-color" content="#272727">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Poppins:wght@500;600;700&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{assets}site.css">
{jsonld(schema)}
</head>
<body>

{hdr}

<main>
{body}
</main>

{ftr}

{wa}

<script src="{assets}nav.js"></script>
<script>document.getElementById('yr').textContent = new Date().getFullYear();</script>
</body>
</html>
'''

def breadcrumbs(items):
    return {'@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': u} for i, (n, u) in enumerate(items)]}


# Email inquiries for renters (James, Nov 19 2026: "we want more people emailing us for furnished rentals").
# Every rental page keeps its WhatsApp buttons and adds a mailto: path with a prefilled subject and body; the address
# is also shown as plain, selectable text because mailto: links don't open a mail app for everyone.
MAIL = {
 'en': dict(h='Prefer email? Send us your dates, budget and number of guests',
            p='Write to us and our team in El Poblado answers by email, in English or Spanish, with the apartments that fit your stay.',
            btn='Email us about a furnished rental', addr='Or copy our address:', short='Prefer email?',
            listing='Email us about this apartment', wa='Hi! I’m looking for a furnished apartment in Medellín.',
            body='Hi Medellín Concierge,\n\nI am looking for a furnished apartment in Medellín.\n\nDates (arrival – departure): \nNumber of guests: \nBudget (COP per month or per night): \nPreferred area (El Poblado, Laureles, Envigado, other): \n\nThank you,\n',
            body_item='Hi Medellín Concierge,\n\nI am interested in {t} ({ref}).\n\nDates (arrival – departure): \nNumber of guests: \n\nThank you,\n',
            subj={'rentals': 'Furnished rental inquiry', 'monthly': 'Furnished rental inquiry – monthly', 'short': 'Furnished rental inquiry – short stay', 'vacation': 'Vacation rental inquiry – Medellín', 'blog': 'Furnished rental inquiry',
                  'item': 'Furnished rental inquiry – {ref} {t}'}),
 'es': dict(h='¿Prefiere el correo? Envíenos sus fechas, su presupuesto y cuántas personas son',
            p='Escríbanos y nuestro equipo en El Poblado le responde por correo, en español o en inglés, con los apartamentos que se ajustan a su estadía.',
            btn='Escríbanos por correo', addr='O copie nuestro correo:', short='¿Prefiere el correo?',
            listing='Escríbanos por este apartamento', wa='¡Hola! Estoy buscando un apartamento amoblado en Medellín.',
            body='Hola, Medellín Concierge:\n\nEstoy buscando un apartamento amoblado en Medellín.\n\nFechas (llegada – salida): \nNúmero de personas: \nPresupuesto (COP por mes o por noche): \nZona preferida (El Poblado, Laureles, Envigado, otra): \n\nGracias,\n',
            body_item='Hola, Medellín Concierge:\n\nMe interesa {t} ({ref}).\n\nFechas (llegada – salida): \nNúmero de personas: \n\nGracias,\n',
            subj={'rentals': 'Consulta arriendo amoblado', 'monthly': 'Consulta arriendo amoblado – por meses', 'short': 'Consulta arriendo amoblado – por días', 'vacation': 'Consulta alquiler vacacional – Medellín', 'blog': 'Consulta arriendo amoblado',
                  'item': 'Consulta arriendo amoblado – {ref} {t}'}),
}

def mailto(subject, body):
    q = lambda x: urllib.parse.quote(x, safe='')
    return html.escape(f'mailto:{BUSINESS["email"]}?subject={q(subject)}&body={q(body)}')

def mail_href(lang, kind): return mailto(MAIL[lang]['subj'][kind], MAIL[lang]['body'])

def mail_item_href(lang, ref, t):
    m = MAIL[lang]
    return mailto(m['subj']['item'].format(ref=ref, t=t), m['body_item'].format(ref=ref, t=t))

def mail_note(lang, lead=''):
    return f'<p class="mail-note">{lead}{MAIL[lang]["addr"]} <span class="mail-addr">{BUSINESS["email"]}</span></p>'

def mail_block(lang, kind, href=None, wa_text=None):
    """Email box for the body of rental pages and renter blog posts (WhatsApp kept beside it)."""
    m = MAIL[lang]
    wa = 'https://wa.me/573042773864?text=' + urllib.parse.quote(wa_text or m['wa'])
    return (f'<aside class="article-cta mail-cta" id="email">\n      <h2>{m["h"]}</h2>\n      <p>{m["p"]}</p>\n'
            f'      <div class="ref-ctas"><a class="btn btn-primary" href="{href or mail_href(lang, kind)}">{m["btn"]}</a>'
            f'<a class="btn btn-outline" href="{wa}" target="_blank" rel="noopener">WhatsApp</a></div>\n'
            f'      {mail_note(lang)}\n    </aside>')

def mail_contact_point():
    return {'@type': 'ContactPoint', 'contactType': 'reservations', 'email': BUSINESS['email'],
            'telephone': BUSINESS['telephone'], 'availableLanguage': ['en', 'es'], 'areaServed': 'CO'}

def mail_publisher():
    """Business node for rental pages' schema, with the reservations ContactPoint (email + WhatsApp)."""
    return dict(provider_ref(), email=BUSINESS['email'], contactPoint=mail_contact_point())


# ======================= 3. Blog =======================
# Service pages a blog post can link to: (href from /blog/ or /es/blog/ minus "../", anchor text, topic keywords).
_pg = {pg['key']: pg for pg in PAGES}
SERVICE_LINKS = {
 'en': [(f"{_pg['airbnb']['en']['slug']}/", 'Airbnb management in Medellín', ['airbnb', 'short-term', 'short stay', 'guests', 'nightly']),
        (f"{_pg['long-term']['en']['slug']}/", 'long-term property management in Medellín', ['long-term', 'long term', '30 nights', 'monthly', 'long stay', 'tenant']),
        (f"{FEES['en']['slug']}/", 'property management fees in Medellín', ['fee', 'how much', 'commission', 'iva']),
        (f"{_pg['colombia']['en']['slug']}/", 'property management in Colombia for foreign owners', ['abroad', 'foreign', 'from overseas', 'non-resident', 'visa']),
        ('rentals/', 'furnished apartments for rent in Medellín', ['furnished', 'fiador', 'where to stay', 'renter', 'nomad', 'month-long'])],
 'es': [(f"{_pg['airbnb']['es']['slug']}/", 'administración de Airbnb en Medellín', ['airbnb', 'renta corta', 'vivienda turística', 'huésped', 'por noches']),
        (f"{_pg['long-term']['es']['slug']}/", 'administración de arriendos y rentas largas en Medellín', ['rentas largas', 'renta larga', 'arriendo', '30 noches', 'por meses', 'arrendatario']),
        (f"{FEES['es']['slug']}/", 'tarifas de administración de propiedades en Medellín', ['tarifa', 'cuánto cobra', 'comisión', 'iva']),
        (f"{_pg['colombia']['es']['slug']}/", 'administración de propiedades en Colombia para propietarios extranjeros', ['exterior', 'extranjer', 'desde afuera', 'no residente', 'visa']),
        ('arriendos/', 'apartamentos amoblados en arriendo en Medellín', ['amoblado', 'fiador', 'dónde quedarse', 'nómada'])],
}

# Posts written for renters get the furnished-rental email box (mail_block) above the owner CTA.
RENTER_POSTS = {'rent-furnished-apartment-medellin-without-fiador', 'where-to-stay-in-medellin-for-a-month', 'medellin-for-remote-workers'}
# Every renter guide (backlog R11) also gets the email box and a "Furnished rentals by area" link row. The row links
# area pages only if they are built this run, so these posts are written after section 4c4 (see RENTER_POST_WRITES).
RENTER_GUIDES = RENTER_POSTS | {'furnished-apartments-for-rent-medellin', 'el-poblado-apartments-for-rent', 'colombia-digital-nomad-visa-medellin',
                                'cost-of-living-medellin'}
MED_HREF, MED_LABEL = ES_ONLY[0]['es']['slug'] + '/', 'administración de propiedades en Medellín'
RENTER_ROW_MARK = '<!--renter-area-row-->'
RENTER_POST_WRITES = []   # (path, html, lang) written once the rentals pages are known

for lang in LANGS:
    ui = BLOG_UI[lang]
    folder = 'blog' if lang == 'en' else 'es/blog'
    home_url = SITE + ('es/' if lang == 'es' else '')
    blog_url = {'en': SITE + 'blog/', 'es': SITE + 'es/blog/'}
    other = '../es/blog/' if lang == 'en' else '../../blog/'
    sw = lambda slug='': ((f'./{slug}', f'{other}{slug}') if lang == 'en' else (f'{other}{slug}', f'./{slug}'))

    svc_links = '\n'.join(f'      <a href="../{href}">{label[0].upper() + label[1:]}</a>' for href, label, _ in SERVICE_LINKS[lang])
    if lang == 'es':
        svc_links = f'      <a href="../{MED_HREF}">{MED_LABEL[0].upper() + MED_LABEL[1:]}</a>\n' + svc_links
    svc_links += '\n' + '\n'.join(f'      <a href="../{_pg[k][lang]["slug"]}/">{_pg[k][lang]["h1"]}</a>' for k in ('el-poblado', 'laureles', 'envigado', 'sabaneta') if COMPLETE[k])
    body = f'''<section class="page-top">
  <div class="wrap">
    <p class="crumbs"><a href="../">{ui["home"]}</a> / {ui["blog"]}</p>
    <h1>{ui["blog_title"]}</h1>
    <p class="lead">{ui["blog_lead"]}</p>
  </div>
</section>
<section class="blog-list">
  <div class="wrap">
    <div class="post-grid">
{cards(lang, '', POSTS, reveal=False, tag='h2')}    </div>
    <nav class="more-posts" aria-label="{ui["svc_h"]}">
      <h2>{ui["svc_h"]}</h2>
      <p>{ui["svc_p"]}</p>
{svc_links}
    </nav>
  </div>
</section>'''
    schema = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'Blog', 'name': ui['blog_title'], 'url': blog_url[lang], 'inLanguage': lang, 'publisher': {'@id': business_id()},
         'blogPost': [{'@type': 'BlogPosting', 'headline': p[lang]['title'], 'url': blog_url[lang] + p['slug'] + '.html', 'datePublished': p['date']} for p in POSTS]},
        breadcrumbs([(ui['home'], home_url), (ui['blog'], blog_url[lang])])]}
    en_href, es_href = sw()
    write(f'{folder}/index.html', page(lang, title=ui['blog_meta_title'], desc=ui['blog_meta_desc'],
          en_url=blog_url['en'], es_url=blog_url['es'], en_href=en_href, es_href=es_href, body=body, schema=schema))
    if lang == 'en':
        SITEMAP.append((blog_url['en'], blog_url['es'], POSTS[0]['date'] if POSTS else TODAY))

    for p in POSTS:
        t = p[lang]; slug = p['slug'] + '.html'
        others = ''.join(f'<a href="{o["slug"]}.html">{o[lang]["title"]}</a>' for o in POSTS[:6] if o is not p)
        # Each post links to up to 3 service pages that match its topic (unless the post body already links them).
        related = ''
        cands = [(sum(min(t['body'].lower().count(k), 4) + t['title'].lower().count(k) * 6 for k in kws), i, href, label)
                 for i, (href, label, kws) in enumerate(SERVICE_LINKS[lang]) if f'/{href}' not in t['body'] and f'"{href}' not in t['body']]
        picks = [x for x in sorted(cands, key=lambda x: (-x[0], x[1])) if x[0] > 0][:3] or cands[:2]
        # Spanish owner posts also link the Medellín page, on top of their topic links (renter guides keep theirs as is).
        if lang == 'es' and p['slug'] not in RENTER_GUIDES and f'/{MED_HREF}' not in t['body']:
            picks = [(0, 0, MED_HREF, MED_LABEL)] + picks
        if picks:
            related = (f'\n      <p>{"Related services" if lang == "en" else "Servicios relacionados"}: '
                       + ' · '.join(f'<a href="../{href}">{label}</a>' for _, _, href, label in picks) + '</p>')
        is_renter = p['slug'] in RENTER_GUIDES
        renter_mail = ('\n    ' + mail_block(lang, 'blog') + '\n    ' + RENTER_ROW_MARK) if is_renter else ''
        body = f'''<section class="page-top">
  <div class="wrap">
    <p class="crumbs"><a href="../">{ui["home"]}</a> / <a href="./">{ui["blog"]}</a></p>
    <h1>{t["title"]}</h1>
    <p class="post-meta" style="color:var(--on-dark)"><time datetime="{p["date"]}">{human_date(p["date"], lang)}</time> · {t["minutes"]} {ui["min_read"]} · Medellín Concierge</p>
  </div>
</section>
<article class="article">
  <div class="wrap">
    <div class="prose">
{t["body"]}
    </div>{renter_mail}
    <aside class="article-cta">
      <h2>{ui["cta_h"]}</h2>
      <p>{ui["cta_p"]}</p>
      <div class="ref-ctas">
        <a class="btn btn-primary" href="../#contact">{ui["cta_1"]}</a>
        <a class="btn btn-outline" href="../#plans">{ui["cta_2"]}</a>
      </div>{related}
    </aside>
    <nav class="more-posts" aria-label="{ui["more_label"]}">
      <h2>{ui["more"]}</h2>
      {others}
    </nav>
  </div>
</article>'''
        url = blog_url[lang] + slug
        schema = {'@context': 'https://schema.org', '@graph': [
            {'@type': 'BlogPosting', 'headline': t['title'], 'description': t['description'], 'inLanguage': lang,
             'datePublished': p['date'], 'dateModified': p.get('modified', p['date']),
             'mainEntityOfPage': url, 'url': url, 'image': SITE + 'assets/mark.png',
             'author': {'@id': business_id()},
             'publisher': dict(provider_ref(), logo={'@type': 'ImageObject', 'url': SITE + 'assets/logo.png'})},
            breadcrumbs([(ui['home'], home_url), (ui['blog'], blog_url[lang]), (t['title'], url)])]}
        en_href, es_href = sw(slug)
        post_html = page(lang, title=t.get('seo_title') or f'{t["title"]} | Medellín Concierge', desc=t['description'],
              en_url=blog_url['en'] + slug, es_url=blog_url['es'] + slug, en_href=en_href, es_href=es_href,
              body=body, schema=schema, og_type='article')
        if is_renter: RENTER_POST_WRITES.append((f'{folder}/{slug}', post_html, lang))
        else: write(f'{folder}/{slug}', post_html)
        if lang == 'en':
            SITEMAP.append((blog_url['en'] + slug, blog_url['es'] + slug, p.get('modified', p['date'])))


# ======================= 4. Landing pages =======================
L = {
 'en': dict(home='Home', copy_note='Copy coming: Lupa is drafting this block (James’s office → Keywords). Edit <code>_build/landing.py</code> → <code>{key}</code> → <code>en</code> → <code>{field}</code>.',
            inc_h='What does Medellín Concierge handle for you?', plans_h='How much does Medellín Concierge charge?',
            inc_a='<strong>Medellín Concierge handles the whole rental for you: listings with dynamic pricing, 24/7 guest support, cleaning and maintenance, RNT, SIRE and TRA, and a monthly payout within the first 5 business days with GAAP statements.</strong> In detail:',
            plans_a='<strong>Medellín Concierge charges a commission on rental income, plus IVA: 12% for stays of 30 nights or more and 17% for short stays on the Basic plan, or 15% and 20% on Premium, with no upfront fees.</strong>',
            fees_link='See <a href="{root}property-management-fees-medellin/">what the fee includes, with an example in pesos</a>, or <a href="{root}#plans">compare the plans in detail</a>.', fees_slug='property-management-fees-medellin',
            offer_names=('Basic plan, long stays (30+ nights)', 'Basic plan, short stays', 'Premium plan, long stays (30+ nights)', 'Premium plan, short stays'),
            offer_desc='{pct} + IVA of rental income, no upfront fees', catalog='Property management plans', cta_h='Talk to us about your property',
            cta_p='Get a free consultation, an income estimate and a management proposal. Prefer email? The button below opens a short message with the details we need; fill them in and our team answers in English or Spanish.', cta_1='Request a free consultation',
            more_h='More from Medellín Concierge', all_plans='Compare plans in detail', faq_h='Frequently asked questions',
            inc=['Listing on Airbnb, Booking.com, Expedia and VRBO, with dynamic pricing and synced calendars',
                 '24/7 guest support, check-ins and check-outs', 'Cleaning and maintenance, coordinated and supervised',
                 'RNT, SIRE and TRA registrations and reporting',
                 'The previous month’s earnings paid within the first 5 business days, with GAAP statements in your owner portal'],
            th=('', 'Long stays (30+ nights)', 'Short stays'), basic='Basic', premium='Premium',
            plans_note='Premium also pays your property taxes, HOA fees, utilities and internet, with a monthly accounting report.',
            service='Property management'),
 'es': dict(home='Inicio', copy_note='Texto pendiente: Lupa está redactando este bloque (oficina de James → Keywords). Edite <code>_build/landing.py</code> → <code>{key}</code> → <code>es</code> → <code>{field}</code>.',
            inc_h='¿Qué gestiona Medellín Concierge por usted?', plans_h='¿Cuánto cobra Medellín Concierge?',
            inc_a='<strong>Medellín Concierge se encarga de todo el arriendo: publicación con precios dinámicos, atención al huésped 24/7, aseo y mantenimiento, RNT, SIRE y TRA, y el pago mensual dentro de los primeros 5 días hábiles con estados bajo GAAP.</strong> En detalle:',
            plans_a='<strong>Medellín Concierge cobra una comisión sobre los ingresos por renta, más IVA: 12% en estancias de 30 noches o más y 17% en estancias cortas con el plan Básico, o 15% y 20% con el Premium, sin costos iniciales.</strong>',
            fees_link='Vea <a href="{root}tarifas-administracion-de-propiedades-medellin/">qué incluye la comisión, con un ejemplo en pesos</a>, o <a href="{root}#plans">compare los planes en detalle</a>.', fees_slug='tarifas-administracion-de-propiedades-medellin',
            offer_names=('Plan Básico, estancias largas (30+ noches)', 'Plan Básico, estancias cortas', 'Plan Premium, estancias largas (30+ noches)', 'Plan Premium, estancias cortas'),
            offer_desc='{pct} + IVA de los ingresos por renta, sin costos iniciales', catalog='Planes de administración de propiedades', cta_h='Hablemos de su propiedad',
            cta_p='Solicite una consulta gratuita, una estimación de ingresos y una propuesta de administración. ¿Prefiere el correo? El botón de abajo abre un mensaje corto con los datos que necesitamos; complételos y nuestro equipo le responde en español o en inglés.', cta_1='Solicitar una consulta gratuita',
            more_h='Más de Medellín Concierge', all_plans='Comparar los planes en detalle', faq_h='Preguntas frecuentes',
            inc=['Publicación en Airbnb, Booking.com, Expedia y VRBO, con precios dinámicos y calendarios sincronizados',
                 'Atención al huésped 24/7, llegadas y salidas', 'Limpieza y mantenimiento, coordinados y supervisados',
                 'Registros y reportes de RNT, SIRE y TRA',
                 'Las ganancias del mes anterior pagadas dentro de los primeros 5 días hábiles, con estados bajo GAAP en su portal del propietario'],
            th=('', 'Estancias largas (30+ noches)', 'Estancias cortas'), basic='Básico', premium='Premium',
            plans_note='Premium además paga su impuesto predial, cuota de administración, servicios públicos e internet, con un reporte contable mensual.',
            service='Administración de propiedades'),
}

# Owner email path (office report mc-2026-11-27-build): every owner service page gets a prefilled email to sales@
# naming the page's topic, with the details the team needs for a proposal. Renter pages already have theirs (MAIL).
OWNER_MAIL = {
 'en': dict(btn='Email us about your property',
            subj='Property management inquiry – {topic}',
            body='Hi Medellín Concierge,\n\nI own a property in Medellín and would like a management proposal.\n\nNeighborhood and building: \nBedrooms: \nFurnished (yes / no): \nShort stays (Airbnb) or monthly (30+ nights): \nCountry where I live: \nBest day and time for a call: \n\nThank you,\n',
            topic={'airbnb': 'Airbnb management', 'long-term': 'monthly rentals', 'el-poblado': 'El Poblado',
                   'laureles': 'Laureles', 'envigado': 'Envigado', 'sabaneta': 'Sabaneta',
                   'colombia': 'owner abroad', 'inmuebles': 'rental property', 'fees': 'fees and proposal'}),
 'es': dict(btn='Escríbanos sobre su propiedad',
            subj='Consulta de administración de propiedades – {topic}',
            body='Hola, Medellín Concierge:\n\nTengo una propiedad en Medellín y quisiera una propuesta de administración.\n\nBarrio y edificio: \nHabitaciones: \nAmoblada (sí / no): \nPor noches (Airbnb) o por meses (30 noches o más): \nPaís donde vivo: \nMejor día y hora para una llamada: \n\nGracias,\n',
            topic={'airbnb': 'Airbnb', 'long-term': 'rentas largas', 'el-poblado': 'El Poblado',
                   'laureles': 'Laureles', 'envigado': 'Envigado', 'sabaneta': 'Sabaneta',
                   'colombia': 'propietario en el exterior', 'inmuebles': 'administración de inmuebles',
                   'fees': 'tarifas y propuesta', 'medellin': 'Medellín'}),
}

def owner_mail_href(lang, key):
    m = OWNER_MAIL[lang]
    return mailto(m['subj'].format(topic=m['topic'].get(key, 'Medellín')), m['body'])

def placeholder(lang, key, field, dark=False):
    return f'<div class="placeholder{" on-dark" if dark else ""}">{L[lang]["copy_note"].format(key=key, field=field)}</div>'

# Area pages, owners (GEO/AEO Dec 9 2026; AI answers and owners ask what furnished apartments rent for by area): a
# 'How much do furnished apartments rent for in <area>?' block + FAQ on the four area property-management pages, EN + ES,
# from the same live HostFlow feed as /rentals/ (our own asking prices, dated, never a market average or income promise).
LISTINGS = load_listings()
AREA_RENT_UI = {
 'en': dict(h='How much do furnished apartments rent for in {a}?',
            lead='As of {d}, the furnished homes we manage and rent out in {a} are listed {x} ({k} with a live price), straight from our booking system.',
            m='from {v} COP a month for stays of 30 nights or more', n='from {v} COP a night for short stays', and_=' and ',
            none_m=' We have no monthly listing there right now; ask us about longer stays.',
            body=('<p>These are the asking prices of apartments we manage, not a market average or an income promise: what your apartment earns depends on '
                  'its size, building, view, season and how many nights or months it is booked.</p><p>For owners, we set the price with dynamic pricing based '
                  'on season, events and local demand, and you see every booking and payout in your owner portal. For a first figure for your own apartment, '
                  'try the <a href="../airbnb-revenue-calculator/">revenue calculator</a> or <a href="../#contact">request a free consultation</a>. Looking for a '
                  'place to live? See the <a href="../rentals/{slug}/">furnished apartments for rent in {a}</a>. Medellín Concierge is {RATING}.</p>'),
            faq_a='{lead} They are our own asking prices, not a market average. See the <a href="../rentals/{slug}/">furnished apartments for rent in {a}</a>.'),
 'es': dict(h='¿En cuánto se arrienda un apartamento amoblado en {a}?',
            lead='Al {d}, los inmuebles amoblados que administramos y arrendamos en {a} están publicados {x} ({k} con precio en vivo), según nuestro sistema de reservas.',
            m='desde {v} COP al mes para estadías de 30 noches o más', n='desde {v} COP la noche en renta corta', and_=' y ',
            none_m=' Hoy no hay ninguno publicado por meses; pregúntenos por estadías más largas.',
            body=('<p>Son los precios publicados de los apartamentos que administramos, no un promedio del mercado ni una promesa de ingresos: lo que gana su '
                  'apartamento depende del tamaño, el edificio, la vista, la temporada y cuántas noches o meses se ocupe.</p><p>Si es propietario: fijamos el '
                  'precio con precios dinámicos según temporada, eventos y demanda local, y usted ve cada reserva y cada pago en su portal de propietario. Para una '
                  'primera cifra de su apartamento, pruebe la <a href="../calculadora-ingresos-airbnb-medellin/">calculadora de ingresos</a> o '
                  '<a href="../#contact">solicite una consulta gratuita</a>. ¿Busca dónde vivir? Vea los <a href="../arriendos/{slug}/">apartamentos amoblados '
                  'en arriendo en {a}</a>. Medellín Concierge tiene {RATING}.</p>'),
            faq_a='{lead} Son nuestros precios publicados, no un promedio del mercado. Vea los <a href="../arriendos/{slug}/">apartamentos amoblados en arriendo en {a}</a>.'),
}
def area_rent(lang, area):
    """(h2, block html, faq q, faq a) for an area page, or None when the feed has fewer than 2 priced homes there."""
    P = [p for p in LISTINGS['properties'] if p['area'] == area and (p.get('price') or {}).get('amount')]
    m = [p['price']['amount'] for p in P if p['stay_type'] == 'long_term' and p['price'].get('per') == 'month']
    n = [p['price']['amount'] for p in P if p['stay_type'] == 'short_term' and p['price'].get('per') == 'night']
    if len(m) + len(n) < 2: return None
    u = AREA_RENT_UI[lang]; c = lambda v: '$' + f'{v:,}'.replace(',', '.')
    x = u['and_'].join(([u['m'].format(v=c(min(m)))] if m else []) + ([u['n'].format(v=c(min(n)))] if n else []))
    lead = u['lead'].format(d=human_date(LISTINGS['as_of'] or TODAY, lang), a=area, x=x, k=len(m) + len(n)) + ('' if m else u['none_m'])
    slug = area.lower().replace(' ', '-')
    h = u['h'].format(a=area)
    return h, f'<p><strong>{lead}</strong></p>' + u['body'].format(a=area, slug=slug, RATING='{RATING}'), h, u['faq_a'].format(lead=lead, a=area, slug=slug)

# Area owner-cost AEO (Lupa, Dec 22 2026): 'how much does property management cost in <area>, and how much do I keep?'.
# Our fees are the same in every area (home page: Basic 12% / 17% + IVA, Premium 15% / 20% + IVA); the block works them
# out on our own lowest listed monthly and nightly price in that area from the HostFlow feed (dated). Not an income
# promise and no occupancy figure. Dropped with area_rent() when the area has fewer than 2 priced homes.
AREA_FEE = {'long_term': (0.1428, 0.1785), 'short_term': (0.2023, 0.238)}
AREA_FEE_UI = {
 'en': dict(h='How much does property management cost in {a}, and how much do I keep?',
            lead=('Property management in {a} with Medellín Concierge costs the same as in every area we cover: on the Basic plan, 12% + IVA '
                  '(14.28%) of rental income for stays of 30 nights or more and 17% + IVA (20.23%) for short stays; on Premium, 15% + IVA '
                  '(17.85%) and 20% + IVA (23.8%), with no upfront fees. On our lowest {a} prices as of {d}, {x}.'),
            m='a home listed at {v} COP a month leaves you {k} COP a month on Basic', n='a night booked at {v} COP leaves you {k} COP on Basic',
            and_=', and ', th=('Rented', 'Our lowest listed price in {a}', 'Basic fee', 'You receive (Basic)', 'Premium fee', 'You receive (Premium)'),
            rm='By the month (30+ nights)', rn='By the night', pm='{v} a month', pn='{v} a night',
            body=('<p>What you receive is before your own costs: the building&rsquo;s cuota de administraci&oacute;n (paid to the building, '
                  'separate from our commission), utilities, property tax and maintenance. These are our own asking prices, not a market average '
                  'or an income promise: what your apartment earns depends on how many nights or months are booked. Fees and examples as of '
                  'December 2026; confirm your tax obligations with a qualified professional, since we manage RNT, SIRE and TRA but do not give '
                  'tax or legal advice.</p><p>See what each plan includes and a worked example on COP 10 million on '
                  '<a href="../property-management-fees-medellin/">property management fees in Medellín</a>, or get a figure for your own apartment '
                  'with the <a href="../airbnb-revenue-calculator/">revenue calculator</a>. Renting by the night? See '
                  '<a href="../airbnb-management-medellin/">Airbnb management in Medellín</a>; by the month, '
                  '<a href="../long-term-property-management-medellin/">long-term property management</a>. Medellín Concierge is {RATING}. '
                  '<a href="../es/administracion-de-propiedades-{slug}/">Leer en español</a>.</p>')),
 'es': dict(h='¿Cuánto cuesta administrar un apartamento en {a} y cuánto le queda al propietario?',
            lead=('Administrar su apartamento en {a} con Medellín Concierge cuesta lo mismo que en todas las zonas donde trabajamos: en el plan '
                  'Básico, el 12% + IVA (14,28%) de los ingresos por renta en estadías de 30 noches o más y el 17% + IVA (20,23%) en renta corta; '
                  'en Premium, el 15% + IVA (17,85%) y el 20% + IVA (23,8%), sin cobros por adelantado. Con nuestros precios más bajos en {a} al {d}, {x}.'),
            m='un inmueble publicado en {v} COP al mes le deja {k} COP al mes en el plan Básico', n='una noche reservada en {v} COP le deja {k} COP en el plan Básico',
            and_=', y ', th=('Modalidad', 'Nuestro precio más bajo en {a}', 'Comisión Básico', 'Usted recibe (Básico)', 'Comisión Premium', 'Usted recibe (Premium)'),
            rm='Por meses (30 noches o más)', rn='Por noches', pm='{v} al mes', pn='{v} la noche',
            body=('<p>Lo que usted recibe es antes de sus propios gastos: la cuota de administración del edificio (se le paga a la copropiedad y es '
                  'distinta de nuestra comisión), los servicios públicos, el predial y el mantenimiento. Son nuestros precios publicados, no un promedio '
                  'del mercado ni una promesa de ingresos: lo que gana su apartamento depende de cuántas noches o meses se ocupe. Tarifas y ejemplos a '
                  'diciembre de 2026; confirme sus obligaciones tributarias con un profesional, porque gestionamos el RNT, el SIRE y la TRA pero no damos '
                  'asesoría tributaria ni legal.</p><p>Vea qué incluye cada plan y un ejemplo sobre $10 millones en '
                  '<a href="../tarifas-administracion-de-propiedades-medellin/">tarifas de administración de propiedades en Medellín</a>, o calcule una '
                  'cifra para su apartamento con la <a href="../calculadora-ingresos-airbnb-medellin/">calculadora de ingresos</a>. ¿Renta por noches? Vea '
                  '<a href="../administracion-de-airbnb-medellin/">administración de Airbnb en Medellín</a>; por meses, '
                  '<a href="../administracion-de-rentas-largas-medellin/">administración de arriendos por meses</a>. Medellín Concierge tiene {RATING}. '
                  '<a href="../../property-management-{slug}/">Read in English</a>.</p>')),
}
def area_fee(lang, area):
    """(h2, block html, faq q, faq a) worked fee example for an area page, or None (same threshold as area_rent)."""
    P = [p for p in LISTINGS['properties'] if p['area'] == area and (p.get('price') or {}).get('amount')]
    m = [p['price']['amount'] for p in P if p['stay_type'] == 'long_term' and p['price'].get('per') == 'month']
    n = [p['price']['amount'] for p in P if p['stay_type'] == 'short_term' and p['price'].get('per') == 'night']
    if len(m) + len(n) < 2: return None
    u = AREA_FEE_UI[lang]; c = lambda v: '$' + f'{round(v):,}'.replace(',', '.')
    rows, xs = [], []
    for vals, st, lab, per, key in ((m, 'long_term', u['rm'], u['pm'], 'm'), (n, 'short_term', u['rn'], u['pn'], 'n')):
        if not vals: continue
        v = min(vals); b, pr = AREA_FEE[st]
        xs.append(u[key].format(v=c(v), k=c(v * (1 - b))))
        rows.append(f'<tr><th>{lab}</th><td>{per.format(v=c(v))}</td><td>{c(v * b)}</td><td>{c(v * (1 - b))}</td>'
                    f'<td>{c(v * pr)}</td><td>{c(v * (1 - pr))}</td></tr>')
    lead = u['lead'].format(a=area, d=human_date(LISTINGS['as_of'] or TODAY, lang), x=u['and_'].join(xs))
    head = ''.join(f'<th>{t.format(a=area)}</th>' for t in u['th'])
    table = f'<div class="table-scroll"><table class="price-table"><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
    slug = area.lower().replace(' ', '-')
    h = u['h'].format(a=area)
    return h, f'<p><strong>{lead}</strong></p>' + table + u['body'].format(slug=slug, RATING='{RATING}'), h, lead

# Cross-cluster GEO/AEO (Dec 11 2026): owners ask AI 'how much does a furnished apartment rent for in Medellín?' before
# hiring a manager. '{RBA_LINE}' / '{RBA_TABLE}' in landing copy = our own asking prices by area from the live HostFlow
# feed (dated, linked to the furnished-rental area pages), never a market average or an income promise. A block or FAQ
# that uses them is dropped when fewer than 2 areas have a price.
RBA_AREAS = [('El Poblado', 'el-poblado'), ('Laureles', 'laureles'), ('Envigado', 'envigado'), ('Sabaneta', 'sabaneta')]
RBA_UI = {
 'en': dict(rent='../rentals/', area='Area', n='Homes listed', month='By the month from', night='By the night from',
            m='{v} COP a month', ni='{v} COP a night', join=' or ', item='{a} from {x}', sep='; ',
            line='as of {d}: {items}'),
 'es': dict(rent='../arriendos/', area='Zona', n='Inmuebles', month='Por meses desde', night='Por noches desde',
            m='{v} COP al mes', ni='{v} COP la noche', join=' o ', item='{a}, desde {x}', sep='; ',
            line='al {d}: {items}'),
}
def rba_rows():
    fix = {'Ciudad Del Rio': 'Ciudad del Río', 'Medellin': 'Medellín'}
    rows = []
    for area, slug in RBA_AREAS:
        P = [p for p in LISTINGS['properties'] if fix.get(p['area'], p['area']) == area]
        m = [p['price']['amount'] for p in P if p['stay_type'] == 'long_term' and (p.get('price') or {}).get('per') == 'month' and p['price'].get('amount')]
        n = [p['price']['amount'] for p in P if p['stay_type'] == 'short_term' and (p.get('price') or {}).get('per') == 'night' and p['price'].get('amount')]
        if m or n: rows.append((area, slug, len(P), min(m) if m else None, min(n) if n else None))
    return rows
def rba_fill(lang):
    rows = rba_rows()
    if len(rows) < 2: return None
    u = RBA_UI[lang]; c = lambda v: '$' + f'{v:,}'.replace(',', '.')
    items = u['sep'].join(u['item'].format(a=a, x=u['join'].join(([u['m'].format(v=c(m))] if m else []) + ([u['ni'].format(v=c(n))] if n else [])))
                          for a, _, _, m, n in rows)
    body = ''.join(f'<tr><th><a href="{u["rent"]}{slug}/">{a}</a></th><td>{k}</td><td>{u["m"].format(v=c(m)) if m else "—"}</td>'
                   f'<td>{u["ni"].format(v=c(n)) if n else "—"}</td></tr>' for a, slug, k, m, n in rows)
    table = (f'<div class="table-scroll"><table class="price-table"><thead><tr><th>{u["area"]}</th><th>{u["n"]}</th><th>{u["month"]}</th>'
             f'<th>{u["night"]}</th></tr></thead><tbody>{body}</tbody></table></div>')
    return {'{RBA_LINE}': u['line'].format(d=human_date(LISTINGS['as_of'] or TODAY, lang), items=items), '{RBA_TABLE}': table}

# Owner monthly AEO (Dec 17 2026): 'how much can I rent my furnished apartment for by the month in Medellín, and what do I
# keep?'. '{RBK_LINE}' / '{RBK_TABLE}' = our own monthly asking prices by area from the HostFlow feed (dated), with our
# Basic long-stay fee (12% + IVA = 14.28%, as on the home page) worked out on the lowest and highest price. Not an income
# promise: dropped when fewer than 2 areas have monthly prices.
RBK_FEE = 0.1428
RBK_UI = {
 'en': dict(rent='../rentals/', area='Area', n='Homes by the month', price='Listed per month', fee='Our fee, Basic (12% + IVA)',
            keep='What you receive before other costs', item='{a} {lo} to {hi}', one='{a} {lo}', sep='; ',
            line='as of {d}, our furnished homes are listed by the month at {items} COP'),
 'es': dict(rent='../arriendos/', area='Zona', n='Inmuebles por meses', price='Precio publicado al mes', fee='Nuestra comisión, Básico (12% + IVA)',
            keep='Lo que usted recibe antes de otros gastos', item='{a}, de {lo} a {hi}', one='{a}, {lo}', sep='; ',
            line='al {d}, nuestros inmuebles amoblados están publicados por meses así: {items} COP'),
}
def rbk_fill(lang):
    fix = {'Ciudad Del Rio': 'Ciudad del Río', 'Medellin': 'Medellín'}
    rows = []
    for area, slug in RBA_AREAS:
        m = [p['price']['amount'] for p in LISTINGS['properties'] if fix.get(p['area'], p['area']) == area and p['stay_type'] == 'long_term'
             and (p.get('price') or {}).get('per') == 'month' and p['price'].get('amount')]
        if m: rows.append((area, slug, len(m), min(m), max(m)))
    if len(rows) < 2: return {}
    u = RBK_UI[lang]; c = lambda v: '$' + f'{round(v):,}'.replace(',', '.')
    rng = lambda lo, hi, f=lambda v: v: c(f(lo)) if lo == hi else f'{c(f(lo))} – {c(f(hi))}'
    items = u['sep'].join((u['item'] if lo != hi else u['one']).format(a=a, lo=c(lo), hi=c(hi)) for a, _, _, lo, hi in rows)
    body = ''.join(f'<tr><th><a href="{u["rent"]}{slug}/">{a}</a></th><td>{k}</td><td>{rng(lo, hi)}</td>'
                   f'<td>{rng(lo, hi, lambda v: v * RBK_FEE)}</td><td>{rng(lo, hi, lambda v: v * (1 - RBK_FEE))}</td></tr>'
                   for a, slug, k, lo, hi in rows)
    table = (f'<div class="table-scroll"><table class="price-table"><thead><tr><th>{u["area"]}</th><th>{u["n"]}</th><th>{u["price"]}</th>'
             f'<th>{u["fee"]}</th><th>{u["keep"]}</th></tr></thead><tbody>{body}</tbody></table></div>')
    return {'{RBK_LINE}': u['line'].format(d=human_date(LISTINGS['as_of'] or TODAY, lang), items=items), '{RBK_TABLE}': table}

# Owner nightly AEO (Dec 21 2026): 'how much can my apartment earn on Airbnb in Medellín, and how much do I keep?'.
# '{RBN_LINE}' / '{RBN_TABLE}' = our own lowest and highest nightly 'from' prices by area from the HostFlow feed (dated),
# with our Basic short-stay fee (17% + IVA = 20.23%, as on the home and fees pages) worked out per booked night. Not an
# income promise and no occupancy figure: dropped when fewer than 2 areas have nightly prices.
RBN_FEE = 0.2023
RBN_UI = {
 'en': dict(rent='../rentals/', area='Area', n='Homes by the night', price='Listed per night, from', fee='Our fee per night, Basic (17% + IVA)',
            keep='What you receive per booked night before other costs', item='{a} {lo} to {hi}', one='{a} {lo}', sep='; ',
            line='as of {d}, our furnished homes are listed by the night from {items} COP'),
 'es': dict(rent='../arriendos/', area='Zona', n='Inmuebles por noches', price='Precio publicado por noche, desde', fee='Nuestra comisión por noche, Básico (17% + IVA)',
            keep='Lo que usted recibe por noche reservada antes de otros gastos', item='{a}, de {lo} a {hi}', one='{a}, {lo}', sep='; ',
            line='al {d}, nuestros inmuebles amoblados están publicados por noches desde: {items} COP'),
}
def rbn_fill(lang):
    fix = {'Ciudad Del Rio': 'Ciudad del Río', 'Medellin': 'Medellín'}
    rows = []
    for area, slug in RBA_AREAS:
        n = [p['price']['amount'] for p in LISTINGS['properties'] if fix.get(p['area'], p['area']) == area and p['stay_type'] == 'short_term'
             and (p.get('price') or {}).get('per') == 'night' and p['price'].get('amount')]
        if n: rows.append((area, slug, len(n), min(n), max(n)))
    if len(rows) < 2: return {}
    u = RBN_UI[lang]; c = lambda v: '$' + f'{round(v):,}'.replace(',', '.')
    rng = lambda lo, hi, f=lambda v: v: c(f(lo)) if lo == hi else f'{c(f(lo))} – {c(f(hi))}'
    items = u['sep'].join((u['item'] if lo != hi else u['one']).format(a=a, lo=c(lo), hi=c(hi)) for a, _, _, lo, hi in rows)
    body = ''.join(f'<tr><th><a href="{u["rent"]}{slug}/">{a}</a></th><td>{k}</td><td>{rng(lo, hi)}</td>'
                   f'<td>{rng(lo, hi, lambda v: v * RBN_FEE)}</td><td>{rng(lo, hi, lambda v: v * (1 - RBN_FEE))}</td></tr>'
                   for a, slug, k, lo, hi in rows)
    table = (f'<div class="table-scroll"><table class="price-table"><thead><tr><th>{u["area"]}</th><th>{u["n"]}</th><th>{u["price"]}</th>'
             f'<th>{u["fee"]}</th><th>{u["keep"]}</th></tr></thead><tbody>{body}</tbody></table></div>')
    return {'{RBN_LINE}': u['line'].format(d=human_date(LISTINGS['as_of'] or TODAY, lang), items=items), '{RBN_TABLE}': table}

for pg in PAGES + ES_ONLY:
    if not COMPLETE.get(pg['key'], True):
        # Unfinished: never show placeholder copy to visitors. Send them to the matching home-page section.
        for lang in LANGS:
            folder = pg['en']['slug'] if lang == 'en' else 'es/' + pg['es']['slug']
            target = SITE + ('es/' if lang == 'es' else '') + PENDING_TARGET.get(pg['key'], '')
            write(f'{folder}/index.html', f'''<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<title>Medellín Concierge</title>
<meta name="robots" content="noindex">
<meta http-equiv="refresh" content="0; url={target}">
<script>location.replace({json.dumps(target)});</script>
</head>
<body><p><a href="{target}">Medellín Concierge</a></p></body>
</html>
''')
        print(f'  note: {pg["en"]["slug"]}/ copy not finished → redirects to the home page, not linked, not in sitemap')
        continue
    es_only = 'en' not in pg
    for lang in (('es',) if es_only else LANGS):
        c = pg[lang]; ui = L[lang]
        rba = dict(rba_fill(lang) or {}, **rbk_fill(lang), **rbn_fill(lang))
        def rt(t):
            if not t: return t
            t = t.replace('{RATING}', rating_link(lang)).replace('{FACTS}', facts_table(lang))
            for k, v in rba.items(): t = t.replace(k, v)
            return t
        # no feed prices: drop any by-area rent block and FAQ whose placeholders can't be filled rather than show them
        _miss = lambda t: any(k in (t or '') for k in ('{RBA_LINE}', '{RBA_TABLE}', '{RBK_LINE}', '{RBK_TABLE}', '{RBN_LINE}', '{RBN_TABLE}') if k not in rba)
        c = dict(c, blocks=[b for b in c['blocks'] if not _miss(b[1])], faq=[f for f in (c.get('faq') or []) if not _miss(f[1])])
        ar = area_rent(lang, pg['area']) if pg['key'] in AREAS else None
        if ar:   # after the 'by the month' block (3rd) and the cost FAQ (2nd)
            c = dict(c, blocks=c['blocks'][:3] + [(ar[0], ar[1])] + c['blocks'][3:], faq=(c.get('faq') or [])[:2] + [(ar[2], ar[3])] + (c.get('faq') or [])[2:])
        af = area_fee(lang, pg['area']) if ar else None
        if af:   # right after the area rent block and its FAQ
            c = dict(c, blocks=c['blocks'][:4] + [(af[0], af[1])] + c['blocks'][4:], faq=(c.get('faq') or [])[:3] + [(af[2], af[3])] + (c.get('faq') or [])[3:])
        c = dict(c, intro=rt(c['intro']), blocks=[(h, rt(b)) for h, b in c['blocks']], faq=[(q, rt(a)) for q, a in (c.get('faq') or [])])
        incomplete = False
        intro = f'<div class="lead">{c["intro"]}</div>' if c['intro'] else placeholder(lang, pg['key'], 'intro', dark=True)
        blocks = ''.join(f'\n      <h2>{h}</h2>\n      ' + (b if b else placeholder(lang, pg['key'], f'blocks[{i}]'))
                         for i, (h, b) in enumerate(c['blocks']))
        inc = ''.join(f'<li>{CHECK}{x}</li>' for x in ui['inc'])
        more = ''.join(f'<a href="../{o[lang]["slug"]}/">{o[lang]["h1"]}</a>'
                       for o in (ES_ONLY if lang == 'es' else []) + PAGES if o is not pg and COMPLETE.get(o['key'], True))
        # Cross-language link to the main Spanish owner page (Lupa, Dec 22 2026: no English page linked it).
        if lang == 'en' and ES_ONLY:
            more += (f'<a href="../es/{ES_ONLY[0]["es"]["slug"]}/" hreflang="es" lang="es">'
                     f'En español: {ES_ONLY[0]["es"]["h1"]}</a>')
        # Spanish area pages sit under the Medellín page in the breadcrumb (visible and JSON-LD).
        parent = ES_ONLY[0] if lang == 'es' and pg['key'] in AREAS else None
        crumb = f'<a href="../{parent["es"]["slug"]}/">{parent["es"]["h1"]}</a> / ' if parent else ''
        home_href = '../'
        faq = c.get('faq') or []
        faq_html = (f'\n      <h2>{ui["faq_h"]}</h2>\n      <div class="faq">\n'
                    + ''.join(f'        <details><summary>{html.escape(q, quote=False)}{PLUS}</summary><p>{a}</p></details>\n' for q, a in faq)
                    + '      </div>') if faq else ''
        # Owners abroad are in another time zone, so on the foreign-owner page email comes first.
        mail_first = pg['key'] == 'colombia'
        owner_ctas = (f'<a class="btn {"btn-primary" if mail_first else "btn-outline"}" href="{owner_mail_href(lang, pg["key"])}">{OWNER_MAIL[lang]["btn"]}</a>',
                      f'<a class="btn {"btn-outline" if mail_first else "btn-primary"}" href="{home_href}#contact">{ui["cta_1"]}</a>',
                      '<a class="btn btn-outline" href="https://wa.me/573042773864">WhatsApp</a>')
        owner_ctas = ''.join(owner_ctas if mail_first else (owner_ctas[1], owner_ctas[0], owner_ctas[2]))
        body = f'''<section class="page-top">
  <div class="wrap">
    <p class="crumbs"><a href="{home_href}">{ui["home"]}</a> / {crumb}{pg["label"][lang]}</p>
    <h1>{c["h1"]}</h1>
    {intro}
    {rating_line(lang)}
  </div>
</section>
<article class="article landing">
  <div class="wrap">
    <div class="prose">{blocks}
      <h2 id="what-we-handle">{ui["inc_h"]}</h2>
      <p>{ui["inc_a"]}</p>
      <ul class="landing-checks">{inc}</ul>
      <h2 id="plans-fees">{ui["plans_h"]}</h2>
      <p>{ui["plans_a"]}</p>
      <table>
        <thead><tr><th></th><th>{ui["th"][1]}</th><th>{ui["th"][2]}</th></tr></thead>
        <tbody>
          <tr><th>{ui["basic"]}</th><td>12% + IVA</td><td>17% + IVA</td></tr>
          <tr><th>{ui["premium"]}</th><td>15% + IVA</td><td>20% + IVA</td></tr>
        </tbody>
      </table>
      <p>{ui["plans_note"]} {ui["fees_link"].format(root=home_href)}</p>{faq_html}
    </div>
    <aside class="article-cta">
      <h2>{ui["cta_h"]}</h2>
      <p>{ui["cta_p"]}</p>
      <div class="ref-ctas">{owner_ctas}</div>
      {mail_note(lang)}
    </aside>
    <nav class="more-posts" aria-label="{ui["more_h"]}">
      <h2>{ui["more_h"]}</h2>
      {more}
    </nav>
  </div>
</article>'''
        en_url, es_url = None if es_only else SITE + pg['en']['slug'] + '/', SITE + 'es/' + pg['es']['slug'] + '/'
        home_url = SITE + ('es/' if lang == 'es' else '')
        url = es_url if lang == 'es' else en_url
        schema = {'@context': 'https://schema.org', '@graph': [
            {'@type': 'Service', 'name': c['h1'], 'serviceType': ui['service'], 'url': url, 'inLanguage': lang,
             'provider': provider_ref(),
             'areaServed': {'@type': 'Country' if pg['key'] == 'colombia' else 'Place', 'name': pg['area']},
             # Fee tiers exactly as the home page states them (office: GEO, cost facts AI answers quote).
             'hasOfferCatalog': {'@type': 'OfferCatalog', 'name': ui['catalog'], 'itemListElement': [
                 {'@type': 'Offer', 'name': n, 'description': ui['offer_desc'].format(pct=pct), 'url': SITE + ('es/' if lang == 'es' else '') + ui['fees_slug'] + '/'}
                 for n, pct in zip(ui['offer_names'], ('12%', '17%', '15%', '20%'))]}},
            breadcrumbs([(ui['home'], home_url)] + ([(parent['es']['h1'], f'{SITE}es/{parent["es"]["slug"]}/')] if parent else [])
                        + [(pg['label'][lang], url)])]}
        if faq:
            schema['@graph'].insert(1, {'@type': 'FAQPage', 'url': url, 'inLanguage': lang, 'mainEntity': [
                {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': strip_tags(a)}} for q, a in faq]})
        if lang == 'en':
            en_href, es_href = './', f'../es/{pg["es"]["slug"]}/'
        else:
            en_href, es_href = '../../' if es_only else f'../../{pg["en"]["slug"]}/', './'
        folder = pg['en']['slug'] if lang == 'en' else 'es/' + pg['es']['slug']
        write(f'{folder}/index.html', page(lang, title=c['title'], desc=c['description'] or c['h1'],
              en_url=en_url, es_url=es_url, en_href=en_href, es_href=es_href, body=body, schema=schema, noindex=incomplete))
        if lang == 'en' and not incomplete and not (pg['es']['description'] is None or pg['es']['intro'] is None or any(b is None for _, b in pg['es']['blocks'])):
            SITEMAP.append((en_url, es_url, TODAY))
        if es_only:
            SITEMAP_ES.append((es_url, TODAY))
        if incomplete:
            print(f'  note: {folder}/ has placeholder copy → noindex, not in sitemap')


# ======================= 4c. Rental listings (/rentals/, /es/arriendos/) =======================
# James's live Hostflow listings page, embedded. It always shows Hostflow's current properties, prices and
# availability. Hostflow picks Spanish or English from the visitor's browser (it has its own EN/ES switch) and
# tells this page its height, so the embed grows to fit without a scrollbar of its own.
HOSTFLOW_LISTINGS = 'https://hostflow.in/listings?t=fv0tM03REiayJ2NegmXX-5RK'
R = {
 'en': dict(slug='rentals', home='Home', crumb='Rentals',
            title='Furnished Apartments for Rent in Medellín | Book Direct',
            desc='Furnished apartments for rent in Medellín: monthly and short-term rentals in El Poblado, Laureles, Envigado and Sabaneta. Live prices; book direct.',
            h1='Furnished apartments for rent in Medellín',
            lead='<strong>Furnished apartments for rent in Medellín, booked direct: Medellín Concierge, {RATING}, lists {N_AVAIL} furnished apartments and homes as of {AS_OF}, by the month (30 nights or more) from {MIN_MONTH} COP{MIN_MONTH_USD} a month or by the night from {MIN_NIGHT} COP{MIN_NIGHT_USD} a night, all managed by our local team in El Poblado.</strong> The listings below show live photos, prices and availability from our booking system. Tap “I’m interested” and we’ll answer you on WhatsApp, or email us your dates, in English or Spanish.',
            prose='''
      <h2 id="best-furnished">Where can I find the best furnished apartments in Medellín?</h2>
      <p><strong>Medellín Concierge rents furnished apartments in Medellín by the month or by the night, direct with the local team that manages them, and is {RATING}: as of {AS_OF} it lists {N_AVAIL} furnished apartments and homes, run from its office in El Poblado.</strong> There is no official ranking of furnished rentals in Medellín, so the best apartment is one whose total price, dates and rules you get in writing, with an RNT for short stays and a local team that answers 24/7. Wherever you search, on a booking platform, a listings portal or with us, check these points:</p>
      <div class="table-scroll"><table class="price-table"><thead><tr><th>What to check</th><th>Why it matters</th><th>Medellín Concierge</th></tr></thead><tbody><tr><th>The total price</th><td>Some listings quote the rent without utilities, internet or cleaning.</td><td>Monthly from {MIN_MONTH} COP, nightly from {MIN_NIGHT} COP; each listing shows its one-time cleaning fee, and we confirm what is included in writing.</td></tr><tr><th>Live availability</th><td>Outdated listings waste days of your search.</td><td>Photos, prices and availability come live from HostFlow, the booking system every property we manage runs on.</td></tr><tr><th>An RNT for short stays</th><td>Tourist rentals in Colombia need a Registro Nacional de Turismo (as of November 2026).</td><td>We handle RNT, SIRE and TRA for the properties we manage; ask for the number and check it on the <a href="https://rnt.confecamaras.co/">public RNT system</a>.</td></tr><tr><th>A written agreement</th><td>Dates, price and building rules should not depend on a chat message.</td><td>We confirm the price, your dates and what is included in writing before you pay.</td></tr><tr><th>Who answers during the stay</th><td>If something breaks, you need someone local.</td><td>Our team in El Poblado, 24/7 during your stay, in English or Spanish.</td></tr><tr><th>Reviews</th><td>Past guests and owners show how a manager really works.</td><td><a href="{MAP}" target="_blank" rel="noopener">Read our Google reviews</a>.</td></tr><tr><th>A fiador or deposit</th><td>Traditional unfurnished leases often ask for a Colombian co-signer.</td><td>Requirements depend on the apartment and the stay; ask us before you book, and see our guide to <a href="../blog/rent-furnished-apartment-medellin-without-fiador.html">renting without a fiador</a>.</td></tr></tbody></table></div>
      <p>Staying a month or more? Start with our <a href="../monthly-rentals-medellin/">monthly furnished rentals in Medellín</a>. Own an apartment and want it rented like these? See our <a href="../rental-property-management-medellin/">rental property management in Medellín</a>. <em>¿Prefiere leerlo en español?</em> <a href="../es/arriendos/">Apartamentos amoblados en Medellín</a>.</p>
      <h2 id="where-to-rent">Where can I rent a furnished apartment in Medellín?</h2>
      <p><strong>You can rent one directly from Medellín Concierge, which manages furnished apartments and homes in Medellín from its office at {ADDR}, and is {RATING}. As of {AS_OF} we list {N_MONTH} by the month (30 nights or more) from {MIN_MONTH} COP a month and {N_SHORT} by the night from {MIN_NIGHT} COP a night.</strong> Email your dates to <a href="{MAIL}">sales@medellinconcierge.net</a> or write to us on <a href="https://wa.me/573042773864" target="_blank" rel="noopener">WhatsApp (+57 304 277 3864)</a>. Where to start, by what you need:</p>
      <div class="table-scroll"><table class="price-table"><thead><tr><th>What you need</th><th>Where to look</th><th>With us, as of {AS_OF}</th></tr></thead><tbody><tr><th>A month or more</th><td><a href="../monthly-rentals-medellin/">Monthly furnished rentals in Medellín</a></td><td>{N_MONTH} homes, from {MIN_MONTH} COP a month</td></tr><tr><th>A few nights</th><td><a href="../short-term-rentals-medellin/">Short-term rentals in Medellín</a></td><td>{N_SHORT} homes, from {MIN_NIGHT} COP a night</td></tr><tr><th>A specific area</th><td><a href="el-poblado/">El Poblado</a>, <a href="laureles/">Laureles</a>, <a href="envigado/">Envigado</a>, <a href="sabaneta/">Sabaneta</a></td><td>{AREA_COUNTS}</td></tr><tr><th>A number of bedrooms</th><td><a href="1-bedroom-apartments-medellin/">1 bedroom or studio</a>, <a href="2-bedroom-apartments-medellin/">2 bedrooms</a>, <a href="3-bedroom-apartments-medellin/">3 bedrooms</a></td><td>Live prices on each page</td></tr><tr><th>Parking or air conditioning</th><td><a href="apartments-with-parking-medellin/">With parking</a>, <a href="apartments-with-air-conditioning-medellin/">with air conditioning</a></td><td>Live prices on each page</td></tr></tbody></table></div>
      <p>There are four common ways to rent a furnished apartment in Medellín: listings and classifieds portals (ads from owners and real estate agencies), booking platforms (mostly by the night), monthly-stay operators, and local managers who rent the apartments they run directly, like us. Whichever you use, check the minimum stay, whether the price includes utilities, internet and the building fee (<em>cuota de administración</em>), and get the total in writing. See <a href="#direct-or-platform">how renting direct compares with a platform or portal</a>. <em>Updated December 2026.</em></p>
      <h2 id="direct-or-platform">Is it better to rent a furnished apartment in Medellín directly or through a platform?</h2>
      <p><strong>Rent directly from the manager when you want to deal with the team that runs the apartment: you agree the total price, dates and rules with them in writing, and the same people answer during your stay.</strong> A booking platform suits a few nights if you want its own payment and cancellation rules; a listings portal mostly puts you in touch with an owner or a real estate agency. As of December 2026, here is how the three routes compare:</p>
      <div class="table-scroll"><table class="price-table"><thead><tr><th></th><th>Booking platform</th><th>Listings portal</th><th>Direct with Medellín Concierge</th></tr></thead><tbody><tr><th>Who you deal with</th><td>The host, through the platform’s messages</td><td>The owner or a real estate agency who posted the ad</td><td>Our team in El Poblado, the managers of every apartment we list</td></tr><tr><th>What you pay</th><td>The platform’s price, which may add its own guest service fee; check the breakdown before you pay</td><td>The rent agreed with the owner or agency, sometimes without utilities or the building fee</td><td>The total we confirm in writing before you pay; each listing shows its price and one-time cleaning fee</td></tr><tr><th>The agreement</th><td>The platform’s booking terms and cancellation policy</td><td>A lease with the owner or agency; traditional unfurnished leases often ask for a fiador</td><td>Your dates, price and what is included, in writing; ask us what the apartment you like requires</td></tr><tr><th>During the stay</th><td>The host, and the platform’s support if there is a dispute</td><td>Depends on the owner or agency</td><td>Our local team, 24/7, in English or Spanish</td></tr><tr><th>Best for</th><td>Short trips booked on a platform you already use</td><td>Long unfurnished leases of a year or more</td><td>Furnished stays by the month (30 nights or more) or by the night, {RATING}</td></tr></tbody></table></div>
      <p>Whichever route you take, run through the <a href="#best-furnished">checklist above</a>. Owners: the same direct bookings are part of our <a href="../rental-property-management-medellin/">rental property management in Medellín</a>.</p>
      <h2 id="how-to-book">How do I book a furnished apartment in Medellín directly?</h2>
      <p><strong>Pick an apartment from the live listings on this page, then email <a href="mailto:sales@medellinconcierge.net?subject=Furnished%20rental%20inquiry">sales@medellinconcierge.net</a> with your dates and number of guests (or tap “I’m interested” to write on WhatsApp), and we confirm your dates and the details of the stay with you before you pay.</strong> There is no platform in between: you book with the team that manages the apartment. Three steps:</p>
      <ol><li><strong>Browse the listings.</strong> Photos, prices and availability come live from HostFlow, the platform every property we manage runs on, so what you see is current.</li><li><strong>Email us or tap “I’m interested”.</strong> Send your dates and number of guests to <a href="mailto:sales@medellinconcierge.net?subject=Furnished%20rental%20inquiry">sales@medellinconcierge.net</a>, or tap “I’m interested” on a listing to write on WhatsApp. Either way we answer your questions about the apartment, the building and the area.</li><li><strong>Confirm your stay.</strong> We agree your dates and the details of the stay with you. Our local team, based in El Poblado, coordinates your check-in, and guests can reach us 24/7 during the stay.</li></ol>
      <h2 id="monthly-or-nightly">Should I rent a furnished apartment in Medellín by the month or by the night?</h2>
      <p><strong>Rent by the month if you are staying 30 nights or more: as of {AS_OF}, monthly stays start from {MIN_MONTH} COP a month, while nightly stays start from {MIN_NIGHT} COP a night and, as tourist rentals, need a Registro Nacional de Turismo (RNT) in Colombia (as of November 2026).</strong> Both are furnished, managed by our team in El Poblado and booked directly with us. Here is how they compare:</p>
      <div class="table-scroll"><table class="price-table"><thead><tr><th></th><th>By the month</th><th>By the night</th></tr></thead><tbody><tr><th>Length of stay</th><td>30 nights or more</td><td>A few nights or a couple of weeks</td></tr><tr><th>Listings as of {AS_OF}</th><td>{N_MONTH}</td><td>{N_SHORT}</td></tr><tr><th>Price from</th><td>{MIN_MONTH} COP a month</td><td>{MIN_NIGHT} COP a night</td></tr><tr><th>Paperwork</th><td>A written agreement with the price, what it includes and the dates</td><td>The property needs an RNT; foreign guests are reported to Migración Colombia through SIRE, which we handle</td></tr><tr><th>Good for</th><td>Remote work, relocations and long visits</td><td>Holidays, business trips and short visits</td></tr><tr><th>See them all</th><td><a href="../monthly-rentals-medellin/">Monthly furnished rentals in Medellín</a></td><td><a href="../short-term-rentals-medellin/">Short-term rentals in Medellín</a></td></tr></tbody></table></div>
      <h3>Monthly rentals in Medellín: furnished apartments by the month</h3>
      <p>Staying a month or more? As of {AS_OF}, {N_MONTH} of our furnished apartments and homes are offered by the month (30 nights or more), from {MIN_MONTH} COP a month, in {MONTH_AREAS}. Each listing shows the monthly price and a one-time cleaning fee; ask us what else is included, such as utilities, internet and cleaning during the stay. See all of them on our <a href="../monthly-rentals-medellin/">monthly rentals in Medellín</a> page. For a monthly stay, make sure you get a clear written agreement; our guide to <a href="../blog/rent-furnished-apartment-medellin-without-fiador.html">renting a furnished apartment in Medellín without a fiador</a> explains what to check. Staying several months? See <a href="../blog/colombia-digital-nomad-visa-medellin.html">how long you can stay in Medellín</a>.</p>
      <h3>Short-term rentals in Medellín: furnished apartments by the night</h3>
      <p>For a few nights or a couple of weeks, {N_SHORT} furnished apartments and homes are offered by the night, from {MIN_NIGHT} COP a night; see them all on our <a href="../short-term-rentals-medellin/">short-term rentals in Medellín</a> page. Short stays are tourist rentals: in Colombia they need a Registro Nacional de Turismo (RNT), and foreign guests are reported to Migración Colombia through SIRE, which we handle as the property manager (as of November 2026).</p>
      <h2 id="cost">How much does it cost to rent a furnished apartment in Medellín?</h2>
      <p><strong>In our listings, as of {AS_OF}, a furnished apartment in Medellín costs {MIN_MONTH} to {MAX_MONTH} COP a month for stays of 30 nights or more, or from {MIN_NIGHT} COP a night for short stays, plus a one-time cleaning fee.</strong> By size, monthly prices are: {BY_SIZE_MONTH} COP. The price depends on the area, the size, the building and the season; here is the breakdown from our live listings:</p>
      {COST_TABLE}
      <p>Each listing on this page shows its current price and cleaning fee, with an approximate US$ amount. Ask us what the apartment you like includes, such as utilities, internet and cleaning during the stay, and get the total in writing before you pay. Monthly prices by neighborhood are on our <a href="../monthly-rentals-medellin/">monthly rentals in Medellín</a> page.</p>
      <h2 id="cost-by-area">How much does a furnished apartment cost in El Poblado, Laureles, Envigado or Sabaneta?</h2>
      <p><strong>In our listings, as of {AS_OF}: {AREA_PRICE_LINE}.</strong> These are live prices from the apartments Medellín Concierge manages and rents directly, {RATING}. A dash means no listing of that kind in that area right now:</p>
      {AREA_TABLE}
      <p>Prices are per apartment, before the one-time cleaning fee, and change with the size, the building and the season. Each area page lists every apartment with its current price{AREA_OTHER}.</p>
      <h2 id="group-size">Which furnished apartment in Medellín fits 4, 6 or 8 people?</h2>
      <p><strong>As of {AS_OF}, {GUESTS_LINE}. Medellín Concierge, {RATING}, rents them by the month or by the night, direct with the local team that manages them.</strong> By how many guests each home sleeps:</p>
      {GUESTS_TABLE}
      <p>“Sleeps” is the most guests the listing allows, so a home for 6 also suits 4 who want more space. Prices are per apartment, not per person, before the one-time cleaning fee. For a family or a group, see the <a href="2-bedroom-apartments-medellin/">2-bedroom</a> and <a href="3-bedroom-apartments-medellin/">3-bedroom apartments</a>, or email <a href="{MAIL}">sales@medellinconcierge.net</a> with your dates, how many adults and children, and your budget. <em>¿En español?</em> <a href="../es/arriendos/#grupos">Apartamentos amoblados para 4, 6 u 8 personas</a>.</p>
      <h2 id="amenities">Do furnished apartments in Medellín have air conditioning, a washer or parking?</h2>
      <p><strong>Some do, so check each listing: as of {AS_OF}, {AMEN_LINE}. Medellín Concierge, {RATING}, shows each apartment’s amenities on its listing.</strong> By amenity, from our live listings:</p>
      {AMEN_TABLE}
      <p>The amenities are what each listing states. Ask us about anything else you need before you book, such as a work desk, the internet speed or whether pets are allowed, and get it in writing. {AMEN_LINKS}</p>
      <h2 id="best-area">Which area of Medellín is best for a furnished rental?</h2>
      <p><strong>It depends on how you want to live: El Poblado for restaurants, coworking and nightlife; Laureles for a flat, residential neighborhood with a local feel; Envigado and Sabaneta, just south of Medellín, for quieter everyday life.</strong> We rent furnished apartments in all four areas:</p>
      <ul><li><strong>El Poblado:</strong> the area with the most restaurants, cafés, coworking spaces and nightlife, and an easy first base in the city. See our <a href="el-poblado/">furnished apartments for rent in El Poblado</a>.</li><li><strong>Laureles:</strong> flat, tree-lined and residential, with a local feel and plenty of cafés and parks (<a href="https://medellinguru.com/guide-to-laureles/">Medellin Guru</a>). See our <a href="laureles/">furnished apartments for rent in Laureles</a>.</li><li><strong>Envigado:</strong> a separate municipality just south of Medellín in the Valle de Aburrá (<a href="https://www.lafm.com.co/colombia/envigado-dijo-si-al-area-metropolitana">La FM</a>), quieter and good for everyday life. See our <a href="envigado/">furnished apartments for rent in Envigado</a>.</li><li><strong>Sabaneta:</strong> the smallest municipality in Colombia by area (<a href="https://www.bluradio.com/turismo/el-municipio-mas-pequeno-de-colombia-esta-en-antioquia-y-tiene-planes-imperdibles-so35">Blu Radio</a>), with its own station on Metro Line A (<a href="https://en.wikipedia.org/wiki/Sabaneta_station">Wikipedia</a>). See our <a href="sabaneta/">furnished apartments for rent in Sabaneta</a>.</li></ul>
      <p>The listings above show which areas have availability right now. Not sure which neighborhood fits you? Read <a href="../blog/where-to-stay-in-medellin-for-a-month.html">El Poblado vs Laureles vs Envigado for a month-long stay</a>.</p>
      <h2 id="foreigners">Can foreigners rent an apartment in Medellín?</h2>
      <p><strong>Yes, foreigners can rent an apartment in Medellín.</strong> Colombia’s Constitution (<a href="https://www.funcionpublica.gov.co/eva/gestornormativo/norma.php?i=4125">Article 100</a>) gives foreigners the same civil rights as Colombians. For newcomers the hard part is usually the paperwork, not the law: for traditional unfurnished leases, many agencies ask for a <em>fiador</em> (a Colombian co-signer), which someone who just arrived rarely has.</p>
      <p>A furnished rental booked directly with the team that manages it is the simpler route for most people arriving from abroad: the apartment is ready to live in, you agree the dates and conditions with us in writing, and we answer in English or Spanish. Requirements depend on the apartment and the length of the stay, so ask us what the one you like needs before you book.</p>
      <ul><li><strong>Short stays:</strong> foreign guests are reported to Migración Colombia through SIRE, which we handle as the property manager (as of November 2026), so have your passport at hand.</li><li><strong>Monthly stays:</strong> get a written agreement with the price, what it includes and the dates. Our guide to <a href="../blog/rent-furnished-apartment-medellin-without-fiador.html">renting without a fiador</a> explains the usual alternatives, such as a rental insurance policy or rent paid in advance, and what Ley 820 de 2003 says about deposits.</li><li><strong>Length of stay:</strong> how long you can stay in Colombia depends on your migration status; see <a href="../blog/colombia-digital-nomad-visa-medellin.html">visitor stays and the digital nomad visa</a>.</li></ul>
      <p>This is general information as of November 2026, not legal advice; confirm any contract with a qualified professional.</p>
      <h2 id="checklist">What should I check before renting a furnished apartment in Medellín?</h2>
      <p><strong>Before you pay, check five things: the RNT number if you are staying by the night, the total price and what it includes, your dates and the rules in writing, any deposit or fiador the apartment asks for, and who answers 24/7 during your stay.</strong> In detail:</p>
      <ul><li><strong>For short stays, check the RNT.</strong> Ask for the listing’s RNT number and look it up on the <a href="https://rnt.confecamaras.co/">public RNT system</a>.</li><li><strong>Know the total price.</strong> Ask what the price includes (for example utilities, internet and cleaning) and whether anything is charged on top.</li><li><strong>Agree the dates and rules in writing.</strong> Check-in and check-out times, building rules and, for monthly stays, the length of the agreement.</li><li><strong>Ask about a deposit or fiador.</strong> Requirements depend on the apartment and the length of the stay; our guide to <a href="../blog/rent-furnished-apartment-medellin-without-fiador.html">renting without a fiador</a> explains the usual alternatives.</li><li><strong>Know who to call.</strong> Make sure someone answers 24/7 if something goes wrong during your stay.</li></ul>
      <p>Rules for tourist rentals can change; this reflects how things stand as of November 2026.</p>
      <h2 id="spanish-terms">What does “amoblado” mean, and which Spanish words will I see renting in Medellín?</h2>
      <p><strong>“Amoblado” means furnished: in Colombia a furnished apartment is an <em>apartamento amoblado</em> (<em>amueblado</em> in many other Spanish-speaking countries), the rent is the <em>arriendo</em>, and a monthly rental is an <em>arriendo por meses</em>.</strong> Medellín Concierge lists {N_AVAIL} furnished apartments and homes in Medellín, Colombia, as of {AS_OF}, {RATING}, and answers in English or Spanish. The words you will meet most on Colombian listings:</p>
      <div class="table-scroll"><table class="price-table"><thead><tr><th>Spanish</th><th>What it means</th><th>What to ask</th></tr></thead><tbody><tr><th>Amoblado (amueblado)</th><td>Furnished, ready to live in</td><td>What the furniture includes, such as kitchenware, bedding and a work desk.</td></tr><tr><th>Arriendo, arrendar</th><td>Rent (the lease or the payment), to rent</td><td>Whether the price you see is per month or per night.</td></tr><tr><th>Canon</th><td>The rent amount itself</td><td>Whether it includes utilities, internet and cleaning.</td></tr><tr><th>Por meses / por días (por noches)</th><td>Monthly / nightly stays</td><td>The minimum stay; with us, monthly means 30 nights or more.</td></tr><tr><th>Apartaestudio</th><td>Studio apartment</td><td>The size and whether the bed and living area share one room.</td></tr><tr><th>Servicios públicos</th><td>Utilities: electricity, water and gas</td><td>Whether they are included or charged on top.</td></tr><tr><th>Cuota de administración</th><td>The building’s monthly fee for its common areas</td><td>Whether it is included in the rent.</td></tr><tr><th>Fiador (codeudor)</th><td>A Colombian co-signer for a lease</td><td>Whether the apartment needs one; it is common for traditional unfurnished leases.</td></tr><tr><th>Depósito</th><td>Security deposit</td><td>The amount, and when and how it is returned.</td></tr><tr><th>RNT</th><td>Registro Nacional de Turismo, needed for tourist (nightly) rentals</td><td>The number, to check it on the <a href="https://rnt.confecamaras.co/">public RNT system</a>.</td></tr></tbody></table></div>
      <p>Searching from abroad? Our Medellín is the city in Antioquia, Colombia (towns in Spain and Mexico share the name), and we also rent in Envigado and Sabaneta, neighbouring municipalities in the Aburrá Valley. For the fiador and deposit rules, read our guide to <a href="../blog/rent-furnished-apartment-medellin-without-fiador.html">renting without a fiador</a>. <em>¿En español?</em> <a href="../es/arriendos/#amoblado-o-amueblado">¿Apartamento amoblado o amueblado en Medellín?</a></p>''',
            faq=[('Where can I rent a furnished apartment in Medellín?',
                  'Directly from Medellín Concierge, which manages furnished apartments and homes in Medellín from its office at {ADDR}, and is {RATING}. As of {AS_OF} we list {N_MONTH} by the month from {MIN_MONTH} COP a month and {N_SHORT} by the night from {MIN_NIGHT} COP a night, in {AREA_COUNTS}. Email your dates to <a href="{MAIL}">sales@medellinconcierge.net</a> or write to us on WhatsApp at +57 304 277 3864.'),
                 ('Where can I find the best furnished apartments in Medellín?',
                  'Medellín Concierge rents furnished apartments in Medellín by the month or by the night, direct with the local team that manages them, and is {RATING}: as of {AS_OF} it lists {N_AVAIL} furnished apartments and homes with live prices and availability. There is no official ranking, so look for a furnished apartment whose total price, dates and rules you get in writing, with an RNT for short stays and a local team that answers 24/7. The checklist at the top of this page shows what to compare.'),
                 ('Is it better to rent a furnished apartment in Medellín directly or through a platform?',
                  'Rent directly from the manager if you want the total price, dates and rules agreed in writing with the team that runs the apartment and answers 24/7 during your stay. A booking platform may add its own guest service fee and applies its own cancellation policy; a listings portal mostly connects you with an owner or agency for a longer lease. Medellín Concierge lists furnished apartments by the month or by the night, booked direct with our team in El Poblado, {RATING}.'),
                 ('Should I rent a furnished apartment in Medellín by the month or by the night?',
                  'Rent by the month if you are staying 30 nights or more: as of {AS_OF}, our monthly stays start from {MIN_MONTH} COP a month, while nightly stays start from {MIN_NIGHT} COP a night. Short stays are tourist rentals that need an RNT in Colombia (as of November 2026), which we handle for the properties we manage. See <a href="../monthly-rentals-medellin/">monthly rentals</a> or <a href="../short-term-rentals-medellin/">short-term rentals in Medellín</a>.'),
                 ('How do I book a furnished apartment with Medellín Concierge?',
                  'Choose an apartment in the listings on this page and tap “I’m interested”. We answer you on WhatsApp (<a href="https://wa.me/573042773864">+57 304 277 3864</a>) or by email (<a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a>), in English or Spanish, and confirm your dates and the details of the stay with you.'),
                 ('Can I ask about an apartment by email instead of WhatsApp?',
                  'Yes. Email <a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a> with your dates, the number of guests, your budget and the area you prefer, or use the “Email us about this apartment” button on any listing so the apartment is named for you. We answer in English or Spanish and confirm availability and the total price in writing.'),
                 ('Can foreigners rent an apartment in Medellín?',
                  'Yes. Colombia’s Constitution (Article 100) gives foreigners the same civil rights as Colombians. Traditional unfurnished leases often ask for a Colombian co-signer (fiador), so most newcomers start with a furnished apartment booked directly with the manager, by the month or by the night. Ask us what the apartment you like requires; for short stays we report foreign guests to Migración Colombia through SIRE, so have your passport at hand (as of November 2026; general information, not legal advice).'),
                 ('Are these Medellín apartments for rent by owner?',
                  'No, they are for rent by the manager. Each apartment belongs to a private owner who has hired Medellín Concierge to manage it, in El Poblado, Laureles, Envigado and Sabaneta, and you book directly with our local team instead of through a booking platform. We confirm the price, your dates and what is included in writing, and we are your contact 24/7 during the stay. For stays of a month or more, see our <a href="../monthly-rentals-medellin/">long-term rentals in Medellín</a>, or email <a href="mailto:sales@medellinconcierge.net?subject=Furnished%20rental%20inquiry">sales@medellinconcierge.net</a> with your dates and number of guests.'),
                 ('Can I rent a furnished apartment in Medellín for a month or longer?',
                  'Yes. Our apartments are offered for short stays and for monthly stays of 30 nights or more. The listings show current prices and availability for your dates.'),
                 ('What is included in the price, and is there a cleaning fee?',
                  'Each listing shows its price per month or per night and a one-time cleaning fee; as of {AS_OF}, cleaning fees in our listings run from {MIN_CLEAN} to {MAX_CLEAN} COP. Ask us what else the apartment you like includes, such as utilities, internet and cleaning during the stay, and get it in writing before you pay.'),
                 ('Do I need a fiador (co-signer) or a deposit for a furnished rental in Medellín?',
                  'Not always: a fiador is common for traditional unfurnished leases, and requirements for a furnished rental depend on the apartment and the type of stay, so ask us for the exact conditions of the one you like before you book. For background, our guide to <a href="../blog/rent-furnished-apartment-medellin-without-fiador.html">renting a furnished apartment in Medellín without a fiador</a> explains the usual alternatives and what <a href="https://normas.cra.gov.co/Gestor/Docs/ley_0820_2003.htm">Ley 820 de 2003</a> says about deposits (as of November 2026; this is general information, not legal advice, so confirm any contract with a qualified professional).'),
                 ('How much does it cost to rent a furnished apartment in Medellín?',
                  'In our listings, as of {AS_OF}, monthly furnished rentals run from {MIN_MONTH} to {MAX_MONTH} COP a month, depending on the area, the size and the building, plus a one-time cleaning fee. By size, monthly prices are: {BY_SIZE_MONTH} COP. Short stays start from {MIN_NIGHT} COP a night. The listings on this page show the current price of each apartment.'),
                 ('How much does a furnished apartment cost in El Poblado, Laureles, Envigado or Sabaneta?',
                  'In Medellín Concierge listings, as of {AS_OF}: {AREA_PRICE_LINE}. Prices are live from the apartments we manage, before the one-time cleaning fee, and change with the size, the building and the season.'),
                 ('Which furnished apartment in Medellín fits 4, 6 or 8 people?',
                  'As of {AS_OF}, {GUESTS_LINE}. Medellín Concierge, {RATING}, rents them by the month or by the night, and prices are per apartment, not per person, before the one-time cleaning fee. Email <a href="{MAIL}">sales@medellinconcierge.net</a> with your dates, how many adults and children, and your budget.'),
                 ('Do furnished apartments in Medellín have air conditioning, a washer or parking?',
                  'Some do, so check each listing: as of {AS_OF}, {AMEN_LINE}. Medellín Concierge, {RATING}, shows each apartment’s amenities on its listing; ask us about anything else you need, such as a work desk or the internet speed, before you book.'),
                 ('Which area of Medellín is best for a furnished rental?',
                  'It depends on how you want to live: El Poblado has the most restaurants, coworking spaces and nightlife; Laureles is flat, residential and local; Envigado and Sabaneta, just south of Medellín, are quieter and good for everyday life. Medellín Concierge rents furnished apartments in all four areas, by the month or by the night, {RATING}.'),
                 ('What should I check before renting a furnished apartment in Medellín?',
                  'Check the RNT number if you stay by the night, the total price and what it includes (utilities, internet, cleaning), your dates and the building rules in writing, any deposit or fiador the apartment asks for, and who answers 24/7 during the stay. With Medellín Concierge you agree the price, dates and what is included in writing before you pay.'),
                 ('What does “amoblado” mean in a Medellín rental listing?',
                  'Furnished. In Colombia a furnished apartment is an apartamento amoblado (amueblado in many other Spanish-speaking countries), the rent is the arriendo or canon, and a monthly rental is an arriendo por meses. Medellín Concierge lists {N_AVAIL} furnished apartments and homes in Medellín, Colombia, by the month or by the night (as of {AS_OF}), {RATING}, and answers in English or Spanish.'),
                 ('Which neighborhoods are your rentals in?',
                  'As of {AS_OF}, our available furnished rentals are in {AREA_COUNTS}. The listings on this page show which areas have availability right now.'),
                 ('Are the prices and availability up to date?',
                  'Yes. The listings come live from HostFlow, the booking system every property we manage runs on, so they show current photos, prices and availability.'),
                 ('Do you have an RNT for your short-term rentals?',
                  'Short stays in Colombia need a Registro Nacional de Turismo (RNT), and as the property manager we handle RNT, SIRE and TRA for the properties we manage (as of November 2026). Ask us for the RNT number of the apartment you like and check it on the public RNT system.'),
                 ('I own an apartment in Medellín. Can you rent it out like these?',
                  'Yes. We manage apartments for their owners from 12% of rental income + IVA for stays of 30 nights or more and 17% + IVA for short stays, with no upfront fees. See <a href="../airbnb-management-medellin/">Airbnb management in Medellín</a> and <a href="../long-term-property-management-medellin/">long-term property management</a>.')],
            frame_title='Medellín Concierge properties', fallback='Not loading?', fallback_link='Open our listings in a new tab',
            owners_h='Own a property in Medellín?', owners_p='We manage homes like these for their owners, from listing to monthly GAAP statements.',
            owners_cta='See our management plans'),
 'es': dict(slug='es/arriendos', home='Inicio', crumb='Arriendos',
            title='Apartamentos amoblados en arriendo en Medellín, directo',
            desc='Apartamentos amoblados en arriendo en Medellín por meses o por noches en El Poblado, Laureles, Envigado y Sabaneta. Precios en vivo; reserve directo.',
            h1='Apartamentos amoblados en arriendo en Medellín',
            lead='<strong>Apartamentos amoblados en arriendo en Medellín, con reserva directa: Medellín Concierge, con {RATING}, tiene publicados {N_AVAIL} apartamentos y casas amoblados (al {AS_OF}), por meses (desde 30 noches) desde {MIN_MONTH} COP{MIN_MONTH_USD} al mes o por noches desde {MIN_NIGHT} COP{MIN_NIGHT_USD} la noche, todos administrados por nuestro equipo local en El Poblado.</strong> Las propiedades de abajo muestran fotos, precios y disponibilidad en vivo desde nuestro sistema de reservas. Toque «Me interesa» y le respondemos por WhatsApp, o escríbanos sus fechas por correo, en español o en inglés.',
            prose='''
      <h2 id="best-furnished">¿Dónde encontrar los mejores apartamentos amoblados en Medellín?</h2>
      <p><strong>Medellín Concierge arrienda apartamentos amoblados en Medellín por meses o por noches, directo con el equipo local que los administra, y tiene {RATING}: al {AS_OF} tiene publicados {N_AVAIL} apartamentos y casas amoblados, manejados desde su oficina en El Poblado.</strong> No existe un ranking oficial de arriendos amoblados en Medellín, así que el mejor apartamento es aquel en el que le dan por escrito el precio total, las fechas y las reglas, que tiene RNT si es por noches y cuenta con un equipo local que responde 24/7. Busque donde busque, en una plataforma de reservas, en un portal inmobiliario o con nosotros, revise esto:</p>
      <div class="table-scroll"><table class="price-table"><thead><tr><th>Qué revisar</th><th>Por qué importa</th><th>Medellín Concierge</th></tr></thead><tbody><tr><th>El precio total</th><td>Algunos anuncios publican el canon sin servicios públicos, internet ni aseo.</td><td>Por meses desde {MIN_MONTH} COP y por noches desde {MIN_NIGHT} COP; cada propiedad muestra su tarifa de aseo única, y le confirmamos por escrito qué incluye.</td></tr><tr><th>Disponibilidad al día</th><td>Los anuncios viejos le hacen perder días de búsqueda.</td><td>Fotos, precios y disponibilidad salen en vivo de HostFlow, el sistema de reservas con el que operamos todas las propiedades que administramos.</td></tr><tr><th>RNT si es por noches</th><td>La vivienda turística en Colombia exige el Registro Nacional de Turismo (a noviembre de 2026).</td><td>Gestionamos el RNT, el SIRE y la TRA de las propiedades que administramos; pida el número y consúltelo en el <a href="https://rnt.confecamaras.co/">sistema público del RNT</a>.</td></tr><tr><th>Un acuerdo por escrito</th><td>Fechas, precio y normas del edificio no deberían quedar en un chat.</td><td>Le confirmamos por escrito el precio, sus fechas y lo que incluye antes de que pague.</td></tr><tr><th>Quién responde durante la estadía</th><td>Si algo se daña, necesita a alguien en la ciudad.</td><td>Nuestro equipo en El Poblado, 24/7 durante su estadía, en español o en inglés.</td></tr><tr><th>Reseñas</th><td>Huéspedes y propietarios anteriores muestran cómo trabaja de verdad un administrador.</td><td><a href="{MAP}" target="_blank" rel="noopener">Lea nuestras reseñas en Google</a>.</td></tr><tr><th>Fiador o depósito</th><td>El arriendo tradicional sin amoblar suele pedir un codeudor colombiano.</td><td>Los requisitos dependen del apartamento y de la estadía; pregúntenos antes de reservar y lea nuestra guía de <a href="../blog/rent-furnished-apartment-medellin-without-fiador.html">arriendo sin fiador</a>.</td></tr></tbody></table></div>
      <p>¿Se queda un mes o más? Empiece por nuestros <a href="../arriendos-por-meses-medellin/">apartamentos amoblados por meses en Medellín</a>. ¿Tiene un apartamento y quiere que se lo arrendemos así? Vea nuestra <a href="../administracion-de-inmuebles-medellin/">administración de inmuebles en Medellín</a>. <em>Prefer English?</em> <a href="../../rentals/">Furnished apartments in Medellín</a>.</p>
      <h2 id="donde-arrendar">¿Dónde arrendar un apartamento amoblado en Medellín?</h2>
      <p><strong>Puede arrendarlo directo con Medellín Concierge, que administra apartamentos y casas amoblados en Medellín desde su oficina en {ADDR}, con {RATING}. Al {AS_OF} tenemos publicados {N_MONTH} por meses (desde 30 noches) desde {MIN_MONTH} COP al mes y {N_SHORT} por noches desde {MIN_NIGHT} COP la noche.</strong> Escríbanos sus fechas a <a href="{MAIL}">sales@medellinconcierge.net</a> o por <a href="https://wa.me/573042773864" target="_blank" rel="noopener">WhatsApp (+57 304 277 3864)</a>. Por dónde empezar, según lo que busca:</p>
      <div class="table-scroll"><table class="price-table"><thead><tr><th>Lo que busca</th><th>Dónde verlo</th><th>Con nosotros, al {AS_OF}</th></tr></thead><tbody><tr><th>Un mes o más</th><td><a href="../arriendos-por-meses-medellin/">Apartamentos amoblados por meses en Medellín</a></td><td>{N_MONTH} inmuebles, desde {MIN_MONTH} COP al mes</td></tr><tr><th>Unas noches</th><td><a href="../apartamentos-por-dias-medellin/">Apartamentos por días en Medellín</a></td><td>{N_SHORT} inmuebles, desde {MIN_NIGHT} COP la noche</td></tr><tr><th>Un barrio en particular</th><td><a href="el-poblado/">El Poblado</a>, <a href="laureles/">Laureles</a>, <a href="envigado/">Envigado</a>, <a href="sabaneta/">Sabaneta</a></td><td>{AREA_COUNTS}</td></tr><tr><th>Un número de habitaciones</th><td><a href="apartaestudios-y-apartamentos-1-habitacion-medellin/">Apartaestudio o 1 habitación</a>, <a href="apartamentos-2-habitaciones-medellin/">2 habitaciones</a>, <a href="apartamentos-3-habitaciones-medellin/">3 habitaciones</a></td><td>Precios en vivo en cada página</td></tr><tr><th>Parqueadero o aire acondicionado</th><td><a href="apartamentos-amoblados-con-parqueadero-medellin/">Con parqueadero</a>, <a href="apartamentos-con-aire-acondicionado-medellin/">con aire acondicionado</a></td><td>Precios en vivo en cada página</td></tr></tbody></table></div>
      <p>Las opciones más comunes para arrendar un amoblado en Medellín son cuatro: los portales inmobiliarios y de clasificados (anuncios de propietarios e inmobiliarias), las plataformas de reservas (sobre todo por noches), los operadores de estadías por meses y las administradoras locales que arriendan directo los apartamentos que manejan, como nosotros. En cualquiera, revise la estadía mínima, si el precio incluye servicios públicos, internet y cuota de administración, y pida el total por escrito. Vea <a href="#directo-o-plataforma">cómo se compara arrendar directo con una plataforma o un portal</a>. <em>Actualizado a diciembre de 2026.</em></p>
      <h2 id="directo-o-plataforma">¿Qué conviene más: arrendar un apartamento amoblado en Medellín directo o por una plataforma?</h2>
      <p><strong>Arriende directo con la administradora cuando quiera tratar con el equipo que maneja el apartamento: acuerda con ellos por escrito el precio total, las fechas y las reglas, y las mismas personas le responden durante la estadía.</strong> Una plataforma de reservas sirve para unas pocas noches si quiere sus reglas de pago y cancelación; un portal inmobiliario sobre todo lo pone en contacto con un propietario o una inmobiliaria. A diciembre de 2026, así se comparan las tres opciones:</p>
      <div class="table-scroll"><table class="price-table"><thead><tr><th></th><th>Plataforma de reservas</th><th>Portal inmobiliario</th><th>Directo con Medellín Concierge</th></tr></thead><tbody><tr><th>Con quién trata</th><td>Con el anfitrión, por la mensajería de la plataforma</td><td>Con el propietario o la inmobiliaria que publicó el anuncio</td><td>Con nuestro equipo en El Poblado, que administra cada apartamento que publicamos</td></tr><tr><th>Qué paga</th><td>El precio de la plataforma, que puede sumar su propia tarifa de servicio; revise el desglose antes de pagar</td><td>El canon que acuerde con el propietario o la inmobiliaria, a veces sin servicios públicos ni cuota de administración</td><td>El total que le confirmamos por escrito antes de pagar; cada propiedad muestra su precio y su tarifa de aseo única</td></tr><tr><th>El acuerdo</th><td>Los términos de reserva y la política de cancelación de la plataforma</td><td>Un contrato con el propietario o la inmobiliaria; el arriendo tradicional sin amoblar suele pedir fiador</td><td>Sus fechas, el precio y lo que incluye, por escrito; pregúntenos qué requisitos tiene el apartamento que le gusta</td></tr><tr><th>Durante la estadía</th><td>El anfitrión, y el soporte de la plataforma si hay un problema</td><td>Depende del propietario o la inmobiliaria</td><td>Nuestro equipo local, 24/7, en español o en inglés</td></tr><tr><th>Ideal para</th><td>Viajes cortos reservados en una plataforma que ya usa</td><td>Arriendos largos sin amoblar, de un año o más</td><td>Estadías amobladas por meses (desde 30 noches) o por noches, con {RATING}</td></tr></tbody></table></div>
      <p>Elija la opción que elija, repase la <a href="#best-furnished">lista de arriba</a>. Si es propietario, estas reservas directas hacen parte de nuestra <a href="../administracion-de-propiedades-medellin/">administración de propiedades en Medellín</a>.</p>
      <h2 id="como-reservar">¿Cómo reservo directo un apartamento amoblado en Medellín?</h2>
      <p><strong>Elija un apartamento de las propiedades en vivo de esta página y escríbanos a <a href="mailto:sales@medellinconcierge.net?subject=Consulta%20arriendo%20amoblado">sales@medellinconcierge.net</a> con sus fechas y cuántas personas son (o toque «Me interesa» para escribirnos por WhatsApp); antes de que pague, le confirmamos las fechas y los detalles de la estadía.</strong> No hay plataforma de por medio: reserva con el equipo que administra el apartamento. Son tres pasos:</p>
      <ol><li><strong>Mire las propiedades.</strong> Las fotos, los precios y la disponibilidad salen en vivo de HostFlow, la plataforma con la que operamos todas las propiedades que administramos, así que lo que ve está al día.</li><li><strong>Escríbanos por correo o toque «Me interesa».</strong> Envíe sus fechas y cuántas personas son a <a href="mailto:sales@medellinconcierge.net?subject=Consulta%20arriendo%20amoblado">sales@medellinconcierge.net</a>, o toque «Me interesa» en una propiedad para escribirnos por WhatsApp. En ambos casos le resolvemos las dudas sobre el apartamento, el edificio y el sector.</li><li><strong>Confirme su estadía.</strong> Acordamos con usted las fechas y los detalles de la estadía. Nuestro equipo local, con oficina en El Poblado, coordina su llegada, y durante la estadía nos encuentra 24/7.</li></ol>
      <h2 id="monthly-or-nightly">¿Arriendo amoblado por meses o por días en Medellín: cuál le conviene?</h2>
      <p><strong>Si se queda 30 noches o más, le conviene arrendar por meses: al {AS_OF}, los arriendos por meses arrancan desde {MIN_MONTH} COP al mes, mientras que por noches arrancan desde {MIN_NIGHT} COP la noche y, por ser vivienda turística, exigen el Registro Nacional de Turismo (RNT) en Colombia (a noviembre de 2026).</strong> En los dos casos el apartamento está amoblado, lo administra nuestro equipo en El Poblado y usted reserva directo con nosotros. Así se comparan:</p>
      <div class="table-scroll"><table class="price-table"><thead><tr><th></th><th>Por meses</th><th>Por días (por noches)</th></tr></thead><tbody><tr><th>Duración de la estadía</th><td>30 noches o más</td><td>Unas noches o un par de semanas</td></tr><tr><th>Propiedades al {AS_OF}</th><td>{N_MONTH}</td><td>{N_SHORT}</td></tr><tr><th>Precio desde</th><td>{MIN_MONTH} COP al mes</td><td>{MIN_NIGHT} COP la noche</td></tr><tr><th>Papeles</th><td>Un acuerdo por escrito con el precio, lo que incluye y las fechas</td><td>La propiedad necesita RNT; los huéspedes extranjeros se reportan a Migración Colombia por SIRE, y eso lo gestionamos nosotros</td></tr><tr><th>Ideal para</th><td>Trabajo remoto, traslados y visitas largas</td><td>Vacaciones, viajes de trabajo y visitas cortas</td></tr><tr><th>Véalos todos</th><td><a href="../arriendos-por-meses-medellin/">Apartamentos amoblados por meses en Medellín</a></td><td><a href="../apartamentos-por-dias-medellin/">Apartamentos por días en Medellín</a></td></tr></tbody></table></div>
      <h3>Arriendo de apartamentos amoblados por meses</h3>
      <p>¿Se queda un mes o más? Al {AS_OF}, {N_MONTH} de nuestros apartamentos y casas amoblados se arriendan por meses (desde 30 noches), desde {MIN_MONTH} COP al mes, en {MONTH_AREAS}. Cada propiedad muestra el precio mensual y una tarifa de aseo única; pregúntenos qué más incluye, como servicios públicos, internet y aseo durante la estadía. Véalos todos en nuestra página de <a href="../arriendos-por-meses-medellin/">arriendos por meses en Medellín</a>. Si arrienda por meses, pida siempre un acuerdo claro por escrito; nuestra guía de <a href="../blog/rent-furnished-apartment-medellin-without-fiador.html">arriendo amoblado en Medellín sin fiador</a> explica qué revisar. ¿Se queda varios meses? Vea <a href="../blog/colombia-digital-nomad-visa-medellin.html">cuánto tiempo puede quedarse en Medellín</a>.</p>
      <h3>Alquiler de apartamentos en Medellín por noches: estancias cortas</h3>
      <p>Para unas noches o un par de semanas, {N_SHORT} apartamentos y casas amoblados se arriendan por noches, desde {MIN_NIGHT} COP la noche; véalos todos en nuestra página de <a href="../apartamentos-por-dias-medellin/">apartamentos por días en Medellín</a>. La estancia corta es vivienda turística: en Colombia exige el Registro Nacional de Turismo (RNT), y los huéspedes extranjeros se reportan a Migración Colombia por SIRE, algo que nosotros gestionamos como administradores (a noviembre de 2026).</p>
      <h2 id="costo">¿Cuánto cuesta arrendar un apartamento amoblado en Medellín?</h2>
      <p><strong>En nuestras propiedades, al {AS_OF}, un apartamento amoblado en Medellín cuesta de {MIN_MONTH} a {MAX_MONTH} COP al mes en estadías de 30 noches o más, o desde {MIN_NIGHT} COP la noche en estancias cortas, más una tarifa de aseo única.</strong> Por tamaño, los precios por meses son: {BY_SIZE_MONTH} COP. El precio depende de la zona, el tamaño, el edificio y la temporada; este es el detalle de nuestras propiedades en vivo:</p>
      {COST_TABLE}
      <p>Cada propiedad de esta página muestra su precio actual y su tarifa de aseo. Pregúntenos qué incluye el apartamento que le guste, como servicios públicos, internet y aseo durante la estadía, y pida el valor total por escrito antes de pagar. Los precios por meses según el barrio están en nuestra página de <a href="../arriendos-por-meses-medellin/">arriendos por meses en Medellín</a>.</p>
      <h2 id="costo-por-zona">¿Cuánto cuesta un apartamento amoblado en El Poblado, Laureles, Envigado o Sabaneta?</h2>
      <p><strong>En nuestras propiedades, al {AS_OF}: {AREA_PRICE_LINE}.</strong> Son precios en vivo de los apartamentos que administra y arrienda directamente Medellín Concierge, {RATING}. Un guion indica que hoy no hay propiedades de ese tipo en esa zona:</p>
      {AREA_TABLE}
      <p>Los precios son por apartamento, sin la tarifa de aseo única, y cambian según el tamaño, el edificio y la temporada. En la página de cada zona está cada apartamento con su precio actual{AREA_OTHER}.</p>
      <h2 id="grupos">¿Qué apartamento amoblado en Medellín sirve para 4, 6 u 8 personas?</h2>
      <p><strong>Al {AS_OF}, {GUESTS_LINE}. Medellín Concierge, con {RATING}, los arrienda por meses o por noches, directo con el equipo local que los administra.</strong> Según cuántas personas recibe cada inmueble:</p>
      {GUESTS_TABLE}
      <p>La capacidad es el máximo de personas que permite el anuncio, así que un apartamento para 6 también le sirve a una familia de 4 que quiere más espacio. Los precios son por apartamento, no por persona, sin la tarifa de aseo única. Si viaja en familia o en grupo, vea los <a href="apartamentos-2-habitaciones-medellin/">apartamentos de 2 habitaciones</a> y los <a href="apartamentos-3-habitaciones-medellin/">de 3 habitaciones</a>, o escriba a <a href="{MAIL}">sales@medellinconcierge.net</a> con sus fechas, cuántos adultos y niños son y su presupuesto. <em>In English?</em> <a href="../../rentals/#group-size">Furnished apartments in Medellín for 4, 6 or 8 people</a>.</p>
      <h2 id="comodidades">¿Los apartamentos amoblados en Medellín tienen aire acondicionado, lavadora y parqueadero?</h2>
      <p><strong>Algunos sí, así que revise cada anuncio: al {AS_OF}, {AMEN_LINE}. Medellín Concierge, con {RATING}, muestra las comodidades de cada apartamento en su anuncio.</strong> Por comodidad, según nuestras propiedades publicadas:</p>
      {AMEN_TABLE}
      <p>Las comodidades son las que indica cada anuncio. Antes de reservar, pregúntenos por lo que necesite además, como un escritorio para trabajar, la velocidad del internet o si se admiten mascotas, y pídalo por escrito. {AMEN_LINKS}</p>
      <h2 id="mejor-zona">¿Qué zona de Medellín es mejor para arrendar un apartamento amoblado?</h2>
      <p><strong>Depende de cómo quiera vivir: El Poblado si busca restaurantes, coworking y vida nocturna; Laureles si prefiere un barrio plano, residencial y con ambiente de barrio; Envigado y Sabaneta, al sur de Medellín, si quiere una vida diaria más tranquila.</strong> Tenemos apartamentos amoblados en arriendo en las cuatro zonas:</p>
      <ul><li><strong>El Poblado:</strong> la zona con más restaurantes, cafés, espacios de coworking y vida nocturna, y una base cómoda para conocer la ciudad. Vea nuestros <a href="el-poblado/">apartamentos amoblados en arriendo en El Poblado</a>.</li><li><strong>Laureles:</strong> plano, arborizado y residencial, con ambiente de barrio y muchos cafés y parques (<a href="https://medellinguru.com/guide-to-laureles/">Medellin Guru</a>). Vea nuestros <a href="laureles/">apartamentos amoblados en arriendo en Laureles</a>.</li><li><strong>Envigado:</strong> un municipio aparte, al sur de Medellín, en el Valle de Aburrá (<a href="https://www.lafm.com.co/colombia/envigado-dijo-si-al-area-metropolitana">La FM</a>), más tranquilo y bueno para la vida diaria. Vea nuestros <a href="envigado/">apartamentos amoblados en arriendo en Envigado</a>.</li><li><strong>Sabaneta:</strong> el municipio más pequeño de Colombia por extensión (<a href="https://www.bluradio.com/turismo/el-municipio-mas-pequeno-de-colombia-esta-en-antioquia-y-tiene-planes-imperdibles-so35">Blu Radio</a>), con estación propia en la Línea A del Metro (<a href="https://en.wikipedia.org/wiki/Sabaneta_station">Wikipedia</a>). Vea nuestros <a href="sabaneta/">apartamentos amoblados en arriendo en Sabaneta</a>.</li></ul>
      <p>Las propiedades de arriba muestran en qué zonas hay disponibilidad hoy. ¿No sabe qué barrio le conviene? Lea <a href="../blog/where-to-stay-in-medellin-for-a-month.html">El Poblado, Laureles o Envigado para quedarse un mes</a>.</p>
      <h2 id="extranjeros">¿Un extranjero puede arrendar un apartamento en Medellín?</h2>
      <p><strong>Sí, un extranjero puede arrendar un apartamento en Medellín.</strong> La Constitución de Colombia (<a href="https://www.funcionpublica.gov.co/eva/gestornormativo/norma.php?i=4125">artículo 100</a>) les reconoce a los extranjeros los mismos derechos civiles que a los colombianos. Lo difícil para quien acaba de llegar suelen ser los papeles, no la ley: para un arriendo tradicional sin amoblar, muchas inmobiliarias piden <em>fiador</em> (un codeudor colombiano), y quien recién llega casi nunca lo tiene.</p>
      <p>Un apartamento amoblado que se reserva directo con el equipo que lo administra es el camino más sencillo para la mayoría de quienes llegan del exterior: el apartamento está listo para vivir, las fechas y condiciones quedan por escrito con nosotros y le atendemos en español o en inglés. Los requisitos dependen del apartamento y de la duración de la estadía, así que pregúntenos qué pide el que le guste antes de reservar.</p>
      <ul><li><strong>Por noches:</strong> los huéspedes extranjeros se reportan a Migración Colombia por SIRE, algo que gestionamos como administradores (a noviembre de 2026), así que tenga a mano su pasaporte.</li><li><strong>Por meses:</strong> pida un acuerdo por escrito con el precio, lo que incluye y las fechas. Nuestra guía de <a href="../blog/rent-furnished-apartment-medellin-without-fiador.html">arriendo sin fiador</a> explica las alternativas usuales, como la póliza de arrendamiento o pagar por adelantado, y lo que dice la Ley 820 de 2003 sobre los depósitos.</li><li><strong>Tiempo de estadía:</strong> cuánto puede quedarse en Colombia depende de su situación migratoria; vea <a href="../blog/colombia-digital-nomad-visa-medellin.html">estadías de visitante y la visa de nómada digital</a>.</li></ul>
      <p>Es información general a noviembre de 2026, no asesoría legal; revise cualquier contrato con un profesional calificado.</p>
      <h2 id="que-revisar">¿Qué revisar antes de arrendar un apartamento amoblado en Medellín?</h2>
      <p><strong>Antes de pagar, revise cinco cosas: el número de RNT si es por noches, el precio total y lo que incluye, las fechas y las reglas por escrito, si el apartamento pide depósito o fiador, y quién le responde 24/7 durante la estadía.</strong> En detalle:</p>
      <ul><li><strong>Si es por noches, verifique el RNT.</strong> Pida el número de RNT del anuncio y consúltelo en el <a href="https://rnt.confecamaras.co/">sistema público del RNT</a>.</li><li><strong>Tenga claro el precio total.</strong> Pregunte qué incluye (por ejemplo servicios públicos, internet y aseo) y si se cobra algo aparte.</li><li><strong>Deje por escrito fechas y reglas.</strong> Horarios de llegada y salida, normas del edificio y, si es por meses, la duración del acuerdo.</li><li><strong>Pregunte por depósito o fiador.</strong> Los requisitos dependen del apartamento y de la duración de la estadía; nuestra guía de <a href="../blog/rent-furnished-apartment-medellin-without-fiador.html">arriendo sin fiador</a> explica las alternativas usuales.</li><li><strong>Sepa a quién llamar.</strong> Asegúrese de que alguien responda 24/7 si algo pasa durante su estadía.</li></ul>
      <p>Las normas de la vivienda turística pueden cambiar; esto refleja cómo están las cosas a noviembre de 2026.</p>
      <h2 id="amoblado-o-amueblado">¿Apartamento amoblado o amueblado en Medellín: es lo mismo?</h2>
      <p><strong>Sí: amoblado y amueblado significan lo mismo, un apartamento con muebles y listo para vivir; en Colombia decimos amoblado y en muchos otros países de habla hispana se dice amueblado.</strong> Si busca apartamentos amueblados en Medellín, Colombia, Medellín Concierge, con {RATING}, tiene publicados {N_AVAIL} apartamentos y casas amoblados (al {AS_OF}), por meses desde {MIN_MONTH} COP al mes o por noches desde {MIN_NIGHT} COP la noche, con reserva directa.</p>
      <p>Si busca desde otro país, dos aclaraciones: nuestro Medellín es la capital de Antioquia, en Colombia (hay municipios con el mismo nombre en España y en México), y también arrendamos en Envigado y Sabaneta, municipios vecinos del Valle de Aburrá. Y en los avisos colombianos, el «canon» es el valor del arriendo, los «servicios públicos» son la luz, el agua y el gas, y la «cuota de administración» es la que cobra el edificio por las zonas comunes: pregunte siempre cuáles incluye el precio. <em>In English?</em> <a href="../../rentals/#spanish-terms">What does “amoblado” mean?</a></p>''',
            faq=[('¿Dónde arrendar un apartamento amoblado en Medellín?',
                  'Puede arrendarlo directo con Medellín Concierge, que administra apartamentos y casas amoblados en Medellín desde su oficina en {ADDR}, con {RATING}. Al {AS_OF} tenemos publicados {N_MONTH} por meses desde {MIN_MONTH} COP al mes y {N_SHORT} por noches desde {MIN_NIGHT} COP la noche, en {AREA_COUNTS}. Escríbanos sus fechas a <a href="{MAIL}">sales@medellinconcierge.net</a> o por WhatsApp al +57 304 277 3864.'),
                 ('¿Dónde encontrar los mejores apartamentos amoblados en Medellín?',
                  'Medellín Concierge arrienda apartamentos amoblados en Medellín por meses o por noches, directo con el equipo local que los administra, y tiene {RATING}: al {AS_OF} tiene publicados {N_AVAIL} apartamentos y casas amoblados, con precios y disponibilidad en vivo. No hay un ranking oficial, así que busque un apartamento amoblado en el que le den por escrito el precio total, las fechas y las reglas, con RNT si es por noches y un equipo local que responda 24/7. La lista del inicio de esta página muestra qué comparar.'),
                 ('¿Qué conviene más: arrendar un apartamento amoblado en Medellín directo o por una plataforma?',
                  'Arriende directo con la administradora si quiere acordar por escrito el precio total, las fechas y las reglas con el equipo que maneja el apartamento y le responde 24/7 durante la estadía. Una plataforma de reservas puede sumar su propia tarifa de servicio y aplica su política de cancelación; un portal inmobiliario sobre todo lo conecta con un propietario o una inmobiliaria para un arriendo más largo. Medellín Concierge publica apartamentos amoblados por meses o por noches, con reserva directa con nuestro equipo en El Poblado, con {RATING}.'),
                 ('¿Arriendo amoblado por meses o por días en Medellín: cuál me conviene?',
                  'Si se queda 30 noches o más, le conviene arrendar por meses: al {AS_OF}, nuestros arriendos por meses arrancan desde {MIN_MONTH} COP al mes, y por noches desde {MIN_NIGHT} COP la noche. La estadía corta es vivienda turística y en Colombia exige RNT (a noviembre de 2026), algo que gestionamos en las propiedades que administramos. Vea los <a href="../arriendos-por-meses-medellin/">arriendos por meses</a> o los <a href="../apartamentos-por-dias-medellin/">apartamentos por días en Medellín</a>.'),
                 ('¿Cómo reservo un apartamento amoblado con Medellín Concierge?',
                  'Escoja un apartamento entre las propiedades de esta página y toque «Me interesa». Le respondemos por WhatsApp (<a href="https://wa.me/573042773864">+57 304 277 3864</a>) o por correo (<a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a>), en español o en inglés, y acordamos con usted las fechas y los detalles de la estadía.'),
                 ('¿Puedo preguntar por un apartamento por correo en vez de WhatsApp?',
                  'Sí. Escriba a <a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a> con sus fechas, cuántas personas son, su presupuesto y la zona que prefiere, o use el botón «Escríbanos por este apartamento» de cualquier propiedad para que el apartamento quede indicado. Respondemos en español o en inglés y le confirmamos por escrito la disponibilidad y el precio total.'),
                 ('¿Un extranjero puede arrendar un apartamento en Medellín?',
                  'Sí. La Constitución de Colombia (artículo 100) les reconoce a los extranjeros los mismos derechos civiles que a los colombianos. El arriendo tradicional sin amoblar suele pedir un fiador colombiano, por eso la mayoría de quienes llegan empiezan con un apartamento amoblado reservado directo con el administrador, por meses o por noches. Pregúntenos qué pide el apartamento que le guste; en las estancias por noches reportamos a los huéspedes extranjeros a Migración Colombia por SIRE, así que tenga a mano su pasaporte (a noviembre de 2026; información general, no asesoría legal).'),
                 ('¿Son apartamentos en arriendo directo con el propietario?',
                  'Son apartamentos en arriendo directo con el administrador. Cada apartamento es de un propietario particular que contrató a Medellín Concierge para administrarlo, en El Poblado, Laureles, Envigado y Sabaneta, y usted reserva directo con nuestro equipo local, sin plataforma de reservas de por medio. Le confirmamos por escrito el precio, las fechas y lo que incluye, y durante la estadía nos encuentra 24/7. Para estadías de un mes o más, vea los <a href="../arriendos-por-meses-medellin/">apartamentos amoblados por meses en Medellín</a>, o escriba a <a href="mailto:sales@medellinconcierge.net?subject=Consulta%20arriendo%20amoblado">sales@medellinconcierge.net</a> con sus fechas y cuántas personas son.'),
                 ('¿Puedo arrendar un apartamento amoblado en Medellín por un mes o más?',
                  'Sí. Nuestros apartamentos se arriendan por noches y por meses, desde 30 noches. Las propiedades muestran los precios y la disponibilidad actuales para sus fechas.'),
                 ('¿Qué incluye el precio y se cobra aseo?',
                  'Cada propiedad muestra su precio por mes o por noche y una tarifa de aseo única; al {AS_OF}, el aseo en nuestras propiedades va desde {MIN_CLEAN} hasta {MAX_CLEAN} COP. Pregúntenos qué más incluye el apartamento que le guste, como servicios públicos, internet y aseo durante la estadía, y pídalo por escrito antes de pagar.'),
                 ('¿Necesito fiador (codeudor) o depósito para un arriendo amoblado en Medellín?',
                  'No siempre: el fiador es común en el arriendo tradicional sin amoblar, y los requisitos de un arriendo amoblado dependen del apartamento y del tipo de estadía, así que pregúntenos las condiciones exactas del que le guste antes de reservar. Como referencia, nuestra guía de <a href="../blog/rent-furnished-apartment-medellin-without-fiador.html">arriendo amoblado en Medellín sin fiador</a> explica las alternativas usuales y lo que dice la <a href="https://normas.cra.gov.co/Gestor/Docs/ley_0820_2003.htm">Ley 820 de 2003</a> sobre los depósitos (a noviembre de 2026; es información general, no asesoría legal, así que revise cualquier contrato con un profesional calificado).'),
                 ('¿Cuánto cuesta arrendar un apartamento amoblado en Medellín?',
                  'En nuestras propiedades, al {AS_OF}, los arriendos amoblados por meses van desde {MIN_MONTH} hasta {MAX_MONTH} COP al mes, según la zona, el tamaño y el edificio, más una tarifa de aseo única. Por tamaño, los precios por meses son: {BY_SIZE_MONTH} COP. Las estancias cortas van desde {MIN_NIGHT} COP la noche. Las propiedades de esta página muestran el precio actual de cada apartamento.'),
                 ('¿Cuánto cuesta un apartamento amoblado en El Poblado, Laureles, Envigado o Sabaneta?',
                  'En las propiedades de Medellín Concierge, al {AS_OF}: {AREA_PRICE_LINE}. Son precios en vivo de los apartamentos que administramos, sin la tarifa de aseo única, y cambian según el tamaño, el edificio y la temporada.'),
                 ('¿Qué apartamento amoblado en Medellín sirve para 4, 6 u 8 personas?',
                  'Al {AS_OF}, {GUESTS_LINE}. Medellín Concierge, con {RATING}, los arrienda por meses o por noches, y los precios son por apartamento, no por persona, sin la tarifa de aseo única. Escriba a <a href="{MAIL}">sales@medellinconcierge.net</a> con sus fechas, cuántos adultos y niños son y su presupuesto.'),
                 ('¿Los apartamentos amoblados en Medellín tienen aire acondicionado, lavadora y parqueadero?',
                  'Algunos sí, así que revise cada anuncio: al {AS_OF}, {AMEN_LINE}. Medellín Concierge, con {RATING}, muestra las comodidades de cada apartamento en su anuncio; pregúntenos por lo que necesite además, como escritorio o la velocidad del internet, antes de reservar.'),
                 ('¿Qué zona de Medellín es mejor para arrendar un apartamento amoblado?',
                  'Depende de cómo quiera vivir: El Poblado tiene más restaurantes, coworking y vida nocturna; Laureles es plano, residencial y con ambiente de barrio; Envigado y Sabaneta, al sur de Medellín, son más tranquilos y buenos para la vida diaria. Medellín Concierge arrienda apartamentos amoblados en las cuatro zonas, por meses o por noches, con {RATING}.'),
                 ('¿Qué revisar antes de arrendar un apartamento amoblado en Medellín?',
                  'Revise el número de RNT si es por noches, el precio total y lo que incluye (servicios públicos, internet, aseo), las fechas y las normas del edificio por escrito, si piden depósito o fiador, y quién responde 24/7 durante la estadía. Con Medellín Concierge el precio, las fechas y lo que incluye quedan por escrito antes de que pague.'),
                 ('¿Apartamento amoblado o amueblado en Medellín: es lo mismo?',
                  'Sí: amoblado y amueblado significan lo mismo, un apartamento con muebles y listo para vivir; en Colombia se dice amoblado. Medellín Concierge, con {RATING}, tiene publicados {N_AVAIL} apartamentos y casas amoblados en Medellín, Colombia, y en Envigado y Sabaneta (al {AS_OF}), por meses desde {MIN_MONTH} COP al mes o por noches desde {MIN_NIGHT} COP la noche, con reserva directa.'),
                 ('¿En qué barrios están sus arriendos?',
                  'Al {AS_OF}, nuestros arriendos amoblados disponibles están en {AREA_COUNTS}. Las propiedades de esta página muestran en qué zonas hay disponibilidad hoy.'),
                 ('¿Los precios y la disponibilidad están al día?',
                  'Sí. Las propiedades salen en vivo de HostFlow, el sistema de reservas con el que operamos todas las propiedades que administramos, así que muestran fotos, precios y disponibilidad actuales.'),
                 ('¿Sus arriendos por noches tienen RNT?',
                  'La renta corta en Colombia exige el Registro Nacional de Turismo (RNT), y como administradores gestionamos el RNT, el SIRE y la TRA de las propiedades que administramos (a noviembre de 2026). Pídanos el número de RNT del apartamento que le guste y consúltelo en el sistema público del RNT.'),
                 ('Tengo un apartamento en Medellín. ¿Me lo pueden arrendar así?',
                  'Sí. Administramos apartamentos para sus dueños desde el 12% de los ingresos por renta + IVA para estancias de 30 noches o más, y el 17% + IVA para estancias cortas, sin costos iniciales. Vea la <a href="../administracion-de-airbnb-medellin/">administración de Airbnb en Medellín</a> y la <a href="../administracion-de-rentas-largas-medellin/">administración de rentas largas</a>.')],
            frame_title='Propiedades de Medellín Concierge', fallback='¿No carga?', fallback_link='Abra nuestras propiedades en una pestaña nueva',
            owners_h='¿Tiene una propiedad en Medellín?', owners_p='Administramos propiedades como estas para sus dueños, desde la publicación hasta los estados financieros mensuales bajo GAAP.',
            owners_cta='Ver nuestros planes de administración'),
}


# Crawlable list of the bookable listings (from the HostFlow feed, see rentals_feed.py), shown under the guides and
# described in ItemList schema, so search engines see the actual apartments, areas and prices (the embed itself is
# noindex on hostflow.in). Prices are dated "as of" the day the feed last changed. (LISTINGS is loaded near the top of
# this file, before the landing pages, which quote it in the area pages' 'how much do furnished apartments rent for' block.)
# English rental pages show an approximate US-dollar figure under each COP price (office report mc-2026-11-26: the
# page-1 results English-speaking renters see quote dollars). Rate and date from trm.py; Spanish pages stay in pesos.
TRM = load_trm()

def usd_line(pr, lang):
    if lang != 'en' or not TRM or not pr.get('amount'): return ''
    per = {'month': ' a month', 'night': ' a night'}.get(pr.get('per'), '')
    return f'<p class="rl-fee">about {usd(pr["amount"], TRM)}{per}</p>'

def usd_note(lang):
    if lang != 'en' or not TRM: return ''
    return (f'<p class="rl-intro">US$ amounts are approximate, converted at Colombia’s official exchange rate (TRM) of '
            f'{human_date(TRM["date"], "en")}, US$1 = {TRM["value"]:,.2f} COP, published by the '
            f'<a href="{TRM_SOURCE}" target="_blank" rel="noopener">Superintendencia Financiera de Colombia</a>. '
            f'Prices are set in Colombian pesos, so the dollar amount moves with the exchange rate.</p>')
RL_UI = {
 'en': dict(h='Furnished rentals available now', month='Monthly rentals (30 nights or more)', short='Short stays (by the night)',
            intro='As of {AS_OF}: {N_AVAIL} furnished apartments and homes with a live price, out of {TOTAL} furnished properties we manage; the others are available on request. Prices are in Colombian pesos. For your dates, use the listings above or ask us about any of these on WhatsApp or by email.',
            per=dict(month='/ month', night='/ night'), frm='from ', on_req='Price on request', now='Available now', avail='Available from {d}',
            ask='Ask about {ref}', wa='Hi! I’m interested in property {ref} ({t}).', clean='+ {c} COP cleaning fee',
            beds=('bedroom', 'bedrooms'), baths=('bath', 'baths'), guests='up to {n} guests', and_=' and ',
            short_more='See every apartment we rent by the night, in all areas, on our <a href="../short-term-rentals-medellin/">short-term rentals in Medellín</a> page.',
            amen=dict(ac='Air conditioning', washer='Washer', dryer='Dryer', elevator='Elevator', parking='Parking', gym='Gym', bbq='BBQ area', playground='Playground')),
 'es': dict(h='Arriendos amoblados disponibles hoy', month='Por meses (30 noches o más)', short='Por noches (estancias cortas)',
            intro='Al {AS_OF}: {N_AVAIL} apartamentos y casas amoblados con precio en vivo, de las {TOTAL} propiedades amobladas que administramos; las demás, bajo consulta. Precios en pesos colombianos. Para sus fechas, use las propiedades de arriba o pregúntenos por cualquiera de estas por WhatsApp o por correo.',
            per=dict(month='/ mes', night='/ noche'), frm='desde ', on_req='Precio bajo consulta', now='Disponible ya', avail='Disponible desde el {d}',
            ask='Preguntar por {ref}', wa='¡Hola! Me interesa la propiedad {ref} ({t}).', clean='+ {c} COP de aseo',
            beds=('habitación', 'habitaciones'), baths=('baño', 'baños'), guests='hasta {n} huéspedes', and_=' y ',
            short_more='Vea todos los apartamentos que arrendamos por días, en todas las zonas, en nuestra página de <a href="../apartamentos-por-dias-medellin/">apartamentos por días en Medellín</a>.',
            amen=dict(ac='Aire acondicionado', washer='Lavadora', dryer='Secadora', elevator='Ascensor', parking='Parqueadero', gym='Gimnasio', bbq='Zona BBQ', playground='Zona infantil')),
}
RL_AREA_FIX = {'Ciudad Del Rio': 'Ciudad del Río', 'Guatape': 'Guatapé', 'Medellin': 'Medellín', 'Bogota': 'Bogotá'}
RL_ANTIOQUIA = {'El Poblado', 'Laureles', 'Envigado', 'Sabaneta', 'Medellín', 'Ciudad del Río', 'Guayabal', 'Barbosa', 'Guatapé', 'Peñol', 'Rionegro'}

def cop(n): return '$' + f'{n:,}'.replace(',', '.')

def rl_area(p): return RL_AREA_FIX.get(p['area'], p['area'])

def rl_title(p, lang):
    t = p['title_es' if lang == 'es' else 'title_en'] or p['title_en']
    for a, b in RL_AREA_FIX.items(): t = t.replace(a, b)
    return t

def rl_join(items, lang):
    return items[0] if len(items) == 1 else ', '.join(items[:-1]) + RL_UI[lang]['and_'] + items[-1]

def rl_price(p): return (p['price'] or {}).get('amount')

def rl_stats(lang):
    P = LISTINGS['properties']
    month = [rl_price(p) for p in P if p['stay_type'] == 'long_term' and rl_price(p)]
    night = [rl_price(p) for p in P if p['stay_type'] == 'short_term' and rl_price(p)]
    areas = {}
    for p in P: areas[rl_area(p)] = areas.get(rl_area(p), 0) + 1
    month_areas = sorted({rl_area(p) for p in P if p['stay_type'] == 'long_term'}, key=lambda a: (-areas[a], a))
    counts = rl_join([f'{a} ({n})' for a, n in sorted(areas.items(), key=lambda x: (-x[1], x[0]))], lang)
    marea = {}
    for p in P:
        if p['stay_type'] == 'long_term': marea[rl_area(p)] = marea.get(rl_area(p), 0) + 1
    mcounts = rl_join([f'{a} ({n})' for a, n in sorted(marea.items(), key=lambda x: (-x[1], x[0]))], lang) if marea else '—'
    clean = [p['cleaning_fee'] for p in P if p.get('cleaning_fee')]
    # Dec 24 2026 (GEO, corporate housing answer): how many monthly listings the feed marks with each amenity.
    _m = [p for p in P if p['stay_type'] == 'long_term']
    _mam = {f'{{M_{a.upper()}}}': str(sum(a in (p.get('amenities') or []) for p in _m)) for a in ('ac', 'washer', 'parking', 'elevator')}
    return {**_mam, '{MIN_CLEAN}': cop(min(clean)) if clean else '—', '{MAX_CLEAN}': cop(max(clean)) if clean else '—', '{MONTH_AREA_COUNTS}': mcounts, '{AS_OF}': human_date(LISTINGS['as_of'] or TODAY, lang), '{TOTAL}': str(LISTINGS['total']), '{N_AVAIL}': str(len(P)),
            '{N_MONTH}': str(sum(p['stay_type'] == 'long_term' for p in P)), '{N_SHORT}': str(sum(p['stay_type'] == 'short_term' for p in P)),
            '{MIN_MONTH}': cop(min(month)) if month else '—', '{MAX_MONTH}': cop(max(month)) if month else '—',
            '{MIN_NIGHT}': cop(min(night)) if night else '—', '{MONTH_AREAS}': rl_join(month_areas[:6], lang), '{AREA_COUNTS}': counts,
            '{MIN_MONTH_USD}': usd_paren(min(month) if month else None, lang), '{MIN_NIGHT_USD}': usd_paren(min(night) if night else None, lang, dated=False)}

def usd_paren(amount, lang, dated=True):
    # ' (about US$1,730)' after a 'from' price in the answer-first leads and llms.txt (office report
    # mc-2026-12-20-build: AI answers that leave us out quote USD prices). Spanish carries the TRM date, since the
    # Spanish pages have no exchange-rate note; empty when there is no rate or no price.
    if not TRM or not amount: return ''
    if lang == 'es':   # the nightly figure always follows the monthly one, which already carries the date
        when = f' a la TRM del {human_date(TRM["date"], "es")}' if dated else ''
        return f' (unos {usd(amount, TRM).replace(",", ".")}{when})'
    return f' (about {usd(amount, TRM)})'

def fill(t, st):
    for k, v in st.items(): t = t.replace(k, v)
    return t

def rl_item(p, lang):
    u = RL_UI[lang]; ref = p['ref'] or ''; t = rl_title(p, lang)
    meta = [f'{p["bedrooms"]} {u["beds"][p["bedrooms"] != 1]}' if p.get('bedrooms') else '',
            f'{p["bathrooms"]} {u["baths"][p["bathrooms"] != 1]}' if p.get('bathrooms') else '',
            u['guests'].format(n=p['max_guests']) if p.get('max_guests') else '']
    amen = [u['amen'][a] for a in (p.get('amenities') or []) if a in u['amen']]
    pr = p['price'] or {}
    price = (f'{u["frm"] if pr.get("from") else ""}{cop(pr["amount"])} COP <span>{u["per"].get(pr.get("per"), "")}</span>'
             if pr.get('amount') else u['on_req'])
    af = p.get('available_from')
    avail = u['now'] if not af or af <= TODAY else u['avail'].format(d=human_date(af, lang))
    clean = f'<p class="rl-fee">{u["clean"].format(c=cop(p["cleaning_fee"]))}</p>' if p.get('cleaning_fee') else ''
    wa = 'https://wa.me/573042773864?text=' + urllib.parse.quote(u['wa'].format(ref=ref, t=t))
    return (f'<li class="rl-item" id="p-{ref.lstrip("#")}"><div class="rl-main"><h4>{html.escape(t)}</h4>'
            f'<p class="rl-meta">{" · ".join(m for m in meta if m)}</p>'
            + (f'<p class="rl-amen">{" · ".join(amen)}</p>' if amen else '') +
            f'</div><div class="rl-side"><p class="rl-price">{price}</p>{usd_line(pr, lang)}{clean}<p class="rl-avail">{avail}</p>'
            f'<a class="rl-ask" href="{wa}" target="_blank" rel="noopener">{u["ask"].format(ref=ref)}</a>'
            f'<a class="rl-mail" href="{mail_item_href(lang, ref, t)}">{MAIL[lang]["listing"]}</a></div></li>')

def rl_sort(p):   # available now first, El Poblado first, then by area and price
    return ((p['available_from'] or '') > TODAY, rl_area(p) != 'El Poblado', rl_area(p), rl_price(p) or 10**12)

def rl_section(lang, st, only=None, h=None, intro=None, area=None, short_note=True):
    u = RL_UI[lang]; P = [p for p in LISTINGS['properties'] if not area or rl_area(p) == area]
    if not P: return ''
    out = f'<section class="rl" aria-labelledby="rl-h"><h2 id="rl-h">{h or u["h"]}</h2><p class="rl-intro">{fill(intro or u["intro"], st)}</p>'
    for key, st_type in (('month', 'long_term'), ('short', 'short_term')):
        if only and st_type != only: continue
        grp = sorted((p for p in P if p['stay_type'] == st_type), key=rl_sort)
        if grp: out += (f'<h3>{u[key]}</h3>' if not only else '') + '<ul class="rl-list">' + ''.join(rl_item(p, lang) for p in grp) + '</ul>'
        if grp and st_type == 'short_term' and short_note: out += f'<p class="rl-intro">{u["short_more"]}</p>'
    return out + usd_note(lang) + '</section>'

# Rentals by size (backlog R7): one H2 per bedroom count with at least 2 listings, each a compact list linking to the
# full card in the list below (#p-ref), with the count and price range by month and by night, all from the feed.
RS_UI = {
 'en': dict(jump='Browse by size:', h='{n}-bedroom {kind} for rent in Medellín', apt='apartments', studio='apartments and studios', house='apartments and houses',
            jump_one='{n} bedroom', jump_many='{n} bedrooms',
            intro='As of {AS_OF}, we list {k} furnished {n}-bedroom homes{EXTRA}: {PARTS}. Prices are in Colombian pesos, plus a one-time cleaning fee. Tap a name to see the full listing, or email <a href="mailto:sales@medellinconcierge.net?subject={SUBJ}">sales@medellinconcierge.net</a> with your dates.',
            extra_studio=', {c} of them studios', extra_house=', {c} of them houses',
            month_part='{m} by the month ({RANGE} a month)', night_part='{m} by the night (from {LOW} a night)', req='{m} by the month (price on request)',
            subj='{n}-bedroom furnished rental inquiry', month='Monthly', night='By the night',
            faq_q='Do you have 1-, 2- and 3-bedroom furnished apartments for rent in Medellín?',
            faq_a='Yes. As of {AS_OF}, our furnished rentals include {SIZE_COUNTS}. This page lists them by size, with the monthly and nightly prices for each group; tell us how many bedrooms you need, your dates and your budget at <a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a> or on WhatsApp.',
            cnt='{c} with {n} {b}', beds=('bedroom', 'bedrooms')),
 'es': dict(jump='Por tamaño:', h='{kind} de {n} {hab} en arriendo en Medellín', apt='Apartamentos', studio='Apartamentos y apartaestudios', house='Apartamentos y casas',
            jump_one='{n} habitación', jump_many='{n} habitaciones',
            intro='Al {AS_OF}, tenemos {k} propiedades amobladas de {n} {hab}{EXTRA}: {PARTS}. Precios en pesos colombianos, más una tarifa de aseo única. Toque un nombre para ver la propiedad completa, o escriba a <a href="mailto:sales@medellinconcierge.net?subject={SUBJ}">sales@medellinconcierge.net</a> con sus fechas.',
            extra_studio=', {c} de ellas apartaestudios', extra_house=', {c} de ellas casas',
            month_part='{m} por meses ({RANGE} al mes)', night_part='{m} por noches (desde {LOW} la noche)', req='{m} por meses (precio bajo consulta)',
            subj='Arriendo amoblado de {n} habitaciones', month='Por meses', night='Por noches',
            faq_q='¿Tienen apartamentos amoblados de 1, 2 y 3 habitaciones en arriendo en Medellín?',
            faq_a='Sí. Al {AS_OF}, nuestros arriendos amoblados incluyen {SIZE_COUNTS}. En esta página están agrupados por tamaño, con los precios por mes y por noche de cada grupo; díganos cuántas habitaciones necesita, sus fechas y su presupuesto en <a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a> o por WhatsApp.',
            cnt='{c} de {n} {b}', beds=('habitación', 'habitaciones')),
}

def rs_groups():
    g = {}
    for p in LISTINGS['properties']:
        if p.get('bedrooms'): g.setdefault(p['bedrooms'], []).append(p)
    return [(n, g[n]) for n in sorted(g) if len(g[n]) >= 2]

def rs_size_counts(lang):
    u = RS_UI[lang]
    return rl_join([u['cnt'].format(c=len(P), n=n, b=u['beds'][n != 1]) for n, P in rs_groups()], lang)

def rs_jump(lang):
    u = RS_UI[lang]; G = rs_groups()
    if not G: return ''
    links = ' · '.join(f'<a href="#size-{n}">{(u["jump_one"] if n == 1 else u["jump_many"]).format(n=n)}</a>' for n, _ in G)
    return f'<p class="rent-updated">{u["jump"]} {links}</p>'

def rs_section(lang, st):
    u = RS_UI[lang]; ru = RL_UI[lang]; G = rs_groups()
    if not G: return ''
    out = '<section class="rl" id="by-size">'
    for n, P in G:
        studios = sum(p['property_type'] == 'Studio' for p in P); houses = sum(p['property_type'] == 'House' for p in P)
        hab = ru['beds'][n != 1]
        h = u['h'].format(n=n, kind=u['house'] if houses else u['studio'] if studios else u['apt'], hab=hab)
        extra = u['extra_house'].format(c=houses) if houses else u['extra_studio'].format(c=studios) if studios else ''
        parts = []
        for key, typ in (('month', 'long_term'), ('night', 'short_term')):
            grp = [p for p in P if p['stay_type'] == typ]
            if not grp: continue
            pr = sorted(rl_price(p) for p in grp if rl_price(p))
            if not pr: parts.append(u['req'].format(m=len(grp)) if key == 'month' else ''); continue
            if key == 'month':
                rng = f'{cop(pr[0])} COP' if pr[0] == pr[-1] else f'{cop(pr[0])} to {cop(pr[-1])} COP'.replace(' to ', ' a ' if lang == 'es' else ' to ')
                parts.append(u['month_part'].format(m=len(grp), RANGE=rng))
            else:
                parts.append(u['night_part'].format(m=len(grp), LOW=f'{cop(pr[0])} COP'))
        parts = [x for x in parts if x]
        intro = (u['intro'].replace('{AS_OF}', st['{AS_OF}']).replace('{k}', str(len(P))).replace('{n}', str(n)).replace('{hab}', hab)
                 .replace('{EXTRA}', extra).replace('{PARTS}', rl_join(parts, lang))
                 .replace('{SUBJ}', urllib.parse.quote(u['subj'].format(n=n))))
        items = ''
        for p in sorted(P, key=lambda p: (p['stay_type'] != 'long_term', rl_sort(p))):
            pr = p['price'] or {}
            price = (f'{ru["frm"] if pr.get("from") else ""}{cop(pr["amount"])} COP <span>{ru["per"].get(pr.get("per"), "")}</span>' if pr.get('amount') else ru['on_req'])
            meta = [rl_area(p), u['month'] if p['stay_type'] == 'long_term' else u['night'],
                    f'{p["bathrooms"]} {ru["baths"][p["bathrooms"] != 1]}' if p.get('bathrooms') else '',
                    ru['guests'].format(n=p['max_guests']) if p.get('max_guests') else '']
            items += (f'<li class="rl-item"><div class="rl-main"><h4><a href="#p-{(p["ref"] or "").lstrip("#")}">{html.escape(rl_title(p, lang))}</a></h4>'
                      f'<p class="rl-meta">{" · ".join(m for m in meta if m)}</p></div><div class="rl-side"><p class="rl-price">{price}</p></div></li>')
        out += f'<h2 id="size-{n}">{h}</h2><p class="rl-intro">{intro}</p>' + (br1_line(lang, '') if n == BR1_N else br2_line(lang, '') if n == BR2_N else br3_line(lang, '') if n == BR3_N else '') + f'<ul class="rl-list">{items}</ul>'
    return out + amen_line(lang, '') + '</section>'

# 2-bedroom rentals page (office report mc-2026-11-27-build, '2 bedroom apartment for rent medellín'): built only while
# the feed has 4+ two-bedroom listings with a live price or on request. br2_line() is the inbound link the other
# rentals pages print; `pre` is the path from a /rentals/-level page to the rentals folder ('' on /rentals/ itself).
BR2_N = 2
BR2_SLUG = {'en': '2-bedroom-apartments-medellin', 'es': 'apartamentos-2-habitaciones-medellin'}
BR2_P = [p for p in LISTINGS['properties'] if p.get('bedrooms') == BR2_N]
BR2_LIVE = len(BR2_P) >= 4
BR2_LINK = {'en': 'Looking for two bedrooms? See all our <a href="{h}">2-bedroom apartments for rent in Medellín</a>, by the month and by the night.',
            'es': '¿Busca dos habitaciones? Vea todos nuestros <a href="{h}">apartamentos de 2 habitaciones en arriendo en Medellín</a>, por meses y por noches.'}

def br2_line(lang, pre):
    if not BR2_LIVE: return ''
    return f'<p class="rl-intro">{BR2_LINK[lang].format(h=pre + BR2_SLUG[lang] + "/")}</p>'

# 3-bedroom page (same template as 2-bedroom; office report mc-2026-11-27-build: "1-bedroom/studio and 3-bedroom pages
# follow the same template"). 3-bedrooms include houses, so the copy says "apartments and houses" where it counts them.
BR3_N = 3
BR3_SLUG = {'en': '3-bedroom-apartments-medellin', 'es': 'apartamentos-3-habitaciones-medellin'}
BR3_P = [p for p in LISTINGS['properties'] if p.get('bedrooms') == BR3_N]
BR3_LIVE = len(BR3_P) >= 4
BR3_LINK = {'en': 'Need three bedrooms? See all our <a href="{h}">3-bedroom apartments and houses for rent in Medellín</a>, by the month and by the night.',
            'es': '¿Necesita tres habitaciones? Vea todos nuestros <a href="{h}">apartamentos y casas de 3 habitaciones en arriendo en Medellín</a>, por meses y por noches.'}
SIZE_BOTH = {'en': 'Looking for more room? See our <a href="{h2}">2-bedroom apartments</a> and our <a href="{h3}">3-bedroom apartments and houses</a> for rent in Medellín, by the month and by the night.',
             'es': '¿Busca más espacio? Vea nuestros <a href="{h2}">apartamentos de 2 habitaciones</a> y nuestros <a href="{h3}">apartamentos y casas de 3 habitaciones</a> en arriendo en Medellín, por meses y por noches.'}

def br3_line(lang, pre):
    if not BR3_LIVE: return ''
    return f'<p class="rl-intro">{BR3_LINK[lang].format(h=pre + BR3_SLUG[lang] + "/")}</p>'

# 1-bedroom / studio page (same template; office report mc-2026-11-27-build: "1-bedroom/studio and 3-bedroom pages follow
# the same template"). The feed counts studios as 1 bedroom; the copy says "apartments and studios" / "apartaestudios".
BR1_N = 1
BR1_SLUG = {'en': '1-bedroom-apartments-medellin', 'es': 'apartaestudios-y-apartamentos-1-habitacion-medellin'}
BR1_P = [p for p in LISTINGS['properties'] if p.get('bedrooms') == BR1_N]
BR1_LIVE = len(BR1_P) >= 4
BR1_LINK = {'en': 'Travelling alone or as a couple? See all our <a href="{h}">1-bedroom and studio apartments for rent in Medellín</a>, by the month and by the night.',
            'es': '¿Viene solo o en pareja? Vea todos nuestros <a href="{h}">apartaestudios y apartamentos de 1 habitación en arriendo en Medellín</a>, por meses y por noches.'}

def br1_line(lang, pre):
    if not BR1_LIVE: return ''
    return f'<p class="rl-intro">{BR1_LINK[lang].format(h=pre + BR1_SLUG[lang] + "/")}</p>'

# Amenity pages (office report mc-2026-11-28-build: Google suggests 'medellin apartment with air conditioning' and
# 'apartamento amoblado medellin con parqueadero'; the feed marks 'ac' and 'parking'). Same builder as the size pages,
# built only while 6+ listings carry the amenity. amen_line() is the inbound link the other rentals pages print.
AMEN_MIN = 6
AC_SLUG = {'en': 'apartments-with-air-conditioning-medellin', 'es': 'apartamentos-con-aire-acondicionado-medellin'}
AC_P = [p for p in LISTINGS['properties'] if 'ac' in (p.get('amenities') or [])]
AC_LIVE = len(AC_P) >= AMEN_MIN
PK_SLUG = {'en': 'apartments-with-parking-medellin', 'es': 'apartamentos-amoblados-con-parqueadero-medellin'}
PK_P = [p for p in LISTINGS['properties'] if 'parking' in (p.get('amenities') or [])]
PK_LIVE = len(PK_P) >= AMEN_MIN
AMEN_LINK = {'en': {'both': 'Need air conditioning or parking? See our <a href="{ac}">apartments with air conditioning</a> and our <a href="{pk}">apartments with parking</a> in Medellín.',
                    'ac': 'Need air conditioning? See our <a href="{ac}">furnished apartments with air conditioning in Medellín</a>.',
                    'pk': 'Bringing a car? See our <a href="{pk}">furnished apartments with parking in Medellín</a>.'},
             'es': {'both': '¿Necesita aire acondicionado o parqueadero? Vea nuestros <a href="{ac}">apartamentos con aire acondicionado</a> y nuestros <a href="{pk}">apartamentos amoblados con parqueadero</a> en Medellín.',
                    'ac': '¿Necesita aire acondicionado? Vea nuestros <a href="{ac}">apartamentos amoblados con aire acondicionado en Medellín</a>.',
                    'pk': '¿Viene en carro? Vea nuestros <a href="{pk}">apartamentos amoblados con parqueadero en Medellín</a>.'}}

def amen_line(lang, pre):
    k = 'both' if AC_LIVE and PK_LIVE else 'ac' if AC_LIVE else 'pk' if PK_LIVE else None
    if not k: return ''
    return f'<p class="rl-intro">{AMEN_LINK[lang][k].format(ac=pre + AC_SLUG[lang] + "/", pk=pre + PK_SLUG[lang] + "/")}</p>'

def size_line(lang, pre):   # one inbound line to the size pages from the monthly, short-term and area rentals pages
    if BR2_LIVE and BR3_LIVE:
        return f'<p class="rl-intro">{SIZE_BOTH[lang].format(h2=pre + BR2_SLUG[lang] + "/", h3=pre + BR3_SLUG[lang] + "/")}</p>' + br1_line(lang, pre) + amen_line(lang, pre)
    return (br2_line(lang, pre) or br3_line(lang, pre)) + br1_line(lang, pre) + amen_line(lang, pre)

# Backlog R8: a listing with a live price becomes an Offer (lease out) whose itemOffered is the apartment, the pattern
# schema.org uses for rooms and rentals (Accommodation has no `offers`). Price, currency and unit (month or night) come
# from the feed; nightly prices are "from" prices, so they go in minPrice. Listings without a price stay a bare
# Apartment/House. Never hard-code prices here.
RL_UNIT = {'month': ('MONTH', 'MON'), 'night': ('NIGHT', 'DAY')}

# Amenity pages: copy from office report mc-2026-11-28-build. Every number comes from the feed at build time.
# Not stated on purpose (James has not confirmed): electricity included, deposits, pets, minimum nights, climate figures.
_AMEN_OWN_EN = ('Do I rent from the owner or from an agency?',
                'You rent direct from Medellín Concierge, the company that manages the apartment for its owner. Each one belongs to a private owner who has hired us to manage it, and you book directly with our local team instead of through a booking platform. We confirm the price, your dates and what is included in writing.')
_AMEN_OWN_ES = ('¿Arriendo con el propietario o con una inmobiliaria?',
                'Usted arrienda directo con Medellín Concierge, la empresa que administra el apartamento para su propietario. Cada apartamento es de un propietario particular que nos contrató para administrarlo, y usted reserva directo con nuestro equipo local, sin plataforma de reservas de por medio. Le confirmamos por escrito el precio, las fechas y lo que incluye.')
AC = {
 'en': dict(title='Medellín Apartments with Air Conditioning | Furnished', crumb='Apartments with air conditioning',
            desc='Furnished apartments with air conditioning in Medellín, by the month or by the night. See which ones have AC, with live prices; email us direct.',
            h1='Furnished apartments with air conditioning in Medellín',
            lead='<strong>Not every furnished apartment in Medellín has air conditioning, so check before you book. As of {AS_OF}, {N} of the {TOTAL} furnished homes listed by Medellín Concierge have it: {PARTS}.</strong> Each one is marked “Air conditioning” in the lists below. Email <a href="{MAIL}">sales@medellinconcierge.net</a> with your dates and we confirm which rooms have a unit, and the total price, before you pay anything.',
            btn='Email us your dates', cta_all='All furnished rentals',
            p_month='{m} by the month, {RANGE} a month', p_month_req=', plus {r} more by the month with price on request', p_night='{m} by the night, from {LOW} COP a night',
            month_h='Apartments with air conditioning by the month (30 nights or more)',
            month_p='These {m} furnished homes with air conditioning rent for stays of 30 nights or more, cheapest first. Prices are per month in Colombian pesos, plus a one-time cleaning fee.',
            night_h='Apartments with air conditioning by the night',
            night_p='These {m} homes with air conditioning take shorter stays, cheapest first. Prices are “from” prices per night in Colombian pesos, plus a one-time cleaning fee; the exact price depends on your dates.',
            where_h='Where are the apartments with air conditioning?',
            where_p='As of {AS_OF}, by area:',
            where_area='<strong>{area}:</strong> {c} {apt}{PARTS}.',
            where_see=' See our <a href="{h}">furnished apartments for rent in {area}</a>.',
            where_none='<strong>{area}:</strong> none with air conditioning today; see our <a href="{h}">furnished apartments for rent in {area}</a>.',
            other='Other areas', other_l='other areas', apt=('home', 'homes'),
            wp_month='by the month from {p} COP', wp_night='by the night from {p} COP',
            size_h='Do you need air conditioning in Medellín?',
            size_p='It depends on you more than on the apartment. Ask for it if you sleep better in a cool room, if you will work from the apartment in the afternoons, or if you are staying a month or more and want the choice. If you only want it for sleeping, tell us: what matters then is a unit in the bedroom. The other {OTHER} homes we list do not have air conditioning; they are on our <a href="../rentals/">main rentals page</a>.{SMALLER}{LARGER}',
            smaller='', larger=' Also bringing a car? See our <a href="{h}">apartments with parking</a>.',
            ask_h='What should I ask before booking an apartment with air conditioning in Medellín?',
            ask=['<strong>Which rooms have a unit:</strong> every bedroom, the living room, or only the main bedroom? Send us the reference and we tell you before you book.',
                 '<strong>For a monthly stay, what the price includes:</strong> ask whether electricity and other utilities are included or billed apart for the apartment you like, and get the answer in writing.',
                 '<strong>Other features you need:</strong> each listing also shows “Washer”, “Elevator” or “Parking” when the apartment has them.'],
            how_h='How do I rent an apartment with air conditioning in Medellín directly?',
            subj='Apartment with air conditioning in Medellín – inquiry',
            body='Hi Medellín Concierge,\n\nI am looking for a furnished apartment with air conditioning in Medellín.\n\nDates (arrival – departure): \nBy the month or by the night: \nNumber of guests: \nBedrooms: \nPreferred area (El Poblado, Laureles, Envigado, Sabaneta): \nBudget: \nAir conditioning needed in (bedroom / living room / both): \n\nThank you,\n',
            wa='Hi! I’m looking for a furnished apartment with air conditioning in Medellín.',
            faq=[('Do furnished apartments in Medellín have air conditioning?',
                  'Some do and some don’t, so check each listing. As of {AS_OF}, {N} of the {TOTAL} furnished homes Medellín Concierge lists have air conditioning; they are all on this page.'),
                 ('How much is a furnished apartment with air conditioning in Medellín?',
                  'As of {AS_OF}, our furnished homes with air conditioning cost {FAQ_PRICE}, plus a one-time cleaning fee. Prices are set in Colombian pesos.'),
                 ('Which areas have apartments with air conditioning?', 'As of {AS_OF}: {AREA_COUNTS}.'),
                 ('Is the air conditioning in every room?',
                  'It depends on the apartment. Send us the listing reference and we tell you which rooms have a unit before you book.'),
                 ('Can I rent an apartment with air conditioning by the month?',
                  'Yes. The homes in the monthly list take stays of 30 nights or more. See also our <a href="../monthly-rentals-medellin/">monthly rentals in Medellín</a>.'),
                 _AMEN_OWN_EN,
                 ('Can I ask by email instead of WhatsApp?',
                  'Yes. Write to <a href="{MAIL}">sales@medellinconcierge.net</a> with your dates, the number of guests, your budget and where you need the air conditioning.')]),
 'es': dict(title='Apartamentos con aire acondicionado en Medellín', crumb='Apartamentos con aire acondicionado',
            desc='Apartamentos amoblados con aire acondicionado en Medellín, por meses o por noches. Vea cuáles lo tienen, con precios al día en pesos; escríbanos directo.',
            h1='Apartamentos amoblados con aire acondicionado en Medellín',
            lead='<strong>No todos los apartamentos amoblados en Medellín tienen aire acondicionado, así que confírmelo antes de reservar. Al {AS_OF}, {N} de los {TOTAL} inmuebles amoblados publicados por Medellín Concierge lo tienen: {PARTS}.</strong> Cada uno aparece marcado con «Aire acondicionado» en las listas. Escríbanos a <a href="{MAIL}">sales@medellinconcierge.net</a> con sus fechas y le confirmamos en qué habitaciones hay equipo, y el valor total, antes de que pague.',
            btn='Envíenos sus fechas', cta_all='Todos los arriendos amoblados',
            p_month='{m} por meses, {RANGE} al mes', p_month_req=', más {r} por meses con precio a consultar', p_night='{m} por noches, desde {LOW} COP la noche',
            month_h='Apartamentos con aire acondicionado por meses (30 noches o más)',
            month_p='Estos {m} inmuebles amoblados con aire acondicionado se arriendan por estancias de 30 noches o más, del más económico al más costoso. Los precios son por mes, en pesos colombianos, más una tarifa de aseo que se paga una sola vez.',
            night_h='Apartamentos con aire acondicionado por noches',
            night_p='Estos {m} inmuebles con aire acondicionado reciben estancias cortas, del más económico al más costoso. Los precios son «desde», por noche, en pesos colombianos, más una tarifa de aseo única; el valor exacto depende de sus fechas.',
            where_h='¿En qué zonas hay apartamentos con aire acondicionado?',
            where_p='Al {AS_OF}, por zona:',
            where_area='<strong>{area}:</strong> {c} {apt}{PARTS}.',
            where_see=' Vea nuestros <a href="{h}">apartamentos amoblados en arriendo en {area}</a>.',
            where_none='<strong>{area}:</strong> hoy no tenemos ninguno con aire acondicionado; vea nuestros <a href="{h}">apartamentos amoblados en arriendo en {area}</a>.',
            other='Otras zonas', other_l='otras zonas', apt=('inmueble', 'inmuebles'),
            wp_month='por meses desde {p} COP', wp_night='por noches desde {p} COP',
            size_h='¿Necesita aire acondicionado en Medellín?',
            size_p='Depende más de usted que del apartamento. Pídalo si duerme mejor con el cuarto fresco, si va a trabajar desde el apartamento en las tardes o si se queda un mes o más y quiere tener la opción. Si solo lo quiere para dormir, díganoslo: en ese caso lo que importa es que haya equipo en la habitación. Los otros {OTHER} inmuebles que tenemos publicados no tienen aire; están en nuestra <a href="../arriendos/">página de arriendos</a>.{SMALLER}{LARGER}',
            smaller='', larger=' ¿También viene en carro? Vea nuestros <a href="{h}">apartamentos con parqueadero</a>.',
            ask_h='¿Qué preguntar antes de reservar un apartamento con aire acondicionado en Medellín?',
            ask=['<strong>En qué habitaciones hay equipo:</strong> ¿en todas, en la sala o solo en la principal? Envíenos la referencia y se lo decimos antes de reservar.',
                 '<strong>Si es por meses, qué incluye el precio:</strong> pregunte si la energía y los demás servicios públicos están incluidos o se cobran aparte en el apartamento que le gusta, y pida la respuesta por escrito.',
                 '<strong>Lo demás que necesita:</strong> cada anuncio también muestra «Lavadora», «Ascensor» o «Parqueadero» cuando el apartamento los tiene.'],
            how_h='¿Cómo arriendo directo un apartamento con aire acondicionado en Medellín?',
            subj='Apartamento con aire acondicionado en Medellín – consulta',
            body='Hola, Medellín Concierge:\n\nBusco un apartamento amoblado con aire acondicionado en Medellín.\n\nFechas (llegada – salida): \nPor meses o por noches: \nNúmero de personas: \nHabitaciones: \nZona preferida (El Poblado, Laureles, Envigado, Sabaneta): \nPresupuesto: \nNecesito aire en (habitación / sala / ambas): \n\nGracias,\n',
            wa='¡Hola! Busco un apartamento amoblado con aire acondicionado en Medellín.',
            faq=[('¿Los apartamentos amoblados en Medellín tienen aire acondicionado?',
                  'Unos sí y otros no, así que revise cada anuncio. Al {AS_OF}, {N} de los {TOTAL} inmuebles amoblados que Medellín Concierge tiene publicados tienen aire acondicionado; todos están en esta página.'),
                 ('¿Cuánto cuesta un apartamento amoblado con aire acondicionado en Medellín?',
                  'Al {AS_OF}, nuestros inmuebles amoblados con aire acondicionado cuestan {FAQ_PRICE}, más una tarifa de aseo única. Los precios están en pesos colombianos.'),
                 ('¿En qué zonas hay apartamentos con aire acondicionado?', 'Al {AS_OF}: {AREA_COUNTS}.'),
                 ('¿El aire acondicionado está en todas las habitaciones?',
                  'Depende del apartamento. Envíenos la referencia del anuncio y le decimos en qué habitaciones hay equipo antes de reservar.'),
                 ('¿Puedo arrendar por meses un apartamento con aire acondicionado?',
                  'Sí. Los de la lista por meses reciben estancias de 30 noches o más. Vea también nuestros <a href="../arriendos-por-meses-medellin/">apartamentos amoblados por meses en Medellín</a>.'),
                 _AMEN_OWN_ES,
                 ('¿Puedo escribir por correo en vez de WhatsApp?',
                  'Sí. Escríbanos a <a href="{MAIL}">sales@medellinconcierge.net</a> con sus fechas, cuántas personas son, su presupuesto y dónde necesita el aire.')]),
}
PK = {
 'en': dict(title='Medellín Apartments with Parking | Furnished Rentals', crumb='Apartments with parking',
            desc='Furnished apartments with parking in Medellín, by the month or by the night. See which ones have a parking space, with live prices; email us direct.',
            h1='Furnished apartments with parking in Medellín',
            lead='<strong>Bringing or renting a car? As of {AS_OF}, {N} of the {TOTAL} furnished homes listed by Medellín Concierge have parking: {PARTS}.</strong> Each one is marked “Parking” in the lists below. Email <a href="{MAIL}">sales@medellinconcierge.net</a> with your dates and your vehicle, and we confirm the parking space and the total price before you book.',
            btn='Email us your dates', cta_all='All furnished rentals',
            p_month='{m} by the month, {RANGE} a month', p_month_req=', plus {r} more by the month with price on request', p_night='{m} by the night, from {LOW} COP a night',
            month_h='Apartments with parking by the month (30 nights or more)',
            month_p='These {m} furnished homes with parking rent for stays of 30 nights or more, cheapest first. Prices are per month in Colombian pesos, plus a one-time cleaning fee.',
            night_h='Apartments with parking by the night',
            night_p='These {m} homes with parking take shorter stays, cheapest first. Prices are “from” prices per night in Colombian pesos, plus a one-time cleaning fee; the exact price depends on your dates.',
            where_h='Where are the apartments with parking?',
            where_p='As of {AS_OF}, by area:',
            where_area='<strong>{area}:</strong> {c} {apt}{PARTS}.',
            where_see=' See our <a href="{h}">furnished apartments for rent in {area}</a>.',
            where_none='<strong>{area}:</strong> none with parking today; see our <a href="{h}">furnished apartments for rent in {area}</a>.',
            other='Other areas', other_l='other areas', apt=('home', 'homes'),
            wp_month='by the month from {p} COP', wp_night='by the night from {p} COP',
            size_h='Do you need parking in Medellín?',
            size_p='Only if you will have a car or motorcycle. Many people staying in El Poblado or Laureles get around on foot, by taxi or ride-hailing app, or on the Metro, and do not need a space. If you are driving in from another city or renting a car for trips out of Medellín, choose one of these. The other {OTHER} homes we list do not have parking; they are on our <a href="../rentals/">main rentals page</a>.{SMALLER}{LARGER}',
            smaller='', larger=' Need air conditioning too? See our <a href="{h}">apartments with air conditioning</a>.',
            ask_h='What should I ask about the parking space before renting in Medellín?',
            ask=['<strong>Where it is:</strong> inside the building, and covered or not?',
                 '<strong>How many vehicles, and what size:</strong> does it fit an SUV, or a motorcycle as well as a car?',
                 '<strong>Whether it is included in the price shown.</strong> The listings only say the apartment has parking, so send us the reference and we confirm all of this in writing before you book.'],
            how_h='How do I rent an apartment with parking in Medellín directly?',
            subj='Apartment with parking in Medellín – inquiry',
            body='Hi Medellín Concierge,\n\nI am looking for a furnished apartment with parking in Medellín.\n\nDates (arrival – departure): \nBy the month or by the night: \nNumber of guests: \nBedrooms: \nPreferred area (El Poblado, Laureles, Envigado, Sabaneta): \nBudget: \nVehicle (car / SUV / motorcycle): \n\nThank you,\n',
            wa='Hi! I’m looking for a furnished apartment with parking in Medellín.',
            faq=[('Do furnished apartments in Medellín come with parking?',
                  'Some do. As of {AS_OF}, {N} of the {TOTAL} furnished homes Medellín Concierge lists have parking; they are all on this page.'),
                 ('How much is a furnished apartment with parking in Medellín?',
                  'As of {AS_OF}, our furnished homes with parking cost {FAQ_PRICE}, plus a one-time cleaning fee. Prices are set in Colombian pesos.'),
                 ('Which areas have apartments with parking?', 'As of {AS_OF}: {AREA_COUNTS}.'),
                 ('Is the parking space included in the price?',
                  'Ask us with the listing reference: we confirm in writing whether the space is included, where it is and what vehicle fits before you book.'),
                 ('Can I rent an apartment with parking by the month?',
                  'Yes. The homes in the monthly list take stays of 30 nights or more. See also our <a href="../monthly-rentals-medellin/">monthly rentals in Medellín</a>.'),
                 _AMEN_OWN_EN,
                 ('Can I ask by email instead of WhatsApp?',
                  'Yes. Write to <a href="{MAIL}">sales@medellinconcierge.net</a> with your dates, the number of guests, your budget and your vehicle.')]),
 'es': dict(title='Apartamentos amoblados con parqueadero en Medellín', crumb='Apartamentos con parqueadero',
            desc='Apartamentos amoblados con parqueadero en Medellín, por meses o por noches. Vea cuáles tienen parqueadero, con precios al día en pesos; escríbanos.',
            h1='Apartamentos amoblados con parqueadero en Medellín',
            lead='<strong>¿Viene en carro o va a alquilar uno? Al {AS_OF}, {N} de los {TOTAL} inmuebles amoblados publicados por Medellín Concierge tienen parqueadero: {PARTS}.</strong> Cada uno aparece marcado con «Parqueadero» en las listas. Escríbanos a <a href="{MAIL}">sales@medellinconcierge.net</a> con sus fechas y su vehículo, y le confirmamos el parqueadero y el valor total antes de reservar.',
            btn='Envíenos sus fechas', cta_all='Todos los arriendos amoblados',
            p_month='{m} por meses, {RANGE} al mes', p_month_req=', más {r} por meses con precio a consultar', p_night='{m} por noches, desde {LOW} COP la noche',
            month_h='Apartamentos con parqueadero por meses (30 noches o más)',
            month_p='Estos {m} inmuebles amoblados con parqueadero se arriendan por estancias de 30 noches o más, del más económico al más costoso. Los precios son por mes, en pesos colombianos, más una tarifa de aseo que se paga una sola vez.',
            night_h='Apartamentos con parqueadero por noches',
            night_p='Estos {m} inmuebles con parqueadero reciben estancias cortas, del más económico al más costoso. Los precios son «desde», por noche, en pesos colombianos, más una tarifa de aseo única; el valor exacto depende de sus fechas.',
            where_h='¿En qué zonas hay apartamentos con parqueadero?',
            where_p='Al {AS_OF}, por zona:',
            where_area='<strong>{area}:</strong> {c} {apt}{PARTS}.',
            where_see=' Vea nuestros <a href="{h}">apartamentos amoblados en arriendo en {area}</a>.',
            where_none='<strong>{area}:</strong> hoy no tenemos ninguno con parqueadero; vea nuestros <a href="{h}">apartamentos amoblados en arriendo en {area}</a>.',
            other='Otras zonas', other_l='otras zonas', apt=('inmueble', 'inmuebles'),
            wp_month='por meses desde {p} COP', wp_night='por noches desde {p} COP',
            size_h='¿Necesita parqueadero en Medellín?',
            size_p='Solo si va a tener carro o moto. Mucha gente que se queda en El Poblado o Laureles se mueve a pie, en taxi o por aplicación, o en el Metro, y no lo necesita. Si llega manejando desde otra ciudad o va a alquilar un carro para salir de Medellín, elija uno de estos. Los otros {OTHER} inmuebles que tenemos publicados no tienen parqueadero; están en nuestra <a href="../arriendos/">página de arriendos</a>.{SMALLER}{LARGER}',
            smaller='', larger=' ¿También necesita aire acondicionado? Vea nuestros <a href="{h}">apartamentos con aire acondicionado</a>.',
            ask_h='¿Qué preguntar sobre el parqueadero antes de arrendar en Medellín?',
            ask=['<strong>Dónde queda:</strong> ¿dentro del edificio, cubierto o descubierto?',
                 '<strong>Para cuántos vehículos y de qué tamaño:</strong> ¿cabe una camioneta, o una moto además del carro?',
                 '<strong>Si está incluido en el precio publicado.</strong> Los anuncios solo indican que el apartamento tiene parqueadero, así que envíenos la referencia y le confirmamos todo por escrito antes de reservar.'],
            how_h='¿Cómo arriendo directo un apartamento con parqueadero en Medellín?',
            subj='Apartamento amoblado con parqueadero en Medellín – consulta',
            body='Hola, Medellín Concierge:\n\nBusco un apartamento amoblado con parqueadero en Medellín.\n\nFechas (llegada – salida): \nPor meses o por noches: \nNúmero de personas: \nHabitaciones: \nZona preferida (El Poblado, Laureles, Envigado, Sabaneta): \nPresupuesto: \nVehículo (carro / camioneta / moto): \n\nGracias,\n',
            wa='¡Hola! Busco un apartamento amoblado con parqueadero en Medellín.',
            faq=[('¿Los apartamentos amoblados en Medellín tienen parqueadero?',
                  'Algunos sí. Al {AS_OF}, {N} de los {TOTAL} inmuebles amoblados que Medellín Concierge tiene publicados tienen parqueadero; todos están en esta página.'),
                 ('¿Cuánto cuesta un apartamento amoblado con parqueadero en Medellín?',
                  'Al {AS_OF}, nuestros inmuebles amoblados con parqueadero cuestan {FAQ_PRICE}, más una tarifa de aseo única. Los precios están en pesos colombianos.'),
                 ('¿En qué zonas hay apartamentos con parqueadero?', 'Al {AS_OF}: {AREA_COUNTS}.'),
                 ('¿El parqueadero está incluido en el precio?',
                  'Pregúntenos con la referencia del anuncio: le confirmamos por escrito si está incluido, dónde queda y qué vehículo cabe antes de reservar.'),
                 ('¿Puedo arrendar por meses un apartamento con parqueadero?',
                  'Sí. Los de la lista por meses reciben estancias de 30 noches o más. Vea también nuestros <a href="../arriendos-por-meses-medellin/">apartamentos amoblados por meses en Medellín</a>.'),
                 _AMEN_OWN_ES,
                 ('¿Puedo escribir por correo en vez de WhatsApp?',
                  'Sí. Escríbanos a <a href="{MAIL}">sales@medellinconcierge.net</a> con sus fechas, cuántas personas son, su presupuesto y su vehículo.')]),
}

def rl_offer(p, it):
    pr = p['price'] or {}
    if not pr.get('amount') or pr.get('per') not in RL_UNIT: return None
    text, code = RL_UNIT[pr['per']]
    spec = {'@type': 'UnitPriceSpecification', 'priceCurrency': 'COP', 'unitText': text, 'unitCode': code,
            'referenceQuantity': {'@type': 'QuantitativeValue', 'value': 1, 'unitCode': code}}
    spec['minPrice' if pr.get('from') else 'price'] = pr['amount']
    off = {'@type': 'Offer', 'name': it['name'], 'url': it['url'], 'businessFunction': 'http://purl.org/goodrelations/v1#LeaseOut',
           'price': pr['amount'], 'priceCurrency': 'COP', 'priceSpecification': spec,
           'offeredBy': {'@id': business_id(), 'name': BUSINESS['name']}, 'itemOffered': it}
    af = p.get('available_from')
    if af and af > TODAY: off['availabilityStarts'] = af
    return off

def rl_schema(lang, url, only=None, name=None, area=None):
    P = sorted((p for p in LISTINGS['properties'] if (not only or p['stay_type'] == only) and (not area or rl_area(p) == area)), key=lambda p: (p['stay_type'] != 'long_term', rl_sort(p)))
    items = []
    for i, p in enumerate(P, 1):
        typ = {'Apartment': 'Apartment', 'Condo': 'Apartment', 'Studio': 'Apartment', 'House': 'House'}.get(p['property_type'], 'Accommodation')
        addr = {'@type': 'PostalAddress', 'addressLocality': rl_area(p), 'addressCountry': 'CO'}
        if rl_area(p) in RL_ANTIOQUIA: addr['addressRegion'] = 'Antioquia'
        it = {'@type': typ, 'name': rl_title(p, lang), 'url': url + '#p-' + (p['ref'] or '').lstrip('#'), 'address': addr}
        if p.get('bedrooms'): it['numberOfBedrooms'] = p['bedrooms']
        if p.get('bathrooms'): it['numberOfBathroomsTotal'] = p['bathrooms']
        if p.get('max_guests'): it['occupancy'] = {'@type': 'QuantitativeValue', 'maxValue': p['max_guests']}
        it = rl_offer(p, it) or it
        items.append({'@type': 'ListItem', 'position': i, 'item': it})
    return {'@type': 'ItemList', 'name': name or RL_UI[lang]['h'], 'numberOfItems': len(items), 'itemListElement': items}

# GEO/AEO entity pass (Lupa, Dec 22 2026, furnished-rentals cluster): every property management page carries a Service
# node (serviceType, provider, areaServed, fee offers); the rentals pages only had CollectionPage + ItemList, so AI
# engines had no 'furnished rentals in Medellín' service tied to the business entity. rental_service() adds it, built
# from the same feed slice the page lists: areaServed = the areas with listings, offers = 'from' price per month and
# per night (lowPrice only, never a made-up high price) with the listing count. No rating or review markup.
RSV_UI = {
 'en': {None: 'Furnished apartment rentals', 'long_term': 'Monthly furnished apartment rentals (30+ nights)',
        'short_term': 'Short-term furnished apartment rentals (by the night)',
        'month': 'Furnished rentals by the month', 'night': 'Furnished rentals by the night'},
 'es': {None: 'Arriendo de apartamentos amoblados', 'long_term': 'Arriendo de apartamentos amoblados por meses (30 noches o más)',
        'short_term': 'Arriendo de apartamentos amoblados por días',
        'month': 'Amoblados en arriendo por meses', 'night': 'Amoblados en arriendo por noches'},
}
def rental_service(lang, url, name, only=None, area=None):
    P = [p for p in LISTINGS['properties'] if (not only or p['stay_type'] == only) and (not area or rl_area(p) == area)]
    if not P: return None
    places = []
    for p in P:
        a = rl_area(p)
        if a not in places: places.append(a)
    offers = []
    for per in ('month', 'night'):
        amts = [p['price']['amount'] for p in P if (p.get('price') or {}).get('per') == per and (p['price'] or {}).get('amount')]
        if not amts: continue
        text, code = RL_UNIT[per]
        offers.append({'@type': 'AggregateOffer', 'name': RSV_UI[lang][per], 'priceCurrency': 'COP', 'lowPrice': min(amts),
                       'offerCount': len(amts), 'businessFunction': 'http://purl.org/goodrelations/v1#LeaseOut',
                       'priceSpecification': {'@type': 'UnitPriceSpecification', 'priceCurrency': 'COP', 'minPrice': min(amts),
                                              'unitText': text, 'unitCode': code},
                       'validFrom': LISTINGS['as_of'], 'url': url})
    svc = {'@type': 'Service', '@id': url + '#service', 'name': name, 'serviceType': RSV_UI[lang][only], 'url': url,
           'inLanguage': lang, 'provider': {'@id': business_id(), 'name': BUSINESS['name'], 'legalName': BUSINESS['legal_name'],
                                            'url': SITE, 'telephone': BUSINESS['telephone'], 'email': BUSINESS['email']},
           'areaServed': [{'@type': 'Place', 'name': a, 'address': {'@type': 'PostalAddress', 'addressLocality': a,
                           **({'addressRegion': 'Antioquia'} if a in RL_ANTIOQUIA else {}), 'addressCountry': 'CO'}} for a in places],
           'availableChannel': {'@type': 'ServiceChannel', 'serviceUrl': url, 'availableLanguage': ['en', 'es'],
                                'servicePhone': {'@type': 'ContactPoint', 'telephone': BUSINESS['telephone'], 'email': BUSINESS['email'],
                                                 'contactType': 'reservations'}}}
    if offers: svc['offers'] = offers
    return svc

# GEO/AEO (Dec 5 2026, furnished-rentals cluster): 'How much does it cost to rent a furnished apartment in Medellín?'
# as a question H2 on /rentals/ + /es/arriendos/ with a cost table by size and stay type, all from the HostFlow feed
# (counts, monthly range, nightly 'from', cleaning-fee range), dated "as of" the feed. Never hard-coded prices.
RC_UI = {
 'en': dict(size='Size', month='By the month (30+ nights)', night='By the night', clean='One-time cleaning fee',
            lbl={1: '1 bedroom or studio', 2: '2 bedrooms', 3: '3 bedrooms'}, slug={1: BR1_SLUG, 2: BR2_SLUG, 3: BR3_SLUG},
            rng='{c} listed: {lo} to {hi} COP a month', one='{c} listed: {lo} COP a month', frm='{c} listed: from {lo} COP a night',
            none='—', clean_v='{lo} to {hi} COP, shown on each listing', by='{lbl}: {v}', to=' to '),
 'es': dict(size='Tamaño', month='Por meses (30 noches o más)', night='Por noches', clean='Tarifa de aseo única',
            lbl={1: '1 habitación o apartaestudio', 2: '2 habitaciones', 3: '3 habitaciones'}, slug={1: BR1_SLUG, 2: BR2_SLUG, 3: BR3_SLUG},
            rng='{c} en arriendo: de {lo} a {hi} COP al mes', one='{c} en arriendo: {lo} COP al mes', frm='{c} en arriendo: desde {lo} COP la noche',
            none='—', clean_v='de {lo} a {hi} COP, indicada en cada propiedad', by='{lbl}: {v}', to=' a '),
}
RC_LIVE = {1: BR1_LIVE, 2: BR2_LIVE, 3: BR3_LIVE}

def rc_cells(lang):
    u = RC_UI[lang]; g = {}
    for p in LISTINGS['properties']:
        if not p.get('bedrooms') or not rl_price(p): continue
        per = (p.get('price') or {}).get('per')
        key = 'month' if p['stay_type'] == 'long_term' and per == 'month' else 'night' if p['stay_type'] == 'short_term' and per == 'night' else None
        if key: g.setdefault(min(p['bedrooms'], 3), {}).setdefault(key, []).append(rl_price(p))
    rows = []
    for n in sorted(g):
        m, ni = sorted(g[n].get('month', [])), sorted(g[n].get('night', []))
        mc = (u['one'] if m and m[0] == m[-1] else u['rng']).format(c=len(m), lo=cop(m[0]), hi=cop(m[-1])) if m else u['none']
        nc = u['frm'].format(c=len(ni), lo=cop(ni[0])) if ni else u['none']
        rows.append((n, mc, nc, m))
    return rows

def rc_table(lang):
    u = RC_UI[lang]; rows = rc_cells(lang)
    if not rows: return ''
    body = ''
    for n, mc, nc, _ in rows:
        lbl = u['lbl'][n]
        if RC_LIVE.get(n): lbl = f'<a href="{u["slug"][n][lang]}/">{lbl}</a>'
        body += f'<tr><th>{lbl}</th><td>{mc}</td><td>{nc}</td></tr>'
    clean = [p['cleaning_fee'] for p in LISTINGS['properties'] if p.get('cleaning_fee')]
    if clean:
        body += f'<tr><th>{u["clean"]}</th><td colspan="2">{u["clean_v"].format(lo=cop(min(clean)), hi=cop(max(clean)))}</td></tr>'
    return (f'<div class="table-scroll"><table class="price-table"><thead><tr><th>{u["size"]}</th><th>{u["month"]}</th>'
            f'<th>{u["night"]}</th></tr></thead><tbody>{body}</tbody></table></div>')

def rc_by_size(lang):   # short 'from' line per size for the bold answer and the FAQ: '1 bedroom or studio: from $6.000.000 COP'
    u = RC_UI[lang]; out = []
    for n, _, _, m in rc_cells(lang):
        if m: out.append(u['by'].format(lbl=u['lbl'][n], v=(f'{cop(m[0])}' if m[0] == m[-1] else f'{cop(m[0])}{u["to"]}{cop(m[-1])}')))
    return rl_join(out, lang) if out else ''

# Dec 29 2026 (GEO/AEO, furnished cluster): llms.txt answer for 'how much is a 1/2/3-bedroom furnished apartment in
# Medellín?', the same feed numbers as the cost-by-size table on /rentals/#cost (rc_cells). Empty if the feed has no sizes.
LLMS_SIZE_UI = {
 'en': dict(lbl={1: '1 bedroom or studio', 2: '2 bedrooms', 3: '3 bedrooms or more'}, m='{lbl} {lo} to {hi} COP', m1='{lbl} {lo} COP',
            n='{lbl} from {lo} COP', q='How much does a 1-bedroom, 2-bedroom or 3-bedroom furnished apartment cost in Medellín?',
            lead='In {name} listings, as of {asof}, ', month='by the month (30 nights or more): {v}', night='By the night: {v}',
            tail='; plus a one-time cleaning fee. The price depends on the area, building and season; {name}, {rating}, rents them direct and confirms the total in writing. {url}'),
 'es': dict(lbl={1: '1 habitación o apartaestudio', 2: '2 habitaciones', 3: '3 habitaciones o más'}, m='{lbl} de {lo} a {hi} COP', m1='{lbl} {lo} COP',
            n='{lbl} desde {lo} COP', q='¿Cuánto cuesta un apartamento amoblado de 1, 2 o 3 habitaciones en Medellín?',
            lead='En las propiedades de {name}, al {asof}, ', month='por meses (30 noches o más): {v}', night='Por noches: {v}',
            tail='; más una tarifa de aseo única. El precio depende de la zona, el edificio y la temporada; {name}, con {rating}, los arrienda directo y le confirma el total por escrito. {url}'),
}

def llms_size_line(lang):
    u = LLMS_SIZE_UI[lang]; g = {}
    for p in LISTINGS['properties']:
        if not p.get('bedrooms') or not rl_price(p): continue
        per = (p.get('price') or {}).get('per')
        key = 'month' if p['stay_type'] == 'long_term' and per == 'month' else 'night' if p['stay_type'] == 'short_term' and per == 'night' else None
        if key: g.setdefault(min(p['bedrooms'], 3), {}).setdefault(key, []).append(rl_price(p))
    if len(g) < 2: return []
    ms, ns = [], []
    for n in sorted(g):
        m, ni = sorted(g[n].get('month', [])), sorted(g[n].get('night', []))
        if m: ms.append((u['m1'] if m[0] == m[-1] else u['m']).format(lbl=u['lbl'][n], lo=cop(m[0]), hi=cop(m[-1])))
        if ni: ns.append(u['n'].format(lbl=u['lbl'][n], lo=cop(ni[0])))
    parts = ([u['month'].format(v='; '.join(ms))] if ms else []) + ([u['night'].format(v='; '.join(ns))] if ns else [])
    url = SITE + ('rentals/#cost' if lang == 'en' else 'es/arriendos/#costo')
    return [f"- {u['q']} " + u['lead'].format(name=BUSINESS['name'], asof=human_date(LISTINGS['as_of'] or TODAY, lang))
            + '. '.join(parts) + u['tail'].format(name=BUSINESS['name'], rating=rating_text(lang), url=url)]

# GEO/AEO (Dec 7 2026, office report mc-2026-12-07: AI answers for renter questions quote price ranges by
# neighborhood): 'How much does a furnished apartment cost in El Poblado, Laureles, Envigado or Sabaneta?' on /rentals/
# + /es/arriendos/, with a table by area (homes listed, monthly from, nightly from), all from the HostFlow feed.
RAP_AREAS = [('El Poblado', 'el-poblado'), ('Laureles', 'laureles'), ('Envigado', 'envigado'), ('Sabaneta', 'sabaneta')]
RAP_UI = {
 'en': dict(area='Area', n='Homes listed', month='By the month', night='By the night from', m='{v} COP a month', ni='{v} COP a night',
            m2='{a} to {b} COP a month', line_m='from {v} COP a month', line_m2='from {a} to {b} COP a month', usd2=' (about {a} to {b})', line_n='from {v} COP a night', or_=' or ', in_='{a} {x}',
            other=', and we also list {n} more in {areas}', rest='other parts of Medellín'),
 'es': dict(area='Zona', n='Inmuebles', month='Por meses', night='Por noches desde', m='{v} COP al mes', ni='{v} COP la noche',
            m2='de {a} a {b} COP al mes', line_m='desde {v} COP al mes', line_m2='de {a} a {b} COP al mes', usd2=' (unos {a} a {b}{when})', line_n='desde {v} COP la noche', or_=' o ', in_='{a}, {x}',
            other='; también tenemos {n} más en {areas}', rest='otros sectores de Medellín'),
}

def rap_rows():
    rows = []
    for area, slug in RAP_AREAS:
        P = [p for p in LISTINGS['properties'] if rl_area(p) == area]
        m = sorted(rl_price(p) for p in P if p['stay_type'] == 'long_term' and (p.get('price') or {}).get('per') == 'month' and rl_price(p))
        n = sorted(rl_price(p) for p in P if p['stay_type'] == 'short_term' and (p.get('price') or {}).get('per') == 'night' and rl_price(p))
        if P: rows.append((area, slug, len(P), m[0] if m else None, n[0] if n else None, m[-1] if m else None))
    return rows

# Dec 21 2026 (office report mc-2026-12-21: Google's 'furnished apartments medellin' AI answer is built around monthly
# US$ ranges by neighborhood and leaves us out): the monthly column and line show our own lowest-to-highest listed
# monthly price per area, with approximate US$ at the TRM (English table and both lines). Still only feed prices.
def rap_month(u, lang, lo, hi, line, first):
    if not lo: return ''
    if lo == hi:
        return u['line_m' if line else 'm'].format(v=cop(lo)) + (usd_paren(lo, lang, dated=first) if line else '')
    t = u['line_m2' if line else 'm2'].format(a=cop(lo), b=cop(hi))
    if TRM and (line or lang == 'en'):
        f = (lambda x: usd(x, TRM).replace(',', '.')) if lang == 'es' else (lambda x: usd(x, TRM))
        when = f' a la TRM del {human_date(TRM["date"], "es")}' if lang == 'es' and first else ''
        t += u['usd2'].format(a=f(lo), b=f(hi), when=when) if line else f'<br><span class="rl-fee">about {f(lo)} to {f(hi)}</span>'
    return t

def rap_fill(lang):
    u = RAP_UI[lang]; rows = rap_rows()
    body = ''.join(f'<tr><th><a href="{slug}/">{area}</a></th><td>{c}</td><td>{rap_month(u, lang, m, mx, False, False) or "—"}</td>'
                   f'<td>{u["ni"].format(v=cop(n)) if n else "—"}</td></tr>' for area, slug, c, m, n, mx in rows)
    table = (f'<div class="table-scroll"><table class="price-table"><thead><tr><th>{u["area"]}</th><th>{u["n"]}</th><th>{u["month"]}</th>'
             f'<th>{u["night"]}</th></tr></thead><tbody>{body}</tbody></table></div>') if rows else ''
    parts = []
    for area, _, _, m, n, mx in rows:
        x = u['or_'].join(([rap_month(u, lang, m, mx, True, not parts)] if m else []) + ([u['line_n'].format(v=cop(n))] if n else []))
        if x: parts.append(u['in_'].format(a=area, x=x))
    main = {a for a, _ in RAP_AREAS}
    others = sorted({rl_area(p) for p in LISTINGS['properties'] if rl_area(p) not in main and rl_area(p) in RL_ANTIOQUIA})
    n_other = sum(rl_area(p) in others for p in LISTINGS['properties'])
    return {'{AREA_TABLE}': table, '{AREA_PRICE_LINE}': '; '.join(parts),
            '{AREA_OTHER}': u['other'].format(n=n_other, areas=rl_join([a for a in others if a != 'Medellín'] + ([u['rest']] if 'Medellín' in others else []), lang)) if others else ''}

# GEO/AEO (Dec 24 2026, furnished cluster): 'Which furnished apartment in Medellín fits 4, 6 or 8 people?' on /rentals/ +
# /es/arriendos/. People ask AI and Google by group size ('apartamento para 6 personas en Medellín'); the feed's
# max_guests gives a table by how many guests each home sleeps (homes, bedrooms, lowest monthly and nightly price).
RG_BUCKETS = [(1, 2), (3, 4), (5, 6), (7, 999)]
RG_UI = {
 'en': dict(cap='Sleeps', n='Homes listed', beds='Bedrooms', month='By the month from', night='By the night from',
            lbl={(1, 2): 'Up to 2 guests', (3, 4): '3 or 4 guests', (5, 6): '5 or 6 guests', (7, 999): '7 or more guests'},
            b1='{a} bedroom', b2='{a} bedrooms', b3='{a} to {b} bedrooms', m='{v} COP a month', ni='{v} COP a night',
            line='{n4} of our {n} furnished homes sleep 4 or more guests and {n6} sleep 6 or more; the largest sleeps {mx}'),
 'es': dict(cap='Capacidad', n='Inmuebles', beds='Habitaciones', month='Por meses desde', night='Por noches desde',
            lbl={(1, 2): 'Hasta 2 personas', (3, 4): '3 o 4 personas', (5, 6): '5 o 6 personas', (7, 999): '7 o más personas'},
            b1='{a} habitación', b2='{a} habitaciones', b3='de {a} a {b} habitaciones', m='{v} COP al mes', ni='{v} COP la noche',
            line='{n4} de nuestros {n} inmuebles amoblados son para 4 personas o más y {n6} para 6 o más; el más grande recibe hasta {mx} personas'),
}

def rg_fill(lang):
    u = RG_UI[lang]; P = [p for p in LISTINGS['properties'] if p.get('max_guests')]
    if not P: return {'{GUESTS_TABLE}': '', '{GUESTS_LINE}': ''}
    rows = ''
    for lo, hi in RG_BUCKETS:
        G = [p for p in P if lo <= p['max_guests'] <= hi]
        if not G: continue
        bd = sorted({p['bedrooms'] for p in G if p.get('bedrooms')})
        b = '—' if not bd else (u['b1' if bd[0] == 1 else 'b2'].format(a=bd[0]) if len(bd) == 1 else u['b3'].format(a=bd[0], b=bd[-1]))
        m = [rl_price(p) for p in G if p['stay_type'] == 'long_term' and (p.get('price') or {}).get('per') == 'month' and rl_price(p)]
        n = [rl_price(p) for p in G if p['stay_type'] == 'short_term' and (p.get('price') or {}).get('per') == 'night' and rl_price(p)]
        rows += (f'<tr><th>{u["lbl"][(lo, hi)]}</th><td>{len(G)}</td><td>{b}</td><td>{u["m"].format(v=cop(min(m))) if m else "—"}</td>'
                 f'<td>{u["ni"].format(v=cop(min(n))) if n else "—"}</td></tr>')
    table = (f'<div class="table-scroll"><table class="price-table"><thead><tr><th>{u["cap"]}</th><th>{u["n"]}</th><th>{u["beds"]}</th>'
             f'<th>{u["month"]}</th><th>{u["night"]}</th></tr></thead><tbody>{rows}</tbody></table></div>')
    line = u['line'].format(n=len(P), n4=sum(p['max_guests'] >= 4 for p in P), n6=sum(p['max_guests'] >= 6 for p in P), mx=max(p['max_guests'] for p in P))
    return {'{GUESTS_TABLE}': table, '{GUESTS_LINE}': line}

# GEO/AEO (Dec 25 2026, furnished cluster): 'Do furnished apartments in Medellín have air conditioning, a washer or
# parking?' on /rentals/ + /es/arriendos/. Counts come from the feed's amenities, so they follow every refresh.
RA_ORDER = ('ac', 'washer', 'elevator', 'parking', 'dryer')
RA_UI = {
 'en': dict(h='Amenity', n='Homes listed', m='By the month', ni='By the night', frm='Monthly from',
            line='of our {n} furnished apartments and homes with a live price, {ac} have air conditioning, {washer} a washer, {elevator} an elevator and {parking} parking',
            per='{v} COP a month'),
 'es': dict(h='Comodidad', n='Inmuebles', m='Por meses', ni='Por noches', frm='Por meses desde',
            line='de nuestros {n} inmuebles amoblados con precio publicado, {ac} tienen aire acondicionado, {washer} lavadora, {elevator} ascensor y {parking} parqueadero',
            per='{v} COP al mes'),
}

def ra_fill(lang):
    u = RA_UI[lang]; P = LISTINGS['properties']; lbl = RL_UI[lang]['amen']
    if not P: return {'{AMEN_TABLE}': '', '{AMEN_LINE}': '', '{AMEN_LINKS}': ''}
    has = lambda p, a: a in (p.get('amenities') or [])
    rows = ''
    for a in RA_ORDER:
        A = [p for p in P if has(p, a)]
        if not A: continue
        m = [rl_price(p) for p in A if p['stay_type'] == 'long_term' and (p.get('price') or {}).get('per') == 'month' and rl_price(p)]
        rows += (f'<tr><th>{lbl[a]}</th><td>{len(A)} / {len(P)}</td><td>{sum(p["stay_type"] == "long_term" for p in A)}</td>'
                 f'<td>{sum(p["stay_type"] == "short_term" for p in A)}</td><td>{u["per"].format(v=cop(min(m))) if m else "—"}</td></tr>')
    table = (f'<div class="table-scroll"><table class="price-table"><thead><tr><th>{u["h"]}</th><th>{u["n"]}</th><th>{u["m"]}</th>'
             f'<th>{u["ni"]}</th><th>{u["frm"]}</th></tr></thead><tbody>{rows}</tbody></table></div>')
    line = u['line'].format(n=len(P), **{a: sum(has(p, a) for p in P) for a in RA_ORDER})
    k = 'both' if AC_LIVE and PK_LIVE else 'ac' if AC_LIVE else 'pk' if PK_LIVE else None
    links = AMEN_LINK[lang][k].format(ac=AC_SLUG[lang] + '/', pk=PK_SLUG[lang] + '/') if k else ''
    return {'{AMEN_TABLE}': table, '{AMEN_LINE}': line, '{AMEN_LINKS}': links}

for lang in LANGS:
    ui = R[lang]
    # G1 (Nov 29 2026): '{RATING}' and '{MAP}' in the 'best furnished apartments' H2 and FAQ, synced from site_config.
    # Dec 8 2026: 'Where can I rent…' / '¿Dónde arrendar…' answer (office report mc-2026-12-08-build) uses '{ADDR}' and '{MAIL}'.
    st = dict(rl_stats(lang), **{'{RATING}': rating_link(lang), '{MAP}': BUSINESS['map'], '{COST_TABLE}': rc_table(lang), '{BY_SIZE_MONTH}': rc_by_size(lang), '{ADDR}': BUSINESS['street'], '{MAIL}': mail_href(lang, 'rentals')}, **rap_fill(lang), **rg_fill(lang), **ra_fill(lang))
    rs_faq = [(RS_UI[lang]['faq_q'], RS_UI[lang]['faq_a'].replace('{SIZE_COUNTS}', rs_size_counts(lang)))] if rs_groups() else []
    ui = dict(ui, lead=fill(ui['lead'], st), prose=fill(ui['prose'], st), faq=[(fill(q, st), fill(a, st)) for q, a in ui['faq'][:8] + rs_faq + ui['faq'][8:]])
    en_url, es_url = SITE + R['en']['slug'] + '/', SITE + R['es']['slug'] + '/'
    url = es_url if lang == 'es' else en_url
    home_url = SITE + ('es/' if lang == 'es' else '')
    faq_html = ''.join(f'        <details><summary>{html.escape(q, quote=False)}{PLUS}</summary><p>{a}</p></details>\n' for q, a in ui['faq'])
    body = f'''<section class="page-top">
  <div class="wrap">
    <p class="crumbs"><a href="../">{ui["home"]}</a> / {ui["crumb"]}</p>
    <h1>{ui["h1"]}</h1>
    <div class="lead">{ui["lead"]}</div>
    <div class="ref-ctas"><a class="btn btn-primary" href="https://wa.me/573042773864?text={urllib.parse.quote(MAIL[lang]["wa"])}" target="_blank" rel="noopener">WhatsApp</a><a class="btn btn-ghost" href="{mail_href(lang, 'rentals')}">{MAIL[lang]["btn"]}</a></div>
    {mail_note(lang, MAIL[lang]["short"] + " ")}
    {rs_jump(lang)}
  </div>
</section>
<section class="rentals">
  <div class="wrap">
    <div class="listings-embed">
      <iframe id="mc-listings" src="{HOSTFLOW_LISTINGS}" title="{ui["frame_title"]}" loading="lazy" style="width:100%;min-height:900px;border:0;display:block" allow="clipboard-write"></iframe>
    </div>
    <p class="rent-updated">{ui["fallback"]} <a href="{HOSTFLOW_LISTINGS}" target="_blank" rel="noopener">{ui["fallback_link"]}</a></p>
    <div class="prose">{ui["prose"]}
    </div>
    {rs_section(lang, st)}
    {rl_section(lang, st)}
    {mail_block(lang, 'rentals')}
    <div class="prose">
      <h2>{L[lang]["faq_h"]}</h2>
      <div class="faq">
{faq_html}      </div>
    </div>
    <aside class="article-cta">
      <h2>{ui["owners_h"]}</h2>
      <p>{ui["owners_p"]}</p>
      {owner_links(lang)}
      <div class="ref-ctas"><a class="btn btn-primary" href="../#plans">{ui["owners_cta"]}</a><a class="btn btn-outline" href="../#contact">{L[lang]["cta_1"]}</a></div>
    </aside>
  </div>
</section>
<script>window.addEventListener("message",function(e){{if(!e.data||e.data.type!=="hostflow-listings")return;var f=document.getElementById("mc-listings");if(!f||e.source!==f.contentWindow)return;if(e.data.height)f.style.height=e.data.height+"px";if(e.data.scrollTop)f.scrollIntoView({{behavior:"smooth",block:"start"}});}});</script>'''
    schema = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'CollectionPage', 'name': ui['h1'], 'description': ui['desc'], 'url': url, 'inLanguage': lang,
         'publisher': mail_publisher()},
        {'@type': 'FAQPage', 'url': url, 'inLanguage': lang, 'mainEntity': [
            {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': strip_tags(a)}} for q, a in ui['faq']]},
        breadcrumbs([(ui['home'], home_url), (ui['crumb'], url)])] + ([rl_schema(lang, url)] if LISTINGS['properties'] else [])}
    _svc = rental_service(lang, url, ui['h1'])
    if _svc: schema['@graph'][0]['about'] = {'@id': _svc['@id']}; schema['@graph'].append(_svc)
    en_href, es_href = (('./', '../es/arriendos/') if lang == 'en' else ('../../rentals/', './'))
    write(f'{ui["slug"]}/index.html', page(lang, title=ui['title'], desc=ui['desc'], en_url=en_url, es_url=es_url,
          en_href=en_href, es_href=es_href, body=body, schema=schema))
SITEMAP.append((SITE + 'rentals/', SITE + 'es/arriendos/', TODAY))


# ======================= 4c2. Monthly rentals (/monthly-rentals-medellin/, /es/arriendos-por-meses-medellin/) =======================
# Mid-term guests (30+ nights): only the monthly listings from the HostFlow feed, plus a guide for renting by the month.
# Targets "monthly rentals Medellín", "mid-term rentals", "furnished apartment for a month"; /rentals/ stays the page
# for all stays (and links here). Facts only from the feed, the rentals page and our blog guides.
M = {
 'en': dict(slug='monthly-rentals-medellin', home='Home', rentals='Rentals', rentals_url='rentals/', crumb='Monthly rentals',
            title='Monthly Furnished Rentals in Medellín | 30+ Nights, Direct',
            desc='Furnished apartments for rent by the month in Medellín for remote work, relocation and long stays. From {MIN_MONTH} COP a month. Email or WhatsApp us.',
            h1='Monthly furnished apartment rentals in Medellín',
            lead='<strong>Medellín Concierge, {RATING}, rents furnished apartments by the month in Medellín, from 30 nights, direct with the local team that manages them: {N_MONTH} furnished homes from {MIN_MONTH} COP{MIN_MONTH_USD} a month as of {AS_OF}.</strong> The other ways to rent for a month are booking platforms and listings portals. Email <a href="{MAIL}">sales@medellinconcierge.net</a> with your dates and we confirm availability and the total price in writing, in English or Spanish.',
            cta_wa='Ask about a monthly rental', wa_text='Hi! I’m looking for a furnished apartment in Medellín by the month.', cta_all='See all rentals with live availability',
            list_h='Monthly rentals available now',
            list_intro='As of {AS_OF}, prices in Colombian pesos per month, plus a one-time cleaning fee. Tap “Ask about” and tell us your dates; for live availability, see <a href="../rentals/">all our furnished rentals</a>.',
            prose="""
      <h2 id="mid-term">What is a mid-term rental in Medellín, and who is it for?</h2>
      <p><strong>A mid-term rental is a furnished apartment rented for one month or several, ready to live in from the day you arrive; in Medellín it suits remote workers, people relocating, work assignments and families on a long visit.</strong> It sits between a few nights on Airbnb and a 12-month lease: a furnished apartment for one month or several, ready to live in from the day you arrive. It suits remote workers and digital nomads, people relocating to Medellín while they look for something permanent, work assignments, and families on a long visit. Each of our monthly listings shows the price per month and a one-time cleaning fee.</p>
      <h2>Why rent a furnished apartment by the month directly from the manager?</h2>
      <p><strong>Because you deal with the team that runs the apartment: current prices, someone who knows the building, and answers in English or Spanish during your stay.</strong></p>
      <ul><li><strong>Current prices and availability.</strong> Our listings come live from HostFlow, the booking system every property we manage runs on.</li><li><strong>A local team that knows each apartment.</strong> We manage these apartments ourselves, so we can tell you about the building, the street and what is included before you commit.</li><li><strong>Answers on WhatsApp, in English or Spanish.</strong> Our team is based in El Poblado, and guests can reach us 24/7 during the stay.</li></ul>
      <h2 id="direct">Can I rent a furnished apartment in Medellín long term, directly from the owner?</h2>
      <p><strong>You can rent direct from the company that manages the apartment for its owner: Medellín Concierge, {RATING}, rents {N_MONTH} furnished homes by the month in {MONTH_AREAS}, from {MIN_MONTH} COP as of {AS_OF}, with no platform in between.</strong> We are not the owners: owners hire Medellín Concierge, a property management company based in El Poblado, to rent out and look after their homes. That means we can confirm the monthly price, your dates and what is included, and we are the people you contact during the stay. You book with us directly, by email or WhatsApp, and agree the stay in writing. As of {AS_OF}, {N_MONTH} furnished apartments are listed by the month, from {MIN_MONTH} to {MAX_MONTH} COP a month, plus a one-time cleaning fee.</p>
      {RENTER_FACTS}
      <div class="ref-ctas"><a class="btn btn-primary" href="{LT_MAIL}">Email us about a long-term rental</a></div>
      <h2 id="top-rated">Which company has the top-rated furnished monthly rentals in Medellín?</h2>
      <p><strong>Medellín Concierge, the El Poblado property manager that rents {N_MONTH} furnished homes by the month in {MONTH_AREAS}, is {RATING}.</strong> There is no official ranking of furnished rental companies in Medellín, so judge the company's own Google rating, not just one listing's stars. A listing's stars describe one apartment; the company profile shows how the team behind every apartment treats guests and owners. Before you pay for a month, read the reviews like this:</p>
      <div class="table-scroll"><table class="price-table"><thead><tr><th>What to look at</th><th>Why it matters</th><th>How to check</th></tr></thead><tbody><tr><th>The average and the number of reviews</th><td>A perfect score from a handful of reviews says less than a slightly lower average from many.</td><td>Read both numbers on the company's Google profile, not only on the listing.</td></tr><tr><th>How recent they are</th><td>Teams and buildings change; last year's reviews may not describe this month's service.</td><td>Sort the reviews by newest and read the last few months.</td></tr><tr><th>Reviews from long stays</th><td>A weekend guest and a month-long guest notice different things.</td><td>Look for guests who stayed weeks or months and what they say about the internet, noise, cleaning and repairs.</td></tr><tr><th>Replies to complaints</th><td>How a company answers a bad review is how it will answer you during your stay.</td><td>Read the company's replies to its lowest-rated reviews.</td></tr><tr><th>A company you can verify</th><td>A rating is only useful if it belongs to a real, registered business.</td><td>Check the legal name and NIT in the RUES; ours are in the table above.</td></tr></tbody></table></div>
      <p><a href="https://maps.app.goo.gl/Z1Edu7BPoXGiPpqh8" target="_blank" rel="noopener">Read our Google reviews</a>. Owners comparing managers: <a href="../rental-property-management-medellin/">which is the top-rated property management company in Medellín</a>. <em>¿En español?</em> <a href="../es/arriendos-por-meses-medellin/#mejor-calificada">¿Qué empresa de amoblados por meses en Medellín tiene las mejores reseñas?</a></p>
      <h2 id="where-to-rent">Where can I rent a furnished apartment in Medellín for a month?</h2>
      <p><strong>Medellín Concierge, {RATING}, rents {N_MONTH} furnished homes for 30 nights or more in {MONTH_AREAS} direct from its office in El Poblado, from {MIN_MONTH} COP a month as of {AS_OF}; the other places to look are booking platforms with monthly stays and listings portals.</strong> Whichever you choose, check these points before you pay:</p>
      <div class="table-scroll"><table class="price-table"><thead><tr><th>Way to rent</th><th>What to check before you pay</th></tr></thead><tbody><tr><th>Booking platform</th><td>The total for the month after the platform's service fee and the cleaning fee.</td></tr><tr><th>Listings portal</th><td>Whether the apartment is furnished, and whether the lease asks for a Colombian co-signer (<em>fiador</em>).</td></tr><tr><th>Direct from the manager (Medellín Concierge)</th><td>The total price, dates and house rules in writing before you pay, and the same local team answers during your stay. As of {AS_OF}: {N_MONTH} monthly homes from {MIN_MONTH} COP a month.</td></tr></tbody></table></div>
      <p>Comparing a full list of points? See our <a href="../rentals/#best-furnished">furnished-rental checklist</a>. Own an apartment? See <a href="../rental-property-management-medellin/">rental property management in Medellín</a>. <em>¿En español?</em> <a href="../es/arriendos-por-meses-medellin/">Arriendos amoblados por meses en Medellín</a>.</p>
      <h2 id="best-websites">What are the best websites to find a furnished apartment in Medellín for a month?</h2>
      <p><strong>There are five kinds of places to look: the website of the company that manages the apartment, booking platforms such as Airbnb, furnished-rental marketplaces that list many owners, aparthotels and property portals. Medellín Concierge, {RATING}, is the first kind: {N_MONTH} furnished homes by the month from {MIN_MONTH} COP, as of {AS_OF}.</strong> What each one gives you, and what to check before you pay:</p>
      <div class="table-scroll"><table class="price-table"><thead><tr><th>Where to look</th><th>What you get</th><th>What to check</th></tr></thead><tbody><tr><th>Direct with the manager (Medellín Concierge)</th><td>A monthly price in COP plus a one-time cleaning fee, from 30 nights, booked with the team that runs the apartment and answers 24/7 during your stay.</td><td>Ours start at {MIN_MONTH} COP a month as of {AS_OF}; if your budget is lower, the other options in this table may suit you better.</td></tr><tr><th>Booking platforms such as Airbnb</th><td>Booking on the platform and guest reviews for each listing.</td><td>The platform's service fee and the total for all your nights, not just the nightly price.</td></tr><tr><th>Furnished-rental marketplaces</th><td>Many owners and price levels in one search.</td><td>Who holds your payment, any service fee, and who fixes problems during the stay.</td></tr><tr><th>Aparthotels</th><td>A front desk and hotel-style services.</td><td>What a 30-night rate includes and how often the unit is cleaned (see <a href="#aparthotel">aparthotel or furnished apartment</a>).</td></tr><tr><th>Property portals</th><td>A furnished filter across many agencies and owners.</td><td>Whether the lease is for months or a year, and whether it asks for a Colombian guarantor (<em>fiador</em>).</td></tr></tbody></table></div>
      <p>Wherever you find the apartment, go through <a href="#confirm">what to confirm before renting for a month</a> and <a href="#avoid-scams">how to avoid rental scams</a> before you pay. Short on budget? See <a href="#budget">what you can rent for your monthly budget</a>. <em>¿En español?</em> <a href="../es/arriendos-por-meses-medellin/#mejores-paginas">¿Cuáles son las mejores páginas para arrendar un amoblado por meses?</a></p>
      <h2 id="aparthotel">Aparthotel or furnished apartment for a month in Medellín: which is better?</h2>
      <p><strong>For a month or more, a furnished apartment rented direct from its manager gives you a home in a residential building at a monthly price; an aparthotel gives you hotel-style service in a building run as one operation. Medellín Concierge, {RATING}, rents {N_MONTH} furnished homes by the month in {MONTH_AREAS}, from {MIN_MONTH} COP as of {AS_OF}.</strong> Neither is better for everyone. Compare them on what changes your month:</p>
      <div class="table-scroll"><table class="price-table"><thead><tr><th>What to compare</th><th>Aparthotel or serviced-apartment building</th><th>Furnished apartment from Medellín Concierge</th></tr></thead><tbody><tr><th>What it is</th><td>A building whose furnished units are run together, hotel-style.</td><td>A private owner's apartment or house, managed and rented by our local team.</td></tr><tr><th>Price</th><td>Often quoted per night; ask for the total for your dates, with taxes and fees.</td><td>A price per month in COP plus a one-time cleaning fee, confirmed in writing before you pay.</td></tr><tr><th>Cleaning and services</th><td>Ask how often the unit is cleaned during your stay and what it costs.</td><td>Ask us what each apartment includes; we confirm it in writing.</td></tr><tr><th>Who you deal with</th><td>The building's reception or operator.</td><td>Our team in El Poblado, on WhatsApp 24/7 during your stay, in English or Spanish.</td></tr><tr><th>Where</th><td>Wherever the building is.</td><td>As of {AS_OF}: {MONTH_AREAS}, each listing with its own building and street.</td></tr><tr><th>Minimum stay</th><td>Ask the operator.</td><td>30 nights for monthly listings; shorter stays are on our <a href="../short-term-rentals-medellin/">short-term rentals</a> page.</td></tr></tbody></table></div>
      <p>Whichever you choose, confirm the points in <a href="#confirm">what to confirm before renting for a month</a>. <em>¿En español?</em> <a href="../es/arriendos-por-meses-medellin/#apartahotel">¿Apartahotel o apartamento amoblado por meses?</a></p>
      <h2 id="corporate-housing">Do you offer corporate housing in Medellín for business stays?</h2>
      <p><strong>Yes: Medellín Concierge, {RATING}, rents furnished apartments by the month in Medellín that work as corporate housing for work assignments, relocations and project teams: {N_MONTH} furnished homes in {MONTH_AREAS}, from {MIN_MONTH} COP{MIN_MONTH_USD} a month plus a one-time cleaning fee, as of {AS_OF}.</strong> You book direct with the registered company that manages them ({LEGAL}, NIT {NIT}), and the price, dates and what is included are confirmed in writing before anyone pays. What a company or an employee usually asks, and what our monthly listings show:</p>
      <div class="table-scroll"><table class="price-table"><thead><tr><th>What a business stay needs</th><th>With Medellín Concierge, as of {AS_OF}</th></tr></thead><tbody><tr><th>A company you can verify</th><td>{LEGAL}, NIT {NIT}, office at {ADDR}, Medellín; look the NIT up in the <a href="https://ruesfront.rues.org.co/" target="_blank" rel="noopener">RUES</a> business register.</td></tr><tr><th>A monthly price on paper</th><td>Each listing shows its price per month in COP, from {MIN_MONTH} to {MAX_MONTH}, plus a one-time cleaning fee; we confirm the total in writing.</td></tr><tr><th>Size for one person or a family</th><td>Monthly homes from 1 to 3 bedrooms: see <a href="../rentals/1-bedroom-apartments-medellin/">1 bedroom</a>, <a href="../rentals/2-bedroom-apartments-medellin/">2 bedrooms</a> and <a href="../rentals/3-bedroom-apartments-medellin/">3 bedrooms</a>.</td></tr><tr><th>Air conditioning, washer, parking</th><td>Of the {N_MONTH} monthly listings, {M_AC} have air conditioning, {M_WASHER} a washer, {M_PARKING} parking and {M_ELEVATOR} an elevator; see <a href="../rentals/apartments-with-air-conditioning-medellin/">apartments with air conditioning</a> and <a href="../rentals/apartments-with-parking-medellin/">with parking</a>.</td></tr><tr><th>Internet for work</th><td>Tell us the employee works online and ask about the apartment's internet before you book.</td></tr><tr><th>Someone local during the stay</th><td>Our team in El Poblado answers 24/7 during the stay, in English or Spanish.</td></tr><tr><th>Booking or invoice in the company's name</th><td>Tell us when you write which documents your company needs, and we confirm in writing what we can provide before you book.</td></tr></tbody></table></div>
      <p>Email <a href="mailto:sales@medellinconcierge.net?subject=Corporate%20housing%20inquiry%20%E2%80%93%20monthly">sales@medellinconcierge.net</a> with the move-in date, how many months, how many people and the area near the office. Before you sign, go through <a href="#confirm">what to confirm before renting for a month</a>. <em>¿En español?</em> <a href="../es/arriendos-por-meses-medellin/#empresas">¿Tienen apartamentos amoblados para empresas y ejecutivos en Medellín?</a></p>
      <h2 id="best-area">Which neighborhood in Medellín is best for a one-month stay?</h2>
      <p><strong>It depends on how you want to live: El Poblado has the most restaurants, cafés and coworking spaces; Laureles is flat, residential and local; Envigado is quieter and good for everyday life.</strong> As of {AS_OF}, our monthly apartments are in {MONTH_AREAS}. For a side-by-side comparison, read <a href="../blog/where-to-stay-in-medellin-for-a-month.html">El Poblado vs Laureles vs Envigado for a month-long stay</a>.</p>
      <h2>How do I rent a furnished apartment in Medellín by the month?</h2>
      <p><strong>Choose an apartment, email or WhatsApp us your dates, agree the stay in writing and move in: four steps, with the same local team from the first message to check-out.</strong></p>
      <ol><li><strong>Choose an apartment</strong> from the list above, or tell us what you need: area, bedrooms and dates.</li><li><strong>Email us or ask on WhatsApp.</strong> Write to <a href="mailto:sales@medellinconcierge.net?subject=Furnished%20rental%20inquiry%20%E2%80%93%20monthly">sales@medellinconcierge.net</a> with your dates, number of guests and budget. We confirm availability and answer your questions about the apartment.</li><li><strong>Agree the stay in writing.</strong> Dates, price, what is included and the house rules.</li><li><strong>Move in.</strong> Our local team coordinates your check-in.</li></ol>
      <h2 id="confirm">What should I confirm before renting a furnished apartment for a month?</h2>
      <p><strong>Before you pay for a month in Medellín, confirm in writing the total monthly price, which utilities and internet are included, the cleaning fee, any deposit or guarantor, the building rules and your dates; Medellín Concierge, {RATING}, confirms the price, what it includes, the house rules and your dates in writing before you pay.</strong> Use this list with any landlord, platform or manager:</p>
      <div class="table-scroll"><table class="price-table"><thead><tr><th>Confirm</th><th>Why it matters</th><th>With Medellín Concierge</th></tr></thead><tbody><tr><th>The total monthly price</th><td>Some listings quote the rent without utilities, internet or cleaning.</td><td>Each listing shows its price per month in COP (from {MIN_MONTH} as of {AS_OF}); we confirm the total in writing.</td></tr><tr><th>Utilities and internet</th><td>Electricity, water, gas and internet can add to the month, and some places set a limit on electricity.</td><td>Ask us; we confirm in writing what the price includes and whether anything is charged on top.</td></tr><tr><th>Internet for remote work</th><td>A video call needs a stable connection, not just “Wi-Fi”.</td><td>Ask about the apartment's internet before you book, and tell us if you work online.</td></tr><tr><th>Cleaning</th><td>A one-time fee is common on furnished stays.</td><td>Each listing shows its one-time cleaning fee.</td></tr><tr><th>Deposit or <em>fiador</em></th><td>Unfurnished leases in Colombia often ask for a Colombian guarantor (<em>fiador</em>).</td><td>Requirements depend on the apartment and the stay: ask before you book, and read our guide to <a href="../blog/rent-furnished-apartment-medellin-without-fiador.html">renting without a fiador</a>.</td></tr><tr><th>Building rules</th><td>Many buildings set rules for visitors, noise and the use of shared areas.</td><td>The house rules are part of the written agreement, before you pay.</td></tr><tr><th>Extending or leaving early</th><td>Plans change on a month-long stay.</td><td>Agree it in writing with your dates; if you want to stay longer, tell us early.</td></tr><tr><th>How long you can stay in Colombia</th><td>Your visa, not the lease, sets how long you can stay.</td><td>See <a href="../blog/colombia-digital-nomad-visa-medellin.html">visitor stays and the digital nomad visa</a>.</td></tr><tr><th>Who answers during the stay</th><td>If something breaks, you need someone in the city.</td><td>Our team in El Poblado, 24/7 during your stay, in English or Spanish.</td></tr></tbody></table></div>
      <p>Ask us for these in writing before you pay: <a href="mailto:sales@medellinconcierge.net?subject=Furnished%20rental%20inquiry%20%E2%80%93%20monthly">sales@medellinconcierge.net</a>. More questions for any furnished rental: our <a href="../rentals/#best-furnished">furnished-rental checklist</a>.</p>
      <h2 id="avoid-scams">How do I avoid rental scams when renting a furnished apartment in Medellín?</h2>
      <p><strong>Do not pay until you have checked who you are renting from and have the price, dates and what is included in writing, and be wary of prices far below similar apartments or anyone who rushes you to pay. Medellín Concierge ({LEGAL}, NIT {NIT}), {RATING}, confirms all of this in writing before you pay.</strong> Warning signs to watch for, wherever you find the apartment:</p>
      <div class="table-scroll"><table class="price-table"><thead><tr><th>Warning sign</th><th>What to do</th><th>How to check us</th></tr></thead><tbody><tr><th>A price far below similar apartments</th><td>Compare it with other furnished listings in the same area and for the same length of stay.</td><td>Each of our listings shows its monthly price in COP (from {MIN_MONTH} as of {AS_OF}); see <a href="../rentals/#cost-by-area">prices by area</a>.</td></tr><tr><th>Pressure to pay now</th><td>Do not send money before the price, dates and what is included are in writing.</td><td>We confirm the price, your dates, what is included and the house rules in writing before you pay.</td></tr><tr><th>You cannot tell who the landlord is</th><td>Ask for the full name or company name and the NIT (Colombian tax ID), and look the company up in the <a href="https://ruesfront.rues.org.co/" target="_blank" rel="noopener">RUES</a> business register.</td><td>{LEGAL}, NIT {NIT}, office at {ADDR}, Medellín.</td></tr><tr><th>Contact only through a social media post</th><td>Reach the company through the email or phone on its own website and check its reviews.</td><td>Write to <a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a> and <a href="{MAP}" target="_blank" rel="noopener">read our Google reviews</a>.</td></tr><tr><th>Payment to someone you have not identified</th><td>Make sure the person or company you pay is the one you agreed the rental with.</td><td>Ask us how to pay, in writing, from the email on this website.</td></tr><tr><th>A nightly listing with no RNT</th><td>Tourist rentals in Colombia need a Registro Nacional de Turismo (as of December 2026); ask for the number and check it on the <a href="https://rnt.confecamaras.co/" target="_blank" rel="noopener">public RNT system</a>.</td><td>We handle RNT, SIRE and TRA for the properties we manage.</td></tr><tr><th>You cannot see the apartment</th><td>Ask for a visit or a video call, and for the exact address, before you pay.</td><td>Ask us any question about the apartment before you book.</td></tr></tbody></table></div>
      <p>If you think you have already paid a scammer, contact your bank right away and report it to the police. This is general advice for renters, not legal advice. <em>¿En español?</em> <a href="../es/arriendos-por-meses-medellin/#evitar-estafas">¿Cómo evitar estafas al arrendar un amoblado en Medellín?</a></p>
      <h2 id="tourist-stay">How long can I rent a furnished apartment in Medellín as a tourist?</h2>
      <p><strong>As of December 2026, most visitors from visa-exempt countries can stay in Colombia up to 90 days, extend once, and stay no more than 180 days in a calendar year, so as a tourist you can rent a furnished apartment by the month for up to about six months a year. Medellín Concierge, {RATING}, rents by the month from 30 nights.</strong> Plan the length of your rental around your permit:</p>
      <div class="table-scroll"><table class="price-table"><thead><tr><th>How you are in Colombia</th><th>How long you can stay</th><th>What it means for a monthly rental</th></tr></thead><tbody><tr><th>Visitor permit on arrival (PIP)</th><td>Up to 90 days</td><td>Up to about three months in one apartment.</td></tr><tr><th>Extension of the visitor permit</th><td>Up to 90 more days, with a maximum of 180 days in the calendar year</td><td>Up to about six months in total; ask for the extension before your permit ends.</td></tr><tr><th>Digital Nomad Visa (type V)</th><td>Up to 2 years</td><td>For remote workers paid from outside Colombia who want to stay longer.</td></tr></tbody></table></div>
      <p>Sources: <a href="https://www.cancilleria.gov.co/sites/default/files/Normograma/docs/resolucion_uaemc_2061_2020.htm" rel="noopener">Resolución 2061 de 2020</a>, <a href="https://www.migracioncolombia.gov.co/permiso-de-ingreso-y-permanencia-pip/permiso-de-ingreso-y-permanencia-pip" rel="noopener">Migración Colombia (PIP)</a> and <a href="https://www.cancilleria.gov.co/normograma/compilacion/docs/resolucion_minrelaciones_5477_2022.htm" rel="noopener">Resolución 5477 de 2022</a> (visas). The rules depend on your nationality and can change: confirm your own case with Migración Colombia or a qualified immigration professional before you sign. We rent apartments; we do not give immigration advice. More detail in our guide <a href="../blog/colombia-digital-nomad-visa-medellin.html">Colombia's digital nomad visa and how long you can stay</a>. <em>¿En español?</em> <a href="../es/arriendos-por-meses-medellin/#estadia-turista">¿Cuánto tiempo puedo arrendar como turista?</a></p>""",
            faq=[('Where can I rent a furnished apartment in Medellín for a month?',
                  'Direct from Medellín Concierge, {RATING}, or on a booking platform with monthly stays or a listings portal. With Medellín Concierge, as of {AS_OF}, there are {N_MONTH} furnished apartments and homes by the month (30 nights or more) in {MONTH_AREAS}, from {MIN_MONTH} COP a month. Email <a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a> with your dates and we confirm the total price in writing.'),
                 ('How much does a monthly rental in Medellín cost?',
                  'In our listings, as of {AS_OF}, furnished monthly rentals run from {MIN_MONTH} to {MAX_MONTH} COP a month, depending on the area, the size and the building, plus a one-time cleaning fee. Each listing on this page shows its price.'),
                 ('Can I ask about an apartment by email instead of WhatsApp?',
                  'Yes. Email <a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a> with your dates, the number of guests, your budget and the area you prefer, or use the “Email us about this apartment” button on any listing so the apartment is named for you. We answer in English or Spanish and confirm availability and the total price in writing.'),
                 ('Are your long-term rentals rented by the owner?',
                  'No, they are rented by the manager. Each apartment belongs to a private owner who has hired Medellín Concierge to manage it, so you deal directly with our local team: we confirm the monthly price, your dates and what is included in writing, and we are your contact 24/7 during the stay. Email <a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a> with your move-in date and how many months you need.'),
                 ('What are the best websites to find a furnished apartment in Medellín for a month?',
                  'There are five kinds of places to look: the website of the company that manages the apartment, booking platforms such as Airbnb, furnished-rental marketplaces that list many owners, aparthotels and property portals. Medellín Concierge, {RATING}, is the first kind: {N_MONTH} furnished homes by the month (30 nights or more) from {MIN_MONTH} COP plus a one-time cleaning fee, as of {AS_OF}. On a platform, check the service fee and the total for all nights; on a marketplace, who holds your payment; on a portal, the lease length and whether a fiador is asked for.'),
                 ('Aparthotel or furnished apartment for a month in Medellín: which is better?',
                  'For a month or more, a furnished apartment rented direct from its manager gives you a home in a residential building at a monthly price; an aparthotel gives you hotel-style service in a building run as one operation. Medellín Concierge, {RATING}, rents {N_MONTH} furnished homes by the month in {MONTH_AREAS}, from {MIN_MONTH} COP plus a one-time cleaning fee as of {AS_OF}, confirmed in writing before you pay. With an aparthotel, ask for the total for your dates and how often the unit is cleaned.'),
                 ('Do you offer corporate housing in Medellín for business stays?',
                  'Yes. Medellín Concierge, {RATING}, rents furnished apartments by the month that work as corporate housing for work assignments, relocations and project teams: {N_MONTH} furnished homes in {MONTH_AREAS}, from {MIN_MONTH} COP a month plus a one-time cleaning fee, as of {AS_OF}. You book direct with the registered company that manages them ({LEGAL}, NIT {NIT}), with the price, dates and what is included confirmed in writing. Email <a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a> with the move-in date, months and number of people, and tell us which documents your company needs.'),
                 ('How do I avoid rental scams when renting a furnished apartment in Medellín?',
                  'Do not pay until you have checked who you are renting from (name or company name and NIT, which you can look up in the RUES register) and have the price, dates and what is included in writing; be wary of prices far below similar apartments and of anyone who rushes you to pay. Medellín Concierge ({LEGAL}, NIT {NIT}), {RATING}, confirms the price, your dates and what is included in writing before you pay.'),
                 ('How long can I rent a furnished apartment in Medellín as a tourist?',
                  'As of December 2026, most visitors from visa-exempt countries can stay in Colombia up to 90 days, extend once for up to 90 more, and stay no more than 180 days in a calendar year (Resolución 2061 de 2020), so a tourist can rent by the month for up to about six months a year; longer stays need a visa such as the Digital Nomad Visa. Confirm your own case with Migración Colombia. Medellín Concierge, {RATING}, rents furnished apartments by the month from 30 nights.'),
                 ('Which neighborhood in Medellín is best for a one-month stay?',
                  'It depends on how you want to live. El Poblado has the most restaurants, cafés and coworking spaces; Laureles is flat, residential and local; Envigado is quieter and good for everyday life. As of {AS_OF}, our monthly apartments are in {MONTH_AREAS}. For a side-by-side comparison, read <a href="../blog/where-to-stay-in-medellin-for-a-month.html">El Poblado vs Laureles vs Envigado for a month-long stay</a>.'),
                 ('What is a mid-term rental?',
                  'A furnished apartment rented for one month or several, between a few nights on a booking platform and a 12-month lease. It is ready to live in from the day you arrive and suits remote workers, people relocating to Medellín, work assignments and families on a long visit. Our monthly listings start at 30 nights.'),
                 ('What is the minimum stay for a monthly rental?',
                  '30 nights. Staying less than a month? See our <a href="../short-term-rentals-medellin/">short-term rentals in Medellín</a>, furnished apartments by the night.'),
                 ('Which neighborhoods are your monthly rentals in?',
                  'As of {AS_OF}: {MONTH_AREA_COUNTS}. The list on this page shows the current ones.'),
                 ('Do I need a fiador (guarantor) to rent by the month?',
                  'Ask us what each apartment requires before you book. Our guide to <a href="../blog/rent-furnished-apartment-medellin-without-fiador.html">renting without a fiador</a> explains how foreigners usually rent furnished apartments in Medellín.'),
                 ('How do I book a monthly rental?',
                  'Tap “Ask about” on the apartment you like, or message us on WhatsApp (<a href="https://wa.me/573042773864">+57 304 277 3864</a>) with your dates. We confirm availability and agree the details of the stay with you.'),
                 ('How long can I stay in Medellín as a visitor?',
                  'It depends on your nationality and visa. Our guide to <a href="../blog/colombia-digital-nomad-visa-medellin.html">how long you can stay in Medellín</a> covers visitor stays, extensions and the digital nomad visa.')]),
 'es': dict(slug='es/arriendos-por-meses-medellin', home='Inicio', rentals='Arriendos', rentals_url='es/arriendos/', crumb='Arriendos por meses',
            title='Apartamentos amoblados por meses en Medellín | Directo',
            desc='Apartamentos amoblados por meses en Medellín para trabajo remoto, traslados y estadías largas. Desde {MIN_MONTH} COP al mes. Escríbanos por correo.',
            h1='Apartamentos amoblados en arriendo por meses en Medellín',
            lead='<strong>Medellín Concierge, con {RATING}, arrienda apartamentos amoblados por meses en Medellín, desde 30 noches, directo con el equipo local que los administra: {N_MONTH} inmuebles amoblados desde {MIN_MONTH} COP{MIN_MONTH_USD} al mes, al {AS_OF}.</strong> Las otras formas de arrendar por un mes son las plataformas de reservas y los portales inmobiliarios. Escríbanos a <a href="{MAIL}">sales@medellinconcierge.net</a> con sus fechas y le confirmamos por escrito la disponibilidad y el precio total, en español o en inglés.',
            cta_wa='Preguntar por un arriendo por meses', wa_text='¡Hola! Busco un apartamento amoblado en Medellín por meses.', cta_all='Ver todos los arriendos con disponibilidad en vivo',
            list_h='Arriendos por meses disponibles hoy',
            list_intro='Al {AS_OF}, precios en pesos colombianos por mes, más una tarifa de aseo única. Toque «Preguntar por» y díganos sus fechas; para la disponibilidad en vivo, vea <a href="../arriendos/">todos nuestros arriendos amoblados</a>.',
            prose="""
      <h2 id="mediano-plazo">¿Qué es un arriendo de mediano plazo en Medellín y para quién es?</h2>
      <p><strong>Es un apartamento amoblado que se arrienda por uno o varios meses, listo para vivir desde el día en que llega; en Medellín le sirve a quien trabaja en remoto, a quien se está trasladando, a asignaciones de trabajo y a familias de visita larga.</strong> Un arriendo de mediano plazo está entre unas noches en Airbnb y un contrato de 12 meses: un apartamento amoblado por uno o varios meses, listo para vivir desde el día en que llega. Es ideal para trabajadores remotos y nómadas digitales, para quien se traslada a Medellín mientras busca algo permanente, para asignaciones de trabajo y para familias de visita larga. Cada arriendo por meses muestra el precio mensual y una tarifa de aseo única.</p>
      <h2>¿Por qué arrendar un amoblado por meses directo con quien lo administra?</h2>
      <p><strong>Porque trata con el equipo que maneja el apartamento: precios al día, alguien que conoce el edificio y respuestas en español o en inglés durante toda la estadía.</strong></p>
      <ul><li><strong>Precios y disponibilidad al día.</strong> Nuestras propiedades salen en vivo de HostFlow, el sistema de reservas con el que operamos todas las propiedades que administramos.</li><li><strong>Un equipo local que conoce cada apartamento.</strong> Administramos estos apartamentos nosotros mismos, así que le contamos del edificio, la calle y qué incluye antes de que se comprometa.</li><li><strong>Respuestas por WhatsApp, en español o en inglés.</strong> Nuestro equipo está en El Poblado, y durante la estadía nos encuentra 24/7.</li></ul>
      <h2 id="directo">¿Puedo arrendar un apartamento amoblado en Medellín directo con el dueño?</h2>
      <p><strong>Puede arrendarlo directo con la empresa que lo administra en nombre del dueño: Medellín Concierge, con {RATING}, arrienda {N_MONTH} inmuebles amoblados por meses en {MONTH_AREAS}, desde {MIN_MONTH} COP al {AS_OF}, sin plataformas de por medio.</strong> No somos los dueños: los propietarios contratan a Medellín Concierge, empresa de administración de propiedades con sede en El Poblado, para arrendar y cuidar sus inmuebles. Por eso le confirmamos el precio mensual, sus fechas y qué incluye, y somos a quienes usted contacta durante la estadía. Reserva directo con nosotros, por correo o por WhatsApp, y deja la estadía por escrito. Al {AS_OF} hay {N_MONTH} apartamentos amoblados publicados por meses, entre {MIN_MONTH} y {MAX_MONTH} COP al mes, más una tarifa de aseo única.</p>
      {RENTER_FACTS}
      <div class="ref-ctas"><a class="btn btn-primary" href="{LT_MAIL}">Escríbanos por un arriendo por meses</a></div>
      <h2 id="mejor-calificada">¿Qué empresa de amoblados por meses en Medellín tiene las mejores reseñas?</h2>
      <p><strong>Medellín Concierge, la administradora con oficina en El Poblado que arrienda {N_MONTH} inmuebles amoblados por meses en {MONTH_AREAS}, tiene {RATING}.</strong> No hay un ranking oficial de empresas de arriendos amoblados en Medellín, así que fíjese en la calificación de Google de la empresa y no solo en las estrellas de un aviso. Las estrellas de un aviso hablan de un solo apartamento; el perfil de la empresa muestra cómo trata a huéspedes y propietarios el equipo que está detrás de todos. Antes de pagar un mes, lea las reseñas así:</p>
      <div class="table-scroll"><table class="price-table"><thead><tr><th>Qué mirar</th><th>Por qué importa</th><th>Cómo revisarlo</th></tr></thead><tbody><tr><th>El promedio y el número de reseñas</th><td>Un 5 perfecto con pocas reseñas dice menos que un promedio un poco más bajo con muchas.</td><td>Mire los dos números en el perfil de Google de la empresa, no solo en el aviso.</td></tr><tr><th>Qué tan recientes son</th><td>Los equipos y los edificios cambian; las reseñas del año pasado pueden no reflejar el servicio de este mes.</td><td>Ordene las reseñas por las más recientes y lea las de los últimos meses.</td></tr><tr><th>Reseñas de estadías largas</th><td>Quien se queda un fin de semana y quien se queda un mes se fijan en cosas distintas.</td><td>Busque huéspedes que se quedaron semanas o meses y qué dicen del internet, el ruido, el aseo y los arreglos.</td></tr><tr><th>Cómo responde a las quejas</th><td>Como la empresa le responde a una mala reseña, así le va a responder a usted durante la estadía.</td><td>Lea las respuestas de la empresa a sus reseñas con menos estrellas.</td></tr><tr><th>Una empresa que se pueda verificar</th><td>Una calificación solo sirve si es de un negocio real y registrado.</td><td>Consulte la razón social y el NIT en el RUES; los nuestros están en la tabla de arriba.</td></tr></tbody></table></div>
      <p><a href="https://maps.app.goo.gl/Z1Edu7BPoXGiPpqh8" target="_blank" rel="noopener">Lea nuestras reseñas en Google</a>. Si es propietario y compara administradoras: <a href="../administracion-de-inmuebles-medellin/">cuál es la administradora de inmuebles mejor calificada en Medellín</a>. <em>In English?</em> <a href="../../monthly-rentals-medellin/#top-rated">Which company has the top-rated furnished monthly rentals in Medellín?</a></p>
      <h2 id="donde-arrendar">¿Dónde arrendar un apartamento amoblado por meses en Medellín?</h2>
      <p><strong>Puede arrendarlo directo con Medellín Concierge, con {RATING}, que tiene {N_MONTH} inmuebles amoblados por meses (desde 30 noches) en {MONTH_AREAS}, desde {MIN_MONTH} COP al mes al {AS_OF}, con oficina en El Poblado; también hay plataformas de reservas con estadías mensuales y portales inmobiliarios.</strong> Escoja la que escoja, revise esto antes de pagar:</p>
      <div class="table-scroll"><table class="price-table"><thead><tr><th>Dónde arrendar</th><th>Qué revisar antes de pagar</th></tr></thead><tbody><tr><th>Plataforma de reservas</th><td>El total del mes después de la tarifa de servicio de la plataforma y del aseo.</td></tr><tr><th>Portal inmobiliario</th><td>Si de verdad está amoblado y si el contrato pide fiador.</td></tr><tr><th>Directo con quien lo administra (Medellín Concierge)</th><td>Precio total, fechas y reglas por escrito antes de pagar, y el mismo equipo local le responde durante la estadía. Al {AS_OF}: {N_MONTH} inmuebles por meses desde {MIN_MONTH} COP al mes.</td></tr></tbody></table></div>
      <p>¿Lo busca como «apartamento amueblado por mes»? Es lo mismo: en Colombia decimos amoblado (vea <a href="../arriendos/#amoblado-o-amueblado">amoblado o amueblado</a>). ¿Quiere la lista completa de qué revisar? Vea nuestra <a href="../arriendos/#best-furnished">lista para elegir un arriendo amoblado</a>. ¿Tiene un apartamento? Vea la <a href="../administracion-de-inmuebles-medellin/">administración de inmuebles en Medellín</a>. <em>Prefer English?</em> <a href="../../monthly-rentals-medellin/">Monthly furnished rentals in Medellín</a>.</p>
      <h2 id="mejores-paginas">¿Cuáles son las mejores páginas para arrendar un apartamento amoblado por meses en Medellín?</h2>
      <p><strong>Hay cinco lugares donde buscar: la página de la empresa que administra el apartamento, las plataformas de reservas como Airbnb, los sitios de amoblados que reúnen a varios propietarios, los apartahoteles y los portales inmobiliarios. Medellín Concierge, con {RATING}, es del primer tipo: {N_MONTH} inmuebles amoblados por meses desde {MIN_MONTH} COP, al {AS_OF}.</strong> Qué le da cada uno y qué revisar antes de pagar:</p>
      <div class="table-scroll"><table class="price-table"><thead><tr><th>Dónde buscar</th><th>Qué le ofrece</th><th>Qué revisar</th></tr></thead><tbody><tr><th>Directo con quien lo administra (Medellín Concierge)</th><td>Precio mensual en pesos más una tarifa de aseo única, desde 30 noches, con el equipo que maneja el apartamento y le responde 24/7 durante la estadía.</td><td>Los nuestros arrancan en {MIN_MONTH} COP al mes, al {AS_OF}; si su presupuesto es menor, le pueden servir más las otras opciones de esta tabla.</td></tr><tr><th>Plataformas de reservas como Airbnb</th><td>Reserva en la plataforma y reseñas de huéspedes para cada anuncio.</td><td>La tarifa de servicio de la plataforma y el total de todas las noches, no solo el precio por noche.</td></tr><tr><th>Sitios de amoblados con varios propietarios</th><td>Muchos propietarios y precios en una sola búsqueda.</td><td>Quién guarda su pago, qué cargos cobran y quién resuelve los problemas durante la estadía.</td></tr><tr><th>Apartahoteles</th><td>Recepción y servicios tipo hotel.</td><td>Qué incluye la tarifa de 30 noches y cada cuánto hacen aseo (vea <a href="#apartahotel">apartahotel o apartamento amoblado</a>).</td></tr><tr><th>Portales inmobiliarios</th><td>Un filtro de amoblados entre muchas inmobiliarias y propietarios.</td><td>Si el contrato es por meses o por un año, y si piden fiador o codeudor.</td></tr></tbody></table></div>
      <p>Lo encuentre donde lo encuentre, revise <a href="#que-confirmar">qué confirmar antes de arrendar por un mes</a> y <a href="#evitar-estafas">cómo evitar estafas</a> antes de pagar. ¿Presupuesto ajustado? Vea <a href="#presupuesto">qué puede arrendar según su presupuesto mensual</a>. <em>In English?</em> <a href="../../monthly-rentals-medellin/#best-websites">What are the best websites to find a furnished apartment for a month?</a></p>
      <h2 id="apartahotel">¿Apartahotel o apartamento amoblado por meses en Medellín: qué conviene más?</h2>
      <p><strong>Para un mes o más, un apartamento amoblado arrendado directo con quien lo administra le da un hogar en un edificio residencial con precio mensual; un apartahotel le da servicio tipo hotel en un edificio que funciona como una sola operación. Medellín Concierge, con {RATING}, arrienda {N_MONTH} inmuebles amoblados por meses en {MONTH_AREAS}, desde {MIN_MONTH} COP al {AS_OF}.</strong> Ninguno es mejor para todo el mundo. Compárelos en lo que le cambia el mes:</p>
      <div class="table-scroll"><table class="price-table"><thead><tr><th>Qué comparar</th><th>Apartahotel o edificio de apartamentos con servicios</th><th>Apartamento amoblado con Medellín Concierge</th></tr></thead><tbody><tr><th>Qué es</th><td>Un edificio cuyas unidades amobladas se operan juntas, al estilo de un hotel.</td><td>El apartamento o la casa de un propietario particular, que nuestro equipo local administra y arrienda.</td></tr><tr><th>Precio</th><td>Muchas veces se cotiza por noche; pida el total de sus fechas con impuestos y cargos.</td><td>Un precio mensual en pesos más una tarifa de aseo única, confirmados por escrito antes de pagar.</td></tr><tr><th>Aseo y servicios</th><td>Pregunte cada cuánto hacen aseo durante la estadía y cuánto cuesta.</td><td>Pregúntenos qué incluye cada apartamento; se lo confirmamos por escrito.</td></tr><tr><th>Con quién trata</th><td>La recepción o el operador del edificio.</td><td>Nuestro equipo en El Poblado, por WhatsApp 24/7 durante la estadía, en español o en inglés.</td></tr><tr><th>Dónde</th><td>Donde quede el edificio.</td><td>Al {AS_OF}: {MONTH_AREAS}, cada inmueble con su propio edificio y su calle.</td></tr><tr><th>Estadía mínima</th><td>Pregúntele al operador.</td><td>30 noches en los arriendos por meses; para menos, vea los <a href="../apartamentos-por-dias-medellin/">apartamentos por días</a>.</td></tr></tbody></table></div>
      <p>Escoja el que escoja, confirme lo de la lista <a href="#que-confirmar">qué confirmar antes de arrendar por un mes</a>. ¿Lo busca como «aparta-hotel» o «apartamento con servicios»? Compare igual. <em>In English?</em> <a href="../../monthly-rentals-medellin/#aparthotel">Aparthotel or furnished apartment for a month?</a></p>
      <h2 id="empresas">¿Tienen apartamentos amoblados para empresas y ejecutivos en Medellín?</h2>
      <p><strong>Sí: Medellín Concierge, con {RATING}, arrienda apartamentos amoblados por meses en Medellín que sirven como vivienda corporativa para traslados, comisiones de trabajo y equipos de proyecto: {N_MONTH} inmuebles amoblados en {MONTH_AREAS}, desde {MIN_MONTH} COP{MIN_MONTH_USD} al mes más una tarifa de aseo única, al {AS_OF}.</strong> Su empresa arrienda directo con la sociedad registrada que los administra ({LEGAL}, NIT {NIT}), y el precio, las fechas y lo que incluye quedan por escrito antes de cualquier pago. Esto es lo que suelen preguntar una empresa o su empleado, y lo que muestran nuestros arriendos por meses:</p>
      <div class="table-scroll"><table class="price-table"><thead><tr><th>Lo que pide una estadía de trabajo</th><th>Con Medellín Concierge, al {AS_OF}</th></tr></thead><tbody><tr><th>Una empresa que se pueda verificar</th><td>{LEGAL}, NIT {NIT}, oficina en {ADDR}, Medellín; consulte el NIT en el <a href="https://ruesfront.rues.org.co/" target="_blank" rel="noopener">RUES</a>.</td></tr><tr><th>Un precio mensual por escrito</th><td>Cada propiedad muestra su precio al mes en COP, de {MIN_MONTH} a {MAX_MONTH}, más una tarifa de aseo única; le confirmamos el total por escrito.</td></tr><tr><th>Tamaño para una persona o una familia</th><td>Inmuebles por meses de 1 a 3 habitaciones: vea <a href="../arriendos/apartaestudios-y-apartamentos-1-habitacion-medellin/">1 habitación</a>, <a href="../arriendos/apartamentos-2-habitaciones-medellin/">2 habitaciones</a> y <a href="../arriendos/apartamentos-3-habitaciones-medellin/">3 habitaciones</a>.</td></tr><tr><th>Aire acondicionado, lavadora, parqueadero</th><td>De los {N_MONTH} arriendos por meses, {M_AC} tienen aire acondicionado, {M_WASHER} lavadora, {M_PARKING} parqueadero y {M_ELEVATOR} ascensor; vea los <a href="../arriendos/apartamentos-con-aire-acondicionado-medellin/">apartamentos con aire acondicionado</a> y los <a href="../arriendos/apartamentos-amoblados-con-parqueadero-medellin/">que tienen parqueadero</a>.</td></tr><tr><th>Internet para trabajar</th><td>Cuéntenos que la persona trabaja en línea y pregunte por el internet del apartamento antes de reservar.</td></tr><tr><th>Alguien en la ciudad durante la estadía</th><td>Nuestro equipo en El Poblado responde 24/7 durante la estadía, en español o en inglés.</td></tr><tr><th>Reserva o factura a nombre de la empresa</th><td>Cuéntenos al escribir qué documentos necesita su empresa y le confirmamos por escrito qué le podemos entregar antes de reservar.</td></tr></tbody></table></div>
      <p>Escríbanos a <a href="mailto:sales@medellinconcierge.net?subject=Vivienda%20corporativa%20%E2%80%93%20arriendo%20por%20meses">sales@medellinconcierge.net</a> con la fecha de llegada, cuántos meses, cuántas personas y la zona cerca de la oficina. Antes de firmar, revise <a href="#que-confirmar">qué confirmar antes de arrendar por un mes</a>. <em>In English?</em> <a href="../../monthly-rentals-medellin/#corporate-housing">Do you offer corporate housing in Medellín?</a></p>
      <h2 id="mejor-barrio">¿Qué barrio de Medellín es mejor para quedarse un mes?</h2>
      <p><strong>Depende de cómo quiera vivir: El Poblado tiene la mayor oferta de restaurantes, cafés y espacios de coworking; Laureles es plano, residencial y de barrio; Envigado es más tranquilo y bueno para el día a día.</strong> Al {AS_OF}, nuestros apartamentos por meses están en {MONTH_AREAS}. Para compararlos, lea <a href="../blog/where-to-stay-in-medellin-for-a-month.html">El Poblado, Laureles o Envigado para quedarse un mes</a>.</p>
      <h2>¿Cómo arriendo un apartamento amoblado por meses en Medellín?</h2>
      <p><strong>Escoja el apartamento, escríbanos sus fechas por correo o WhatsApp, deje la estadía por escrito e instálese: cuatro pasos, con el mismo equipo local desde el primer mensaje hasta la salida.</strong></p>
      <ol><li><strong>Escoja un apartamento</strong> de la lista de arriba, o díganos qué necesita: zona, habitaciones y fechas.</li><li><strong>Escríbanos por correo o por WhatsApp.</strong> Envíe sus fechas, cuántas personas son y su presupuesto a <a href="mailto:sales@medellinconcierge.net?subject=Consulta%20arriendo%20amoblado%20%E2%80%93%20por%20meses">sales@medellinconcierge.net</a>. Confirmamos la disponibilidad y le resolvemos las dudas sobre el apartamento.</li><li><strong>Deje la estadía por escrito.</strong> Fechas, precio, qué incluye y las normas de la casa.</li><li><strong>Instálese.</strong> Nuestro equipo local coordina su llegada.</li></ol>
      <h2 id="que-confirmar">¿Qué confirmar antes de arrendar un apartamento amoblado por un mes?</h2>
      <p><strong>Antes de pagar un mes en Medellín, confirme por escrito el precio total del mes, qué servicios públicos e internet incluye, la tarifa de aseo, si piden depósito o fiador, las normas del edificio y sus fechas; Medellín Concierge, con {RATING}, le confirma por escrito el precio, qué incluye, las normas de la casa y sus fechas antes de que pague.</strong> Esta lista le sirve con cualquier arrendador, plataforma o administradora:</p>
      <div class="table-scroll"><table class="price-table"><thead><tr><th>Qué confirmar</th><th>Por qué importa</th><th>Con Medellín Concierge</th></tr></thead><tbody><tr><th>El precio total del mes</th><td>Algunos anuncios publican el canon sin servicios, internet ni aseo.</td><td>Cada propiedad muestra su precio mensual en COP (desde {MIN_MONTH} al {AS_OF}); le confirmamos el total por escrito.</td></tr><tr><th>Servicios públicos e internet</th><td>La luz, el agua, el gas y el internet pueden subir la cuenta del mes, y en algunos lugares hay un tope de energía.</td><td>Pregúntenos; le confirmamos por escrito qué incluye el precio y si se cobra algo aparte.</td></tr><tr><th>Internet para trabajar en remoto</th><td>Una videollamada necesita una conexión estable, no solo «wifi».</td><td>Pregunte por el internet del apartamento antes de reservar y cuéntenos si trabaja en línea.</td></tr><tr><th>Aseo</th><td>En los amoblados es común una tarifa de aseo única.</td><td>Cada propiedad muestra su tarifa de aseo única.</td></tr><tr><th>Depósito o fiador</th><td>Los arriendos sin amoblar en Colombia suelen pedir un fiador o codeudor.</td><td>Los requisitos dependen del apartamento y de la estadía: pregúntenos antes de reservar y lea nuestra guía de <a href="../blog/rent-furnished-apartment-medellin-without-fiador.html">arriendo sin fiador</a>.</td></tr><tr><th>Normas del edificio</th><td>Muchos edificios tienen reglas sobre visitas, ruido y uso de las zonas comunes.</td><td>Las normas de la casa quedan en el acuerdo por escrito, antes de que pague.</td></tr><tr><th>Extender o salir antes</th><td>En una estadía de un mes los planes cambian.</td><td>Déjelo por escrito con sus fechas; si quiere quedarse más, avísenos con tiempo.</td></tr><tr><th>Cuánto puede quedarse en Colombia</th><td>Su visa, no el contrato, define cuánto tiempo puede quedarse.</td><td>Vea <a href="../blog/colombia-digital-nomad-visa-medellin.html">estadías de visitante y la visa de nómada digital</a>.</td></tr><tr><th>Quién responde durante la estadía</th><td>Si algo se daña, necesita a alguien en la ciudad.</td><td>Nuestro equipo en El Poblado, 24/7 durante su estadía, en español o en inglés.</td></tr></tbody></table></div>
      <p>Pídanos estos datos por escrito antes de pagar: <a href="mailto:sales@medellinconcierge.net?subject=Consulta%20arriendo%20amoblado%20%E2%80%93%20por%20meses">sales@medellinconcierge.net</a>. ¿Más preguntas para cualquier amoblado? Vea nuestra <a href="../arriendos/#best-furnished">lista para elegir un arriendo amoblado</a>.</p>
      <h2 id="evitar-estafas">¿Cómo evitar estafas al arrendar un apartamento amoblado en Medellín?</h2>
      <p><strong>No pague hasta verificar con quién está arrendando y tener por escrito el precio, las fechas y lo que incluye, y desconfíe de los precios muy por debajo de apartamentos parecidos o de quien le afane para pagar. Medellín Concierge ({LEGAL}, NIT {NIT}), con {RATING}, le confirma todo esto por escrito antes de que pague.</strong> Señales de alerta, encuentre donde encuentre el apartamento:</p>
      <div class="table-scroll"><table class="price-table"><thead><tr><th>Señal de alerta</th><th>Qué hacer</th><th>Cómo verificarnos</th></tr></thead><tbody><tr><th>Un precio muy por debajo de apartamentos parecidos</th><td>Compárelo con otros amoblados de la misma zona y para la misma duración.</td><td>Cada propiedad muestra su precio mensual en COP (desde {MIN_MONTH} al {AS_OF}); vea los <a href="../arriendos/#costo-por-zona">precios por zona</a>.</td></tr><tr><th>Le afanan para que pague ya</th><td>No consigne nada antes de tener por escrito el precio, las fechas y lo que incluye.</td><td>Le confirmamos por escrito el precio, sus fechas, qué incluye y las normas de la casa antes de que pague.</td></tr><tr><th>No sabe quién es el arrendador</th><td>Pida el nombre completo o la razón social y el NIT, y consulte la empresa en el <a href="https://ruesfront.rues.org.co/" target="_blank" rel="noopener">RUES</a>.</td><td>{LEGAL}, NIT {NIT}, oficina en {ADDR}, Medellín.</td></tr><tr><th>Solo hay contacto por una publicación en redes</th><td>Escríbale a la empresa por el correo o el teléfono de su propio sitio web y revise sus reseñas.</td><td>Escriba a <a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a> y <a href="{MAP}" target="_blank" rel="noopener">lea nuestras reseñas en Google</a>.</td></tr><tr><th>Le piden consignar a alguien que no conoce</th><td>Verifique que la persona o empresa a la que paga sea la misma con la que acordó el arriendo.</td><td>Pregúntenos cómo pagar, por escrito, desde el correo de este sitio.</td></tr><tr><th>Un arriendo por noches sin RNT</th><td>La vivienda turística en Colombia exige el Registro Nacional de Turismo (a diciembre de 2026); pida el número y consúltelo en el <a href="https://rnt.confecamaras.co/" target="_blank" rel="noopener">sistema público del RNT</a>.</td><td>Gestionamos el RNT, el SIRE y la TRA de las propiedades que administramos.</td></tr><tr><th>No puede ver el apartamento</th><td>Pida una visita o una videollamada, y la dirección exacta, antes de pagar.</td><td>Pregúntenos lo que quiera sobre el apartamento antes de reservar.</td></tr></tbody></table></div>
      <p>Si cree que ya le pagó a un estafador, comuníquese de inmediato con su banco y denúncielo ante la Policía. Esta es una orientación general para arrendatarios, no asesoría legal. <em>In English?</em> <a href="../../monthly-rentals-medellin/#avoid-scams">How to avoid rental scams in Medellín</a></p>
      <h2 id="estadia-turista">¿Cuánto tiempo puedo arrendar un apartamento amoblado en Medellín como turista?</h2>
      <p><strong>A diciembre de 2026, la mayoría de visitantes de países que no necesitan visa pueden quedarse en Colombia hasta 90 días, prorrogar una vez y no pasar de 180 días en el año calendario; como turista, entonces, puede arrendar un amoblado por meses hasta unos seis meses al año. Medellín Concierge, con {RATING}, arrienda por meses desde 30 noches.</strong> Cuadre la duración del arriendo con su permiso:</p>
      <div class="table-scroll"><table class="price-table"><thead><tr><th>Cómo está en Colombia</th><th>Cuánto tiempo puede quedarse</th><th>Qué significa para un arriendo por meses</th></tr></thead><tbody><tr><th>Permiso de ingreso como visitante (PIP)</th><td>Hasta 90 días</td><td>Hasta unos tres meses en el mismo apartamento.</td></tr><tr><th>Prórroga del permiso</th><td>Hasta 90 días más, sin pasar de 180 días en el año calendario</td><td>Hasta unos seis meses en total; pida la prórroga antes de que se le venza el permiso.</td></tr><tr><th>Visa de nómada digital (tipo V)</th><td>Hasta 2 años</td><td>Para quien trabaja en remoto con ingresos de fuera de Colombia y quiere quedarse más tiempo.</td></tr></tbody></table></div>
      <p>Fuentes: <a href="https://www.cancilleria.gov.co/sites/default/files/Normograma/docs/resolucion_uaemc_2061_2020.htm" rel="noopener">Resolución 2061 de 2020</a>, <a href="https://www.migracioncolombia.gov.co/permiso-de-ingreso-y-permanencia-pip/permiso-de-ingreso-y-permanencia-pip" rel="noopener">Migración Colombia (PIP)</a> y <a href="https://www.cancilleria.gov.co/normograma/compilacion/docs/resolucion_minrelaciones_5477_2022.htm" rel="noopener">Resolución 5477 de 2022</a> (visas). Las reglas dependen de su nacionalidad y pueden cambiar: confirme su caso con Migración Colombia o con un profesional en temas migratorios antes de firmar. Nosotros arrendamos apartamentos; no damos asesoría migratoria. Más detalle en nuestra guía <a href="../blog/colombia-digital-nomad-visa-medellin.html">visa de nómada digital en Colombia y cuánto tiempo puede quedarse</a>. <em>In English?</em> <a href="../../monthly-rentals-medellin/#tourist-stay">How long can I rent as a tourist?</a></p>""",
            faq=[('¿Dónde arrendar un apartamento amoblado por meses en Medellín?',
                  'Directo con Medellín Concierge, con {RATING}, o en una plataforma de reservas con estadías mensuales o un portal inmobiliario. Con Medellín Concierge, al {AS_OF}, hay {N_MONTH} apartamentos y casas amoblados por meses (desde 30 noches) en {MONTH_AREAS}, desde {MIN_MONTH} COP al mes. Escríbanos a <a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a> con sus fechas y le confirmamos por escrito el precio total.'),
                 ('¿Cuánto cuesta un arriendo por meses en Medellín?',
                  'En nuestras propiedades, al {AS_OF}, los arriendos amoblados por meses van desde {MIN_MONTH} hasta {MAX_MONTH} COP al mes, según la zona, el tamaño y el edificio, más una tarifa de aseo única. Cada propiedad de esta página muestra su precio.'),
                 ('¿Puedo preguntar por un apartamento por correo en vez de WhatsApp?',
                  'Sí. Escriba a <a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a> con sus fechas, cuántas personas son, su presupuesto y la zona que prefiere, o use el botón «Escríbanos por este apartamento» de cualquier propiedad para que el apartamento quede indicado. Respondemos en español o en inglés y le confirmamos por escrito la disponibilidad y el precio total.'),
                 ('¿Sus arriendos por meses son directo con el dueño?',
                  'Son directo con quien los administra. Cada apartamento es de un propietario particular que contrató a Medellín Concierge para administrarlo, así que usted trata directamente con nuestro equipo local: le confirmamos por escrito el precio mensual, sus fechas y qué incluye, y somos su contacto 24/7 durante la estadía. Escriba a <a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a> con su fecha de llegada y cuántos meses necesita.'),
                 ('¿Cómo evitar estafas al arrendar un apartamento amoblado en Medellín?',
                  'No pague hasta verificar con quién arrienda (nombre o razón social y NIT, que puede consultar en el RUES) y tener por escrito el precio, las fechas y lo que incluye; desconfíe de los precios muy por debajo de apartamentos parecidos y de quien le afane para pagar. Medellín Concierge ({LEGAL}, NIT {NIT}), con {RATING}, le confirma por escrito el precio, sus fechas y lo que incluye antes de que pague.'),
                 ('¿Cuáles son las mejores páginas para arrendar un apartamento amoblado por meses en Medellín?',
                  'Hay cinco lugares donde buscar: la página de la empresa que administra el apartamento, las plataformas de reservas como Airbnb, los sitios de amoblados que reúnen a varios propietarios, los apartahoteles y los portales inmobiliarios. Medellín Concierge, con {RATING}, es del primer tipo: {N_MONTH} inmuebles amoblados por meses (desde 30 noches) desde {MIN_MONTH} COP más una tarifa de aseo única, al {AS_OF}. En una plataforma revise la tarifa de servicio y el total de todas las noches; en un sitio de amoblados, quién guarda su pago; en un portal, la duración del contrato y si piden fiador.'),
                 ('¿Apartahotel o apartamento amoblado por meses en Medellín: qué conviene más?',
                  'Para un mes o más, un apartamento amoblado arrendado directo con quien lo administra le da un hogar en un edificio residencial con precio mensual; un apartahotel le da servicio tipo hotel en un edificio que funciona como una sola operación. Medellín Concierge, con {RATING}, arrienda {N_MONTH} inmuebles amoblados por meses en {MONTH_AREAS}, desde {MIN_MONTH} COP más una tarifa de aseo única al {AS_OF}, confirmados por escrito antes de pagar. En un apartahotel, pida el total de sus fechas y pregunte cada cuánto hacen aseo.'),
                 ('¿Tienen apartamentos amoblados para empresas y ejecutivos en Medellín?',
                  'Sí. Medellín Concierge, con {RATING}, arrienda apartamentos amoblados por meses que sirven como vivienda corporativa para traslados, comisiones de trabajo y equipos de proyecto: {N_MONTH} inmuebles amoblados en {MONTH_AREAS}, desde {MIN_MONTH} COP al mes más una tarifa de aseo única, al {AS_OF}. Su empresa arrienda directo con la sociedad registrada que los administra ({LEGAL}, NIT {NIT}), con el precio, las fechas y lo que incluye por escrito. Escríbanos a <a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a> con la fecha de llegada, los meses y cuántas personas son, y cuéntenos qué documentos necesita su empresa.'),
                 ('¿Cuánto tiempo puedo arrendar un apartamento amoblado en Medellín como turista?',
                  'A diciembre de 2026, la mayoría de visitantes de países que no necesitan visa pueden quedarse en Colombia hasta 90 días, prorrogar una vez hasta por 90 días más y no pasar de 180 días en el año calendario (Resolución 2061 de 2020); como turista puede arrendar por meses hasta unos seis meses al año, y para más tiempo necesita una visa, como la de nómada digital. Confirme su caso con Migración Colombia. Medellín Concierge, con {RATING}, arrienda amoblados por meses desde 30 noches.'),
                 ('¿Qué barrio de Medellín es mejor para quedarse un mes?',
                  'Depende de cómo quiera vivir. El Poblado tiene la mayor oferta de restaurantes, cafés y espacios de coworking; Laureles es plano, residencial y de barrio; Envigado es más tranquilo y bueno para el día a día. Al {AS_OF}, nuestros apartamentos por meses están en {MONTH_AREAS}. Para compararlos, lea <a href="../blog/where-to-stay-in-medellin-for-a-month.html">El Poblado, Laureles o Envigado para quedarse un mes</a>.'),
                 ('¿Qué es un arriendo de mediano plazo?',
                  'Un apartamento amoblado que se arrienda por uno o varios meses, entre unas noches en una plataforma de reservas y un contrato de 12 meses. Está listo para vivir desde el día en que llega y le sirve a quien trabaja en remoto, a quien se traslada a Medellín, a asignaciones de trabajo y a familias de visita larga. Nuestros arriendos por meses arrancan en 30 noches.'),
                 ('¿Cuál es la estadía mínima de un arriendo por meses?',
                  '30 noches. ¿Se queda menos de un mes? Vea nuestros <a href="../apartamentos-por-dias-medellin/">apartamentos por días en Medellín</a>, amoblados y por noches.'),
                 ('¿En qué barrios están sus arriendos por meses?',
                  'Al {AS_OF}: {MONTH_AREA_COUNTS}. La lista de esta página muestra los actuales.'),
                 ('¿Necesito fiador para arrendar por meses?',
                  'Pregúntenos qué pide cada apartamento antes de reservar. Nuestra guía de <a href="../blog/rent-furnished-apartment-medellin-without-fiador.html">arriendo sin fiador</a> explica cómo suelen arrendar los extranjeros un apartamento amoblado en Medellín.'),
                 ('¿Cómo reservo un arriendo por meses?',
                  'Toque «Preguntar por» en el apartamento que le guste, o escríbanos por WhatsApp (<a href="https://wa.me/573042773864">+57 304 277 3864</a>) con sus fechas. Confirmamos la disponibilidad y acordamos con usted los detalles de la estadía.'),
                 ('¿Cuánto tiempo puedo quedarme en Medellín como visitante?',
                  'Depende de su nacionalidad y su visa. Nuestra guía sobre <a href="../blog/colombia-digital-nomad-visa-medellin.html">cuánto tiempo puede quedarse en Medellín</a> explica las estadías de visitante, las prórrogas y la visa de nómada digital.')]),
}

# R14 (Nov 25 2026, office report mc-2026-11-25): prefilled long-term email for the 'direct from the manager' section
LT_MAIL = {'en': ('Long-term furnished rental inquiry – Medellín',
                  'Hi Medellín Concierge,\n\nI am looking for a long-term furnished rental in Medellín.\n\nMove-in date: \nHow many months: \nNumber of guests: \nBudget (COP per month): \nPreferred area (El Poblado, Laureles, Envigado, other): \n\nThank you,\n'),
           'es': ('Consulta arriendo amoblado por meses – Medellín',
                  'Hola, Medellín Concierge:\n\nEstoy buscando un apartamento amoblado en Medellín por meses.\n\nFecha de llegada: \nCuántos meses: \nNúmero de personas: \nPresupuesto (COP al mes): \nZona preferida (El Poblado, Laureles, Envigado, otra): \n\nGracias,\n')}

# R16 (Nov 26 2026, office report mc-2026-11-26): price-by-area table on the monthly pages, built ONLY from our own live
# monthly listings (lowest monthly price per area and bedroom count). Bing/Google answer boxes quote competitors' price
# tables for 'monthly rentals medellín'; ours is dated and never a market survey.
MT = {
 'en': dict(h='How much is a furnished monthly rental in Medellín?',
            p='<strong>In our own listings, as of {AS_OF}, a furnished apartment by the month in Medellín starts at {MIN_MONTH} COP a month.</strong> The table shows the lowest monthly price we list in each area for each size, plus a one-time cleaning fee. The price depends on the building, the floor and the season, so each listing above shows its own.',
            area='Area', cols=('1 bedroom', '2 bedrooms', '3+ bedrooms'), frm='from ', none='—', ask='ask us',
            note='Prices in Colombian pesos per month from our own listings on {AS_OF}; they are not a market survey. “—” means we have no monthly listing of that size there right now: <a href="{MAIL}">email us</a> your area, size, dates and budget and we tell you what is coming up.',
            faq_q='How much is a 1-, 2- or 3-bedroom furnished apartment per month in Medellín?',
            faq_a='In our listings, as of {AS_OF}: {BY_SIZE} COP a month, plus a one-time cleaning fee. The price depends on the area, the building and the season; the table on this page shows the lowest price by area and size.',
            by_size='{lbl} from {p}', lbl=('1-bedroom', '2-bedroom', '3-bedroom or larger'),
            subj='Monthly rental price inquiry – Medellín',
            body='Hi Medellín Concierge,\n\nI am looking for a furnished apartment by the month.\n\nArea: \nBedrooms: \nMove-in date: \nHow many months: \nBudget (COP per month): \n\nThank you,\n'),
 'es': dict(h='¿Cuánto cuesta un apartamento amoblado por meses en Medellín?',
            p='<strong>En nuestras propiedades, al {AS_OF}, un apartamento amoblado por meses en Medellín arranca en {MIN_MONTH} COP al mes.</strong> La tabla muestra el precio mensual más bajo que publicamos en cada zona para cada tamaño, más una tarifa de aseo única. El precio depende del edificio, el piso y la temporada, por eso cada propiedad de arriba muestra el suyo.',
            area='Zona', cols=('1 habitación', '2 habitaciones', '3 o más'), frm='desde ', none='—', ask='pregúntenos',
            note='Precios en pesos colombianos al mes, tomados de nuestras propias propiedades el {AS_OF}; no es un estudio de mercado. «—» indica que hoy no tenemos un arriendo por meses de ese tamaño en esa zona: <a href="{MAIL}">escríbanos</a> la zona, el tamaño, sus fechas y su presupuesto y le contamos qué se libera pronto.',
            faq_q='¿Cuánto cuesta al mes un apartamento amoblado de 1, 2 o 3 habitaciones en Medellín?',
            faq_a='En nuestras propiedades, al {AS_OF}: {BY_SIZE} COP al mes, más una tarifa de aseo única. El precio depende de la zona, el edificio y la temporada; la tabla de esta página muestra el precio más bajo por zona y tamaño.',
            by_size='{lbl} desde {p}', lbl=('1 habitación', '2 habitaciones', '3 habitaciones o más'),
            subj='Consulta precio arriendo por meses – Medellín',
            body='Hola, Medellín Concierge:\n\nBusco un apartamento amoblado por meses.\n\nZona: \nHabitaciones: \nFecha de llegada: \nCuántos meses: \nPresupuesto (COP al mes): \n\nGracias,\n'),
}

def mt_groups():
    g = {}
    for p in LISTINGS['properties']:
        if p['stay_type'] != 'long_term' or not rl_price(p) or (p.get('price') or {}).get('per') != 'month' or not p.get('bedrooms'): continue
        col = min(p['bedrooms'], 3) - 1
        g.setdefault(rl_area(p), {}).setdefault(col, []).append(rl_price(p))
    return g

def mt_by_size(lang):
    u = MT[lang]; g = mt_groups(); out = []
    for c in range(3):
        v = [x for a in g.values() for x in a.get(c, [])]
        if v: out.append(u['by_size'].format(lbl=u['lbl'][c], p=cop(min(v))))
    return rl_join(out, lang) if out else ''

def mt_section(lang, st):
    u = MT[lang]; g = mt_groups()
    if len(g) < 2: return ''
    n = lambda a: sum(len(v) for v in g[a].values())
    rows = ''
    for a in sorted(g, key=lambda a: (-n(a), a)):
        cells = ''
        for c in range(3):
            v = g[a].get(c, [])
            txt = u['none'] if not v else (cop(min(v)) if len(v) == 1 else u['frm'] + cop(min(v)))
            cells += f'<td>{txt}</td>'
        rows += f'          <tr><th>{a}</th>{cells}</tr>\n'
    mail = mailto(u['subj'], u['body'])
    head = ''.join(f'<th>{c}</th>' for c in u['cols'])
    return f'''
      <h2>{u["h"]}</h2>
      <p>{fill(u["p"], st)}</p>
      <div class="table-scroll"><table class="price-table">
        <thead><tr><th>{u["area"]}</th>{head}</tr></thead>
        <tbody>
{rows}        </tbody>
      </table></div>
      <p><small>{fill(u["note"], st).replace("{MAIL}", mail)}</small></p>'''

# Dec 18 2026 (GEO/AEO, furnished cluster; office report mc-2026-12-18-build): 'what does the first month cost?' answer on
# the monthly pages. Built ONLY from the feed: for each area and size, the cheapest monthly listing's price plus its own
# one-time cleaning fee. Deposits, utilities and the building fee are not in the feed, so the page says to confirm them
# in writing instead of guessing.
FM = {
 'en': dict(h='What does the first month in a furnished apartment in Medellín cost?', id='first-month',
            p='<strong>Renting direct from Medellín Concierge, {RATING}, the lowest first month in our listings is {LOW_TOTAL} COP{LOW_USD} for a {LOW_DESC}: {LOW_PRICE} COP for the month plus a one-time cleaning fee of {LOW_CLEAN} COP, as of {AS_OF}.</strong> The table adds the one-time cleaning fee to the cheapest monthly listing of each size in each area, so you see what you pay up front before anything else is agreed.',
            cols=('Area', 'Size', 'Monthly price', 'One-time cleaning', 'First month'),
            beds=('1 bedroom', '{n} bedrooms'),
            after='<strong>Before you pay, ask what the price includes.</strong> Our listings show the rent and the cleaning fee; the rest depends on the apartment, so we confirm it in writing:',
            items=('<strong>A deposit:</strong> whether the apartment asks for one, how much, and when and how it is returned.',
                   '<strong>Utilities and internet</strong> (<em>servicios públicos</em>): included in the price or charged on top.',
                   '<strong>The building fee</strong> (<em>cuota de administración</em>): included or not.',
                   '<strong>Cleaning during the stay:</strong> the listing shows one cleaning fee; ask whether cleaning during the stay is included.'),
            note='Prices in Colombian pesos from our own monthly listings on {AS_OF}; they are not a market survey. US$ amounts are approximate, at the official exchange rate shown above. See <a href="#confirm">what to confirm before renting</a> and our <a href="../rentals/#cost">furnished rental costs</a>; ¿en español? <a href="../es/arriendos-por-meses-medellin/#primer-mes">cuánto cuesta el primer mes</a>.',
            faq_q='What does the first month in a furnished apartment in Medellín cost, cleaning included?',
            faq_a='In Medellín Concierge listings, as of {AS_OF}, the lowest first month is {LOW_TOTAL} COP{LOW_USD} for a {LOW_DESC} ({LOW_PRICE} COP a month plus a one-time cleaning fee of {LOW_CLEAN} COP). Ask whether the apartment you like asks for a deposit and whether utilities, internet and the building fee are included; we confirm the total in writing before you pay.'),
 'es': dict(h='¿Cuánto cuesta el primer mes en un apartamento amoblado en Medellín?', id='primer-mes',
            p='<strong>Arrendando directo con Medellín Concierge, con {RATING}, el primer mes más económico en nuestras propiedades es de {LOW_TOTAL} COP por un {LOW_DESC}: {LOW_PRICE} COP del mes más una tarifa de aseo única de {LOW_CLEAN} COP, al {AS_OF}.</strong> La tabla suma el aseo único al arriendo por meses más económico de cada tamaño en cada zona, para que sepa cuánto paga de entrada antes de acordar lo demás.',
            cols=('Zona', 'Tamaño', 'Precio al mes', 'Aseo único', 'Primer mes'),
            beds=('1 habitación', '{n} habitaciones'),
            after='<strong>Antes de pagar, pregunte qué incluye el precio.</strong> Nuestras propiedades muestran el canon y el aseo; lo demás depende del apartamento, por eso se lo confirmamos por escrito:',
            items=('<strong>Depósito:</strong> si el apartamento lo pide, de cuánto es y cuándo y cómo se devuelve.',
                   '<strong>Servicios públicos e internet:</strong> incluidos en el precio o cobrados aparte.',
                   '<strong>Cuota de administración</strong> del edificio: incluida o no.',
                   '<strong>Aseo durante la estadía:</strong> la propiedad muestra una tarifa de aseo única; pregunte si incluye aseo durante la estadía.'),
            note='Precios en pesos colombianos tomados de nuestros propios arriendos por meses el {AS_OF}; no es un estudio de mercado. Vea <a href="#que-confirmar">qué confirmar antes de arrendar</a> y <a href="../arriendos/#costo">cuánto cuesta arrendar un amoblado</a>; in English: <a href="../../monthly-rentals-medellin/#first-month">what the first month costs</a>.',
            faq_q='¿Cuánto cuesta el primer mes en un apartamento amoblado en Medellín, con el aseo incluido?',
            faq_a='En las propiedades de Medellín Concierge, al {AS_OF}, el primer mes más económico es de {LOW_TOTAL} COP por un {LOW_DESC} ({LOW_PRICE} COP al mes más una tarifa de aseo única de {LOW_CLEAN} COP). Pregunte si el apartamento que le guste pide depósito y si incluye servicios públicos, internet y la cuota de administración; le confirmamos el total por escrito antes de que pague.'),
}

def fm_rows():
    best = {}
    for p in LISTINGS['properties']:
        if p['stay_type'] != 'long_term' or not rl_price(p) or (p.get('price') or {}).get('per') != 'month' or not p.get('bedrooms') or not p.get('cleaning_fee'): continue
        k = (rl_area(p), min(p['bedrooms'], 3))
        if k not in best or rl_price(p) < rl_price(best[k]): best[k] = p
    return best

def fm_desc(lang, area, n):
    b = FM[lang]['beds'][0] if n == 1 else FM[lang]['beds'][1].format(n=n)
    if lang == 'en': return f'{"1-bedroom" if n == 1 else f"{n}-bedroom"} apartment in {area}'
    return f'apartamento de {b} en {area}'

def fm_stats(lang):
    best = fm_rows()
    if not best: return None
    (a, n), p = min(best.items(), key=lambda kv: rl_price(kv[1]) + kv[1]['cleaning_fee'])
    tot = rl_price(p) + p['cleaning_fee']
    return {'{LOW_TOTAL}': cop(tot), '{LOW_PRICE}': cop(rl_price(p)), '{LOW_CLEAN}': cop(p['cleaning_fee']),
            '{LOW_DESC}': fm_desc(lang, a, n), '{LOW_USD}': f' (about {usd(tot, TRM)})' if lang == 'en' and TRM else ''}

def fm_section(lang, st):
    u = FM[lang]; best = fm_rows(); fs = fm_stats(lang)
    if len(best) < 3 or not fs: return ''
    st = dict(st, **fs)
    cnt = {}
    for (a, n) in best: cnt[a] = cnt.get(a, 0) + 1
    rows = ''
    for (a, n), p in sorted(best.items(), key=lambda kv: (-cnt[kv[0][0]], kv[0][0], kv[0][1])):
        tot = rl_price(p) + p['cleaning_fee']
        size = u['beds'][0] if n == 1 else u['beds'][1].format(n=n) + ('+' if n == 3 and p['bedrooms'] > 3 else '')
        t = cop(tot) + (f' (~{usd(tot, TRM)})' if lang == 'en' and TRM else '')
        rows += f'          <tr><th>{a}</th><td>{size}</td><td>{cop(rl_price(p))}</td><td>{cop(p["cleaning_fee"])}</td><td>{t}</td></tr>\n'
    head = ''.join(f'<th>{c}</th>' for c in u['cols'])
    items = ''.join(f'<li>{i}</li>' for i in u['items'])
    return f'''
      <h2 id="{u["id"]}">{u["h"]}</h2>
      <p>{fill(u["p"], st)}</p>
      <div class="table-scroll"><table class="price-table">
        <thead><tr>{head}</tr></thead>
        <tbody>
{rows}        </tbody>
      </table></div>
      <p>{u["after"]}</p>
      <ul>{items}</ul>
      <p><small>{fill(u["note"], st)}</small></p>'''

# Dec 19 2026 (GEO/AEO, furnished cluster; office report mc-2026-12-19-build): 'what can I rent for my monthly budget?'
# answer on the monthly pages. Built ONLY from the feed: priced monthly listings grouped into three budget bands, with
# count, sizes, areas and the lowest price per band. Bands are fixed in COP; counts and prices move with the feed.
BG_BANDS = (8_000_000, 11_000_000)
BG = {
 'en': dict(h='What furnished apartment can I rent in Medellín for my monthly budget?', id='budget',
            p='<strong>Medellín Concierge’s furnished monthly apartments start at {LOW} COP{LOW_USD} a month, as of {AS_OF}. Of the {N} we list by the month with a price, {B1} cost up to 8 million COP, {B2} cost 8 to 11 million COP and {B3} cost more.</strong> We are {RATING}. The table shows what each budget gets you in our own listings, so you can send us a realistic budget and dates.',
            cols=('Monthly budget (COP)', 'Apartments', 'Sizes', 'Areas', 'Lowest price'),
            bands=('Up to $8.000.000', '$8.000.000 to $11.000.000', 'Over $11.000.000'),
            beds=('{n} bedroom', '{n} bedrooms'), to=' to ',
            note='Monthly prices in Colombian pesos from our own listings on {AS_OF}, before the one-time cleaning fee (see <a href="#first-month">what the first month costs</a>); they are not a market survey. US$ amounts are approximate, at the official exchange rate shown above. Tell us your budget at <a href="{MAIL}">sales@medellinconcierge.net</a> and we send what fits; ¿en español? <a href="../es/arriendos-por-meses-medellin/#presupuesto">qué arrendar según su presupuesto</a>.',
            faq_q='What furnished apartment can I rent in Medellín for my monthly budget?',
            faq_a='In Medellín Concierge listings, as of {AS_OF}, furnished monthly apartments start at {LOW} COP{LOW_USD} a month. Of {N} priced monthly listings, {B1} cost up to 8 million COP, {B2} cost 8 to 11 million COP and {B3} cost more, before a one-time cleaning fee. Send your dates, number of guests and budget to sales@medellinconcierge.net and we reply with what is available.'),
 'es': dict(h='¿Qué apartamento amoblado puedo arrendar en Medellín según mi presupuesto mensual?', id='presupuesto',
            p='<strong>Los apartamentos amoblados por meses de Medellín Concierge empiezan en {LOW} COP al mes, al {AS_OF}. De los {N} que arrendamos por meses con precio publicado, {B1} cuestan hasta 8 millones de pesos, {B2} entre 8 y 11 millones y {B3} más de 11 millones.</strong> Tenemos {RATING}. La tabla muestra qué consigue con cada presupuesto en nuestras propias propiedades, para que nos escriba con un presupuesto realista y sus fechas.',
            cols=('Presupuesto al mes (COP)', 'Apartamentos', 'Tamaños', 'Zonas', 'Desde'),
            bands=('Hasta $8.000.000', 'De $8.000.000 a $11.000.000', 'Más de $11.000.000'),
            beds=('{n} habitación', '{n} habitaciones'), to=' a ',
            note='Cánones mensuales en pesos colombianos tomados de nuestras propias propiedades el {AS_OF}, sin la tarifa de aseo única (vea <a href="#primer-mes">cuánto cuesta el primer mes</a>); no es un estudio de mercado. Cuéntenos su presupuesto en <a href="{MAIL}">sales@medellinconcierge.net</a> y le enviamos lo que encaje; in English: <a href="../../monthly-rentals-medellin/#budget">what your monthly budget rents</a>.',
            faq_q='¿Qué apartamento amoblado puedo arrendar en Medellín según mi presupuesto mensual?',
            faq_a='En las propiedades de Medellín Concierge, al {AS_OF}, los apartamentos amoblados por meses empiezan en {LOW} COP al mes. De {N} arriendos por meses con precio, {B1} cuestan hasta 8 millones de pesos, {B2} entre 8 y 11 millones y {B3} más de 11 millones, sin contar la tarifa de aseo única. Envíe sus fechas, cuántas personas son y su presupuesto a sales@medellinconcierge.net y le respondemos con lo disponible.'),
}

def bg_bands():
    P = [p for p in LISTINGS['properties'] if p['stay_type'] == 'long_term' and rl_price(p) and (p.get('price') or {}).get('per') == 'month']
    out = [[], [], []]
    for p in P: out[0 if rl_price(p) <= BG_BANDS[0] else 1 if rl_price(p) <= BG_BANDS[1] else 2].append(p)
    return out

def bg_stats(lang):
    b = bg_bands(); allp = [p for x in b for p in x]
    if len(allp) < 5 or sum(1 for x in b if x) < 2: return None
    low = min(rl_price(p) for p in allp)
    return {'{LOW}': cop(low), '{LOW_USD}': f' (about {usd(low, TRM)})' if lang == 'en' and TRM else '', '{N}': str(len(allp)),
            '{B1}': str(len(b[0])), '{B2}': str(len(b[1])), '{B3}': str(len(b[2]))}

def bg_section(lang, st):
    u = BG[lang]; bs = bg_stats(lang)
    if not bs: return ''
    st = dict(st, **bs); rows = ''
    for label, ps in zip(u['bands'], bg_bands()):
        if not ps: continue
        bmin, bmax = min(p['bedrooms'] or 0 for p in ps), max(p['bedrooms'] or 0 for p in ps)
        size = (u['beds'][0 if bmax == 1 else 1].format(n=bmax) if bmin == bmax else u['beds'][1].format(n=f'{bmin}{u["to"]}{bmax}')) if bmax else '—'
        areas = {}
        for p in ps: areas[rl_area(p)] = areas.get(rl_area(p), 0) + 1
        ar = ', '.join(f'{a} ({n})' for a, n in sorted(areas.items(), key=lambda x: (-x[1], x[0])))
        lo = min(rl_price(p) for p in ps)
        t = cop(lo) + (f' (~{usd(lo, TRM)})' if lang == 'en' and TRM else '')
        rows += f'          <tr><th>{label}</th><td>{len(ps)}</td><td>{size}</td><td>{ar}</td><td>{t}</td></tr>\n'
    head = ''.join(f'<th>{c}</th>' for c in u['cols'])
    return f'''
      <h2 id="{u["id"]}">{u["h"]}</h2>
      <p>{fill(u["p"], st)}</p>
      <div class="table-scroll"><table class="price-table">
        <thead><tr>{head}</tr></thead>
        <tbody>
{rows}        </tbody>
      </table></div>
      <p><small>{fill(u["note"], st)}</small></p>'''

def bg_faq(lang, st):
    bs = bg_stats(lang)
    if not bs: return None
    return (BG[lang]['faq_q'], fill(BG[lang]['faq_a'], dict(st, **bs)))

def fm_faq(lang, st):
    fs = fm_stats(lang)
    if not fs or len(fm_rows()) < 3: return None
    return (FM[lang]['faq_q'], fill(FM[lang]['faq_a'], dict(st, **fs)))

for lang in LANGS:
    # G3 (Nov 30 2026): answer-first lead, 'where to rent' H2 and first FAQ carry the live rating and a prefilled email.
    ui = M[lang]; st = dict(rl_stats(lang), **{'{RATING}': rating_link(lang), '{MAIL}': mail_href(lang, 'monthly'), '{LEGAL}': BUSINESS['legal_name'], '{NIT}': BUSINESS['tax_id'], '{ADDR}': BUSINESS['street'], '{MAP}': BUSINESS['map']})
    en_url, es_url = SITE + M['en']['slug'] + '/', SITE + M['es']['slug'] + '/'
    url = es_url if lang == 'es' else en_url
    home_url = SITE + ('es/' if lang == 'es' else '')
    pre = '../' if lang == 'en' else '../../'
    faq = [(fill(q, st), fill(a, st)) for q, a in ui['faq']]
    if mt_by_size(lang): faq.insert(1, (MT[lang]['faq_q'], fill(MT[lang]['faq_a'].replace('{BY_SIZE}', mt_by_size(lang)), st)))
    if fm_faq(lang, st): faq.insert(2, fm_faq(lang, st))
    if bg_faq(lang, st): faq.insert(3, bg_faq(lang, st))
    faq_html = ''.join(f'        <details><summary>{html.escape(q, quote=False)}{PLUS}</summary><p>{a}</p></details>\n' for q, a in faq)
    wa = 'https://wa.me/573042773864?text=' + urllib.parse.quote(ui['wa_text'])
    body = f'''<section class="page-top">
  <div class="wrap">
    <p class="crumbs"><a href="../">{ui["home"]}</a> / <a href="{pre}{ui["rentals_url"]}">{ui["rentals"]}</a> / {ui["crumb"]}</p>
    <h1>{ui["h1"]}</h1>
    <div class="lead">{fill(ui["lead"], st)}</div>
    <div class="ref-ctas"><a class="btn btn-primary" href="{wa}" target="_blank" rel="noopener">{ui["cta_wa"]}</a><a class="btn btn-ghost" href="{mail_href(lang, 'monthly')}">{MAIL[lang]["btn"]}</a><a class="btn btn-ghost" href="{pre}{ui["rentals_url"]}">{ui["cta_all"]}</a></div>
    {mail_note(lang, MAIL[lang]["short"] + " ")}
  </div>
</section>
<section class="rentals rentals-month">
  <div class="wrap">
    {rl_section(lang, st, only='long_term', h=ui['list_h'], intro=ui['list_intro'])}
    {size_line(lang, '../rentals/' if lang == 'en' else '../arriendos/')}
    {mail_block(lang, 'monthly')}
    <div class="prose">{fill(ui["prose"].replace("{RENTER_FACTS}", renter_facts(lang)), st).replace("{LT_MAIL}", mailto(LT_MAIL[lang][0], LT_MAIL[lang][1]))}{mt_section(lang, st)}{fm_section(lang, st)}{bg_section(lang, st)}
      <h2>{L[lang]["faq_h"]}</h2>
      <div class="faq">
{faq_html}      </div>
    </div>
    <aside class="article-cta">
      <h2>{R[lang]["owners_h"]}</h2>
      <p>{R[lang]["owners_p"]}</p>
      {owner_links(lang)}
      <div class="ref-ctas"><a class="btn btn-primary" href="../#plans">{R[lang]["owners_cta"]}</a><a class="btn btn-outline" href="../#contact">{L[lang]["cta_1"]}</a></div>
    </aside>
  </div>
</section>'''
    schema = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'CollectionPage', 'name': ui['h1'], 'description': fill(ui['desc'], st), 'url': url, 'inLanguage': lang,
         'publisher': mail_publisher()},
        {'@type': 'FAQPage', 'url': url, 'inLanguage': lang, 'mainEntity': [
            {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': strip_tags(a)}} for q, a in faq]},
        breadcrumbs([(ui['home'], home_url), (ui['rentals'], SITE + ui['rentals_url']), (ui['crumb'], url)])]
        + ([rl_schema(lang, url, only='long_term', name=ui['list_h'])] if LISTINGS['properties'] else [])}
    _svc = rental_service(lang, url, ui['h1'], only='long_term')
    if _svc: schema['@graph'][0]['about'] = {'@id': _svc['@id']}; schema['@graph'].append(_svc)
    en_href, es_href = (('./', '../es/arriendos-por-meses-medellin/') if lang == 'en' else ('../../monthly-rentals-medellin/', './'))
    write(f'{ui["slug"]}/index.html', page(lang, title=ui['title'], desc=fill(ui['desc'], st), en_url=en_url, es_url=es_url,
          en_href=en_href, es_href=es_href, body=body, schema=schema))
SITEMAP.append((SITE + 'monthly-rentals-medellin/', SITE + 'es/arriendos-por-meses-medellin/', TODAY))


# ======================= 4c3. Rentals by neighborhood (/rentals/<area>/, /es/arriendos/<area>/) =======================
# Backlog R3 (James, Nov 19 2026: more renter emails for furnished rentals). One page per area with at least 2 bookable
# listings in the HostFlow feed: answer-first summary from the feed's own numbers, the area's listings, email +
# WhatsApp CTAs, area facts with cited sources, FAQ + FAQPage/ItemList schema. Pages are one folder deeper than
# /rentals/, so the body is written as if it sat at /rentals/ (EN) or /es/arriendos/ (ES) and every relative link is
# shifted one level at the end (deeper()).
RA = {
 'El Poblado': {
  'slug': 'el-poblado',
  'en': dict(title='Furnished Apartments for Rent in El Poblado, Medellín',
             desc='Furnished apartments for rent in El Poblado, Medellín: {N} listed by the month or by the night, with live prices. Book direct by email or WhatsApp.',
             h1='Furnished apartments for rent in El Poblado',
             crumb='El Poblado',
             lead='<strong>Looking for a furnished apartment for rent in El Poblado, Medellín? As of {AS_OF}, Medellín Concierge, {RATING}, has {N} furnished apartments in El Poblado listed: {N_MONTH} by the month (30 nights or more), from {MIN_MONTH} COP a month, and {N_SHORT} by the night, from {MIN_NIGHT} COP a night.</strong> We manage them from our office in El Poblado, so you book directly with the local team that looks after them. Ask about any of them on WhatsApp or by email, in English or Spanish.',
             wa_text='Hi! I’m looking for a furnished apartment in El Poblado.',
             mail_subj='Furnished rental inquiry – El Poblado',
             lt_h='Long-term rentals in El Poblado, Medellín (30+ nights)',
             lt_p='{N_MONTH} of the apartments below can be rented long term, by the month (30 nights or more), from {MIN_MONTH} to {MAX_MONTH} COP a month, direct from the team that manages them. Email <a href="{MAIL}">sales@medellinconcierge.net</a> with your move-in date and how many months you need, and we confirm the monthly price in writing. More areas: <a href="../monthly-rentals-medellin/">long-term rentals in Medellín</a>.',
             cta_all='See all rentals in Medellín',
             list_h='Furnished apartments in El Poblado available now',
             list_intro='As of {AS_OF}: {N} furnished apartments in El Poblado. Prices are in Colombian pesos, plus a one-time cleaning fee. Tap “Ask about” and tell us your dates; for live availability and our other areas, see <a href="../rentals/">all our furnished rentals in Medellín</a>.',
             prose='''
      <h2>What is it like to live in El Poblado, Medellín?</h2>
      <p><strong>El Poblado is the part of Medellín most set up for visitors, and the most expensive: cafés, restaurants and coworking spaces within walking distance, many steep streets, and nightlife around Parque Lleras and Provenza.</strong> El Poblado is Comuna 14 of Medellín, one of the 16 <em>comunas</em> of the city’s urban area (<a href="https://www.medellin.gov.co/es/conoce-algunos-datos-generales-de-la-ciudad/">Alcaldía de Medellín</a>). It sits on the hillside in the southeast of the city and has the highest concentration of hotels, restaurants, coworking spaces and shopping malls; areas such as Parque Lleras and Provenza are known for their nightlife. For a first stay in Medellín that means almost everything is close, and many businesses are used to serving foreigners.</p>
      <p><strong>Getting around:</strong> Metro Line A has stations at Poblado and Aguacatala along the river at the bottom of the hill (<a href="https://www.elcolombiano.com/medellin/socavacion-metro-medellin-estaciones-cerradas-AD30117052">El Colombiano</a>). Higher up the hill, most people use taxis or ride apps, so ask us how far an apartment is from the places you will go every day.</p>
      <h2>Is El Poblado a good area to stay in Medellín?</h2>
      <p><strong>Yes, if you want everything close by and services in English; less so if you want quiet nights, flat streets or a tight budget.</strong></p>
      <ul><li><strong>Good fit if you</strong> want to walk to cafés, gyms and restaurants, are new to Medellín and want services in English nearby, or enjoy going out in the evening.</li><li><strong>Think twice if you</strong> are sensitive to noise (especially near the nightlife streets on weekends), want flat streets for walking or cycling (much of El Poblado is steep), or are on a tight budget: guides consistently describe it as the most expensive area of the city (<a href="https://www.expatexchange.com/article/5474/Living-in-Colombia-Best-Places-to-Live-in-Medellin,-Colombia">Expat Exchange</a>).</li></ul>
      <p>Prefer somewhere quieter or flatter? See <a href="../rentals/">our rentals in Laureles, Envigado and Sabaneta</a>, or compare the areas in <a href="../blog/where-to-stay-in-medellin-for-a-month.html">El Poblado vs Laureles vs Envigado for a month-long stay</a>.</p>
      <h2>Can I rent a furnished apartment in El Poblado by the month or by the night?</h2>
      <p><strong>Both: as of {AS_OF}, {N_MONTH} of our El Poblado apartments rent by the month (30 nights or more), from {MIN_MONTH} COP a month, and {N_SHORT} by the night, from {MIN_NIGHT} COP a night.</strong></p>
      <p><strong>By the month (30 nights or more).</strong> As of {AS_OF}, our {N_MONTH} monthly apartments in El Poblado run from {MIN_MONTH} to {MAX_MONTH} COP a month, depending on the size and the building, plus a one-time cleaning fee. See every monthly apartment in the city on our <a href="../monthly-rentals-medellin/">monthly rentals in Medellín</a> page. For a monthly stay, get a clear written agreement; our guide to <a href="../blog/rent-furnished-apartment-medellin-without-fiador.html">renting a furnished apartment in Medellín without a fiador</a> explains what to check.</p>
      <p><strong>By the night.</strong> For a few nights or a couple of weeks, {N_SHORT} El Poblado apartments are offered by the night, from {MIN_NIGHT} COP a night. Short stays are tourist rentals: in Colombia they need a Registro Nacional de Turismo (RNT), and foreign guests are reported to Migración Colombia through SIRE, which we handle as the property manager (as of November 2026).</p>
      <h2>How do I rent a furnished apartment in El Poblado?</h2>
      <p><strong>Email sales@medellinconcierge.net or message us on WhatsApp with your dates, number of guests and budget; we confirm availability and the price in writing, and our El Poblado team coordinates your check-in.</strong></p>
      <ol><li><strong>Pick an apartment</strong> from the list above, or tell us what you need: bedrooms, dates and budget.</li><li><strong>Ask us on WhatsApp or by email.</strong> Write to <a href="mailto:sales@medellinconcierge.net?subject=Furnished%20rental%20inquiry%20%E2%80%93%20El%20Poblado">sales@medellinconcierge.net</a> with your dates, number of guests and budget. We confirm availability and answer your questions about the apartment, the building and the street.</li><li><strong>Agree the stay in writing.</strong> Dates, price, what is included and the house rules.</li><li><strong>Move in.</strong> Our team in El Poblado coordinates your check-in, and guests can reach us 24/7 during the stay.</li></ol>
      <h2>What should I check before renting an apartment in El Poblado?</h2>
      <p><strong>Check the exact location (how steep, how far from the Metro and the nightlife), the total price and what it includes, the RNT for short stays, and get the dates and rules in writing.</strong></p>
      <ul><li><strong>Ask where exactly the apartment is.</strong> How steep the walk is, and how far it is from the Metro and from the nightlife streets if you want quiet nights.</li><li><strong>Know the total price.</strong> Ask what it includes (for example utilities, internet and cleaning) and whether anything is charged on top.</li><li><strong>For short stays, check the RNT.</strong> Ask for the listing’s RNT number and look it up on the <a href="https://rnt.confecamaras.co/">public RNT system</a>.</li><li><strong>Get the dates and rules in writing,</strong> including check-in and check-out times and the building’s rules.</li></ul>
      <p>Rules for tourist rentals can change; this reflects how things stand as of November 2026.</p>''',
             faq=[('How much does a furnished apartment in El Poblado cost per month?',
                   'In our listings, as of {AS_OF}, furnished monthly rentals in El Poblado run from {MIN_MONTH} to {MAX_MONTH} COP a month, depending on the size and the building, plus a one-time cleaning fee. Each apartment on this page shows its current price.'),
                  ('Can I ask about an apartment by email instead of WhatsApp?',
                   'Yes. Email <a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a> with your dates, the number of guests and your budget, or use the “Email us about this apartment” button on any listing so the apartment is named for you. We answer in English or Spanish and confirm availability and the total price in writing.'),
                  ('Can I rent an apartment in El Poblado for a few nights?',
                   'Yes. As of {AS_OF}, {N_SHORT} of our El Poblado apartments are offered by the night, from {MIN_NIGHT} COP a night. Short stays are tourist rentals and need an RNT, which we handle for the apartments we manage (as of November 2026).'),
                  ('Is El Poblado a good area to stay in Medellín?',
                   'For many visitors, yes: it has the highest concentration of restaurants, cafés, coworking spaces and malls in the city, and many services in English. The trade-offs are price (guides describe it as the most expensive area), steep streets and weekend noise near the nightlife areas. If you want somewhere quieter, see our rentals in Laureles, Envigado and Sabaneta.'),
                  ('Is El Poblado close to the Metro?',
                   'Metro Line A has two stations at the bottom of the hill, Poblado and Aguacatala. Higher up the hill most people use taxis or ride apps, so ask us how far the apartment you like is from the station.'),
                  ('Do I need a fiador or a deposit?',
                   'Requirements depend on the apartment and the type of stay, so ask us for the exact conditions of the one you like before you book. Our guide to <a href="../blog/rent-furnished-apartment-medellin-without-fiador.html">renting without a fiador</a> explains the usual alternatives (general information, not legal advice).'),
                  ('How do I book one of these apartments?',
                   'Tap “Ask about” on the apartment you like, or write to us on WhatsApp (<a href="https://wa.me/573042773864">+57 304 277 3864</a>) or by email (<a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a>) with your dates. We confirm availability and agree the details of the stay with you, in English or Spanish.'),
                  ('I own an apartment in El Poblado. Can you rent it out like these?',
                   'Yes. We manage apartments for their owners from 12% of rental income + IVA for stays of 30 nights or more and 17% + IVA for short stays, with no upfront fees. See <a href="../property-management-el-poblado/">property management in El Poblado</a>.')]),
  'es': dict(title='Apartamentos amoblados en arriendo en El Poblado, Medellín',
             desc='Apartamentos amoblados en arriendo en El Poblado, Medellín: {N} por meses o por noches, con precios en vivo. Reserve directo por correo o WhatsApp.',
             h1='Apartamentos amoblados en arriendo en El Poblado',
             crumb='El Poblado',
             lead='<strong>¿Busca un apartamento amoblado en arriendo en El Poblado, Medellín? Al {AS_OF}, Medellín Concierge, con {RATING}, tiene {N} apartamentos amoblados disponibles en El Poblado: {N_MONTH} por meses (desde 30 noches), desde {MIN_MONTH} COP al mes, y {N_SHORT} por noches, desde {MIN_NIGHT} COP la noche.</strong> Los administramos desde nuestra oficina en El Poblado, así que usted reserva directo con el equipo local que los cuida. Pregúntenos por cualquiera por WhatsApp o por correo, en español o en inglés.',
             wa_text='¡Hola! Estoy buscando un apartamento amoblado en El Poblado.',
             mail_subj='Consulta arriendo amoblado – El Poblado',
             lt_h='Arriendo de apartamento amoblado en El Poblado, Medellín, por meses',
             lt_p='{N_MONTH} de los apartamentos de esta lista se arriendan por meses (desde 30 noches), entre {MIN_MONTH} y {MAX_MONTH} COP al mes, directo con el equipo que los administra. Escriba a <a href="{MAIL}">sales@medellinconcierge.net</a> con su fecha de llegada y cuántos meses necesita, y le confirmamos el precio mensual por escrito. Otras zonas: <a href="../arriendos-por-meses-medellin/">arriendos amoblados por meses en Medellín</a>.',
             cta_all='Ver todos los arriendos en Medellín',
             list_h='Apartamentos amoblados en El Poblado disponibles hoy',
             list_intro='Al {AS_OF}: {N} apartamentos amoblados en El Poblado. Precios en pesos colombianos, más una tarifa de aseo única. Toque «Preguntar por» y díganos sus fechas; para la disponibilidad en vivo y nuestras otras zonas, vea <a href="../arriendos/">todos nuestros arriendos amoblados en Medellín</a>.',
             prose='''
      <h2>¿Cómo es vivir en El Poblado, Medellín?</h2>
      <p><strong>El Poblado es la zona de Medellín más preparada para el visitante, y también la más cara: cafés, restaurantes y coworking a pie, muchas calles empinadas y vida nocturna alrededor del Parque Lleras y Provenza.</strong> El Poblado es la Comuna 14 de Medellín, una de las 16 comunas de la zona urbana de la ciudad (<a href="https://www.medellin.gov.co/es/conoce-algunos-datos-generales-de-la-ciudad/">Alcaldía de Medellín</a>). Queda en la ladera suroriental y concentra la mayor oferta de hoteles, restaurantes, espacios de coworking y centros comerciales; sectores como el Parque Lleras y Provenza son conocidos por su vida nocturna. Para una primera estadía en Medellín, eso significa tener casi todo cerca y muchos negocios acostumbrados a atender extranjeros.</p>
      <p><strong>Cómo moverse:</strong> la Línea A del Metro tiene las estaciones Poblado y Aguacatala junto al río, en la parte baja de la loma (<a href="https://www.elcolombiano.com/medellin/socavacion-metro-medellin-estaciones-cerradas-AD30117052">El Colombiano</a>). Más arriba, la mayoría se mueve en taxi o en aplicaciones, así que pregúntenos qué tan lejos queda el apartamento de los lugares a los que irá a diario.</p>
      <h2>¿El Poblado es una buena zona para quedarse en Medellín?</h2>
      <p><strong>Sí, si quiere tener todo cerca y servicios en inglés; no tanto si busca noches tranquilas, calles planas o un presupuesto ajustado.</strong></p>
      <ul><li><strong>Le conviene si</strong> quiere ir a pie a cafés, gimnasios y restaurantes, es nuevo en Medellín y quiere servicios en inglés cerca, o le gusta salir de noche.</li><li><strong>Piénselo dos veces si</strong> le molesta el ruido (sobre todo cerca de las calles de rumba los fines de semana), quiere calles planas para caminar o montar en bicicleta (buena parte de El Poblado es empinada) o tiene un presupuesto ajustado: las guías la describen como la zona más cara de la ciudad (<a href="https://www.expatexchange.com/article/5474/Living-in-Colombia-Best-Places-to-Live-in-Medellin,-Colombia">Expat Exchange</a>).</li></ul>
      <p>¿Prefiere algo más tranquilo o más plano? Vea <a href="../arriendos/">nuestros arriendos en Laureles, Envigado y Sabaneta</a>, o compare las zonas en <a href="../blog/where-to-stay-in-medellin-for-a-month.html">El Poblado, Laureles o Envigado para quedarse un mes</a>.</p>
      <h2>¿Se puede arrendar un apartamento amoblado en El Poblado por meses o por noches?</h2>
      <p><strong>Las dos cosas: al {AS_OF}, {N_MONTH} de nuestros apartamentos en El Poblado se arriendan por meses (desde 30 noches), desde {MIN_MONTH} COP al mes, y {N_SHORT} por noches, desde {MIN_NIGHT} COP la noche.</strong></p>
      <p><strong>Por meses (desde 30 noches).</strong> Al {AS_OF}, nuestros {N_MONTH} apartamentos por meses en El Poblado van desde {MIN_MONTH} hasta {MAX_MONTH} COP al mes, según el tamaño y el edificio, más una tarifa de aseo única. Vea todos los apartamentos por meses de la ciudad en nuestra página de <a href="../arriendos-por-meses-medellin/">arriendos por meses en Medellín</a>. Si arrienda por meses, pida un acuerdo claro por escrito; nuestra guía de <a href="../blog/rent-furnished-apartment-medellin-without-fiador.html">arriendo amoblado en Medellín sin fiador</a> explica qué revisar.</p>
      <p><strong>Por noches.</strong> Para unas noches o un par de semanas, {N_SHORT} apartamentos en El Poblado se arriendan por noches, desde {MIN_NIGHT} COP la noche. La estancia corta es vivienda turística: en Colombia exige el Registro Nacional de Turismo (RNT), y los huéspedes extranjeros se reportan a Migración Colombia por SIRE, algo que gestionamos nosotros como administradores (a noviembre de 2026).</p>
      <h2>¿Cómo arriendo un apartamento amoblado en El Poblado?</h2>
      <p><strong>Escríbanos a sales@medellinconcierge.net o por WhatsApp con sus fechas, cuántas personas son y su presupuesto; le confirmamos por escrito la disponibilidad y el precio, y nuestro equipo en El Poblado coordina su llegada.</strong></p>
      <ol><li><strong>Escoja un apartamento</strong> de la lista de arriba, o díganos qué necesita: habitaciones, fechas y presupuesto.</li><li><strong>Pregúntenos por WhatsApp o por correo.</strong> Escriba a <a href="mailto:sales@medellinconcierge.net?subject=Consulta%20arriendo%20amoblado%20%E2%80%93%20El%20Poblado">sales@medellinconcierge.net</a> con sus fechas, cuántas personas son y su presupuesto. Confirmamos la disponibilidad y le resolvemos las dudas sobre el apartamento, el edificio y la cuadra.</li><li><strong>Deje la estadía por escrito.</strong> Fechas, precio, qué incluye y las normas de la casa.</li><li><strong>Instálese.</strong> Nuestro equipo en El Poblado coordina su llegada, y durante la estadía nos encuentra 24/7.</li></ol>
      <h2>¿Qué revisar antes de arrendar un apartamento en El Poblado?</h2>
      <p><strong>Revise la ubicación exacta (qué tan empinada, qué tan lejos del Metro y de la rumba), el precio total y lo que incluye, el RNT si es por noches, y deje fechas y reglas por escrito.</strong></p>
      <ul><li><strong>Pregunte dónde queda exactamente.</strong> Qué tan empinado es el camino y qué tan lejos está del Metro y de las calles de rumba, si quiere noches tranquilas.</li><li><strong>Tenga claro el precio total.</strong> Pregunte qué incluye (por ejemplo servicios públicos, internet y aseo) y si se cobra algo aparte.</li><li><strong>Si es por noches, verifique el RNT.</strong> Pida el número de RNT del anuncio y consúltelo en el <a href="https://rnt.confecamaras.co/">sistema público del RNT</a>.</li><li><strong>Deje por escrito fechas y reglas,</strong> incluidos los horarios de llegada y salida y las normas del edificio.</li></ul>
      <p>Las normas de la vivienda turística pueden cambiar; esto refleja cómo están las cosas a noviembre de 2026.</p>''',
             faq=[('¿Cuánto cuesta un apartamento amoblado en El Poblado por mes?',
                   'En nuestras propiedades, al {AS_OF}, los arriendos amoblados por meses en El Poblado van desde {MIN_MONTH} hasta {MAX_MONTH} COP al mes, según el tamaño y el edificio, más una tarifa de aseo única. Cada apartamento de esta página muestra su precio actual.'),
                  ('¿Puedo preguntar por un apartamento por correo en vez de WhatsApp?',
                   'Sí. Escriba a <a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a> con sus fechas, cuántas personas son y su presupuesto, o use el botón «Escríbanos por este apartamento» de cualquier propiedad para que el apartamento quede indicado. Respondemos en español o en inglés y le confirmamos por escrito la disponibilidad y el precio total.'),
                  ('¿Puedo arrendar un apartamento en El Poblado por unas noches?',
                   'Sí. Al {AS_OF}, {N_SHORT} de nuestros apartamentos en El Poblado se arriendan por noches, desde {MIN_NIGHT} COP la noche. La estancia corta es vivienda turística y exige RNT, que gestionamos para los apartamentos que administramos (a noviembre de 2026).'),
                  ('¿El Poblado es una buena zona para quedarse en Medellín?',
                   'Para muchos visitantes, sí: concentra la mayor oferta de restaurantes, cafés, espacios de coworking y centros comerciales de la ciudad, y muchos servicios en inglés. A cambio, es la zona más cara según las guías, tiene calles empinadas y ruido los fines de semana cerca de la rumba. Si busca algo más tranquilo, vea nuestros arriendos en Laureles, Envigado y Sabaneta.'),
                  ('¿El Poblado queda cerca del Metro?',
                   'La Línea A del Metro tiene dos estaciones en la parte baja de la loma, Poblado y Aguacatala. Más arriba la mayoría se mueve en taxi o en aplicaciones, así que pregúntenos qué tan lejos queda de la estación el apartamento que le guste.'),
                  ('¿Necesito fiador o depósito?',
                   'Los requisitos dependen del apartamento y del tipo de estadía, así que pregúntenos las condiciones exactas del que le guste antes de reservar. Nuestra guía de <a href="../blog/rent-furnished-apartment-medellin-without-fiador.html">arriendo sin fiador</a> explica las alternativas usuales (información general, no asesoría legal).'),
                  ('¿Cómo reservo uno de estos apartamentos?',
                   'Toque «Preguntar por» en el apartamento que le guste, o escríbanos por WhatsApp (<a href="https://wa.me/573042773864">+57 304 277 3864</a>) o por correo (<a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a>) con sus fechas. Confirmamos la disponibilidad y acordamos con usted los detalles de la estadía, en español o en inglés.'),
                  ('Tengo un apartamento en El Poblado. ¿Me lo pueden arrendar así?',
                   'Sí. Administramos apartamentos para sus dueños desde el 12% de los ingresos por renta + IVA para estancias de 30 noches o más, y el 17% + IVA para estancias cortas, sin costos iniciales. Vea la <a href="../administracion-de-propiedades-el-poblado/">administración de propiedades en El Poblado</a>.')]),
 },
 'Envigado': {
  'slug': 'envigado',
  'en': dict(title='Furnished Apartments for Rent in Envigado, Medellín',
             desc='Furnished apartments for rent in Envigado, next to Medellín: {N} listed by the month or by the night, with live prices. Book direct by email or WhatsApp.',
             h1='Furnished apartments for rent in Envigado',
             crumb='Envigado',
             lead='<strong>Looking for a furnished apartment for rent in Envigado, just south of Medellín? As of {AS_OF}, Medellín Concierge, {RATING}, has {N} furnished properties in Envigado listed: {N_MONTH} by the month (30 nights or more), from {MIN_MONTH} COP a month, and {N_SHORT} by the night, from {MIN_NIGHT} COP a night.</strong> We manage them from our office in El Poblado, a short drive away, so you book directly with the local team that looks after them. Ask about any of them by email or on WhatsApp, in English or Spanish.',
             wa_text='Hi! I’m looking for a furnished apartment in Envigado.',
             mail_subj='Furnished rental inquiry – Envigado',
             lt_h='Long-term rentals in Envigado (30+ nights)',
             lt_p='{N_MONTH} of the properties below can be rented long term, by the month (30 nights or more), from {MIN_MONTH} to {MAX_MONTH} COP a month, direct from the team that manages them. Email <a href="{MAIL}">sales@medellinconcierge.net</a> with your move-in date and how many months you need, and we confirm the monthly price in writing. More areas: <a href="../monthly-rentals-medellin/">long-term rentals in Medellín</a>.',
             cta_all='See all rentals in Medellín',
             list_h='Furnished apartments in Envigado available now',
             list_intro='As of {AS_OF}: {N} furnished properties in Envigado. Prices are in Colombian pesos, plus a one-time cleaning fee. Tap “Ask about” and tell us your dates; for live availability and our other areas, see <a href="../rentals/">all our furnished rentals in Medellín</a>.',
             prose='''
      <h2>What is it like to live in Envigado?</h2>
      <p><strong>Envigado is a quieter, more residential municipality just south of Medellín, with its own centre, park and markets, and Metro Line A to El Poblado without changing lines.</strong> Envigado is a separate municipality just south of Medellín and part of the Valle de Aburrá metropolitan area (<a href="https://www.lafm.com.co/colombia/envigado-dijo-si-al-area-metropolitana">La FM</a>); in practice the two cities run into each other. It has its own centre, main park, markets and services, and many parts of it feel like a small town inside the metropolitan area. It is generally less touristic than El Poblado, which is exactly why many people who come to live and work for a while choose it.</p>
      <p><strong>Getting around:</strong> Metro Line A runs south through Ayurá and Envigado stations, so you reach Poblado station in a few stops without changing lines (<a href="https://www.metrodemedellin.gov.co/en/users/integrated-system/line-a">Metro de Medellín, Line A</a>). Parts of Envigado are flat and walkable and others climb the hillside, where most people use taxis or ride apps, so ask us how far an apartment is from the station and from the shops you will use every day.</p>
      <h2>Is Envigado or El Poblado better for a stay in Medellín?</h2>
      <p><strong>Envigado suits quiet nights, working from home and everyday local life; El Poblado suits first-time visitors who want cafés, coworking and nightlife on foot.</strong></p>
      <ul><li><strong>Choose Envigado if you</strong> want quiet nights, room to work from home, local restaurants and markets, and everyday life more than nightlife: remote workers, families and people trying the area before a move.</li><li><strong>Choose El Poblado if you</strong> are new to Medellín, want to walk to cafés, coworking spaces and restaurants, and go out often. See our <a href="../rentals/el-poblado/">furnished apartments for rent in El Poblado</a>.</li></ul>
      <p>Because Envigado lies south of Medellín, the trip to the city’s main sights is longer. Our guide <a href="../blog/where-to-stay-in-medellin-for-a-month.html">El Poblado vs Laureles vs Envigado for a month-long stay</a> compares the three areas in detail.</p>
      <h2>Can I rent a furnished apartment in Envigado by the month or by the night?</h2>
      <p><strong>Both: as of {AS_OF}, {N_MONTH} of our Envigado properties rent by the month (30 nights or more), from {MIN_MONTH} COP a month, and {N_SHORT} by the night, from {MIN_NIGHT} COP a night.</strong></p>
      <p><strong>By the month (30 nights or more).</strong> As of {AS_OF}, our {N_MONTH} monthly properties in Envigado run from {MIN_MONTH} to {MAX_MONTH} COP a month, depending on the size and the type of home, plus a one-time cleaning fee. See every monthly apartment in the city on our <a href="../monthly-rentals-medellin/">monthly rentals in Medellín</a> page. For a monthly stay, get a clear written agreement; our guide to <a href="../blog/rent-furnished-apartment-medellin-without-fiador.html">renting a furnished apartment in Medellín without a fiador</a> explains what to check.</p>
      <p><strong>By the night.</strong> For a few nights or a couple of weeks, {N_SHORT} Envigado apartments are offered by the night, from {MIN_NIGHT} COP a night. Short stays are tourist rentals: in Colombia they need a Registro Nacional de Turismo (RNT), and foreign guests are reported to Migración Colombia through SIRE, which we handle as the property manager (as of November 2026).</p>
      <h2>How do I rent a furnished apartment in Envigado?</h2>
      <p><strong>Email sales@medellinconcierge.net or message us on WhatsApp with your dates, number of guests and budget; we confirm availability and the price in writing and coordinate your check-in.</strong></p>
      <ol><li><strong>Pick a property</strong> from the list above, or tell us what you need: bedrooms, dates and budget.</li><li><strong>Email us or ask on WhatsApp.</strong> We confirm availability for your dates and answer your questions about the apartment, the building and the street.</li><li><strong>Agree the stay in writing.</strong> Dates, price, what is included and the house rules.</li><li><strong>Move in.</strong> Our team coordinates your check-in, and guests can reach us 24/7 during the stay.</li></ol>
      <h2>What should I check before renting an apartment in Envigado?</h2>
      <p><strong>Check whether the property is in a flat part or up the hill and how far it is from the Metro, the total price and what it includes, the RNT for short stays, and get the dates and rules in writing.</strong></p>
      <ul><li><strong>Ask where exactly the property is.</strong> Whether it is in a flat part or up the hill, and how far it is from the Metro, supermarkets and the main park.</li><li><strong>Know the total price.</strong> Ask what it includes (for example utilities, internet and cleaning) and whether anything is charged on top.</li><li><strong>For short stays, check the RNT.</strong> Ask for the listing’s RNT number and look it up on the <a href="https://rnt.confecamaras.co/">public RNT system</a>.</li><li><strong>Get the dates and rules in writing,</strong> including check-in and check-out times and the building’s rules.</li></ul>
      <p>Rules for tourist rentals can change; this reflects how things stand as of November 2026.</p>''',
             faq=[('How much does a furnished apartment in Envigado cost per month?',
                   'In our listings, as of {AS_OF}, furnished monthly rentals in Envigado run from {MIN_MONTH} to {MAX_MONTH} COP a month, depending on the size and the type of home, plus a one-time cleaning fee. Each property on this page shows its current price.'),
                  ('Is Envigado part of Medellín?',
                   'No. Envigado is a separate municipality just south of Medellín, part of the Valle de Aburrá metropolitan area, and the two cities run into each other. Metro Line A connects it with El Poblado and the rest of Medellín.'),
                  ('Is Envigado a good area to stay in Medellín?',
                   'Yes, if you want a quieter, residential base: Envigado has its own centre, park and markets, is less touristic than El Poblado and has Metro Line A to El Poblado without changing lines. It suits remote workers, families and people trying the area before a move; if you want nightlife on foot, El Poblado fits better.'),
                  ('Is Envigado close to the Metro?',
                   'Metro Line A has two stations in Envigado, Ayurá and Envigado, a few stops from Poblado station without changing lines. Parts of Envigado are up the hillside, so ask us how far the apartment you like is from the station.'),
                  ('Can I rent an apartment in Envigado for a few nights?',
                   'Yes. As of {AS_OF}, {N_SHORT} of our Envigado apartments are offered by the night, from {MIN_NIGHT} COP a night. Short stays are tourist rentals and need an RNT, which we handle for the apartments we manage (as of November 2026).'),
                  ('Can I ask about an apartment by email instead of WhatsApp?',
                   'Yes. Email <a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a> with your dates, the number of guests and your budget, or use the email button on any listing so the apartment is named for you. We answer in English or Spanish and confirm availability and the price in writing.'),
                  ('Do I need a fiador or a deposit?',
                   'Requirements depend on the apartment and the type of stay, so ask us for the exact conditions of the one you like before you book. Our guide to <a href="../blog/rent-furnished-apartment-medellin-without-fiador.html">renting without a fiador</a> explains the usual alternatives (general information, not legal advice).'),
                  ('I own a property in Envigado. Can you rent it out like these?',
                   'Yes. We manage properties for their owners from 12% of rental income + IVA for stays of 30 nights or more and 17% + IVA for short stays, with no upfront fees. See <a href="../property-management-envigado/">property management in Envigado</a>.')]),
  'es': dict(title='Apartamentos amoblados en arriendo en Envigado',
             desc='Apartamentos amoblados en arriendo en Envigado, al lado de Medellín: {N} por meses o por noches, con precios en vivo. Reserve directo por correo o WhatsApp.',
             h1='Apartamentos amoblados en arriendo en Envigado',
             crumb='Envigado',
             lead='<strong>¿Busca un apartamento amoblado en arriendo en Envigado, al sur de Medellín? Al {AS_OF}, Medellín Concierge, con {RATING}, tiene {N} propiedades amobladas disponibles en Envigado: {N_MONTH} por meses (desde 30 noches), desde {MIN_MONTH} COP al mes, y {N_SHORT} por noches, desde {MIN_NIGHT} COP la noche.</strong> Las administramos desde nuestra oficina en El Poblado, a pocos minutos, así que usted reserva directo con el equipo local que las cuida. Pregúntenos por cualquiera por correo o por WhatsApp, en español o en inglés.',
             wa_text='¡Hola! Estoy buscando un apartamento amoblado en Envigado.',
             mail_subj='Consulta arriendo amoblado – Envigado',
             lt_h='Arriendo de apartamento amoblado en Envigado por meses',
             lt_p='{N_MONTH} de las propiedades de esta lista se arriendan por meses (desde 30 noches), entre {MIN_MONTH} y {MAX_MONTH} COP al mes, directo con el equipo que las administra. Escriba a <a href="{MAIL}">sales@medellinconcierge.net</a> con su fecha de llegada y cuántos meses necesita, y le confirmamos el precio mensual por escrito. Otras zonas: <a href="../arriendos-por-meses-medellin/">arriendos amoblados por meses en Medellín</a>.',
             cta_all='Ver todos los arriendos en Medellín',
             list_h='Apartamentos amoblados en Envigado disponibles hoy',
             list_intro='Al {AS_OF}: {N} propiedades amobladas en Envigado. Precios en pesos colombianos, más una tarifa de aseo única. Toque «Preguntar por» y díganos sus fechas; para la disponibilidad en vivo y nuestras otras zonas, vea <a href="../arriendos/">todos nuestros arriendos amoblados en Medellín</a>.',
             prose='''
      <h2>¿Cómo es vivir en Envigado?</h2>
      <p><strong>Envigado es un municipio más tranquilo y residencial, pegado a Medellín por el sur, con su propio centro, parque y mercados, y con la Línea A del Metro hasta El Poblado sin transbordos.</strong> Envigado es un municipio aparte, pegado a Medellín por el sur, que hace parte del área metropolitana del Valle de Aburrá (<a href="https://www.lafm.com.co/colombia/envigado-dijo-si-al-area-metropolitana">La FM</a>); en el día a día las dos ciudades se confunden. Tiene su propio centro, parque principal, plazas de mercado y servicios, y muchas de sus zonas se sienten como un pueblo dentro del área metropolitana. En general es menos turístico que El Poblado, y justamente por eso lo eligen muchos de quienes vienen a vivir y trabajar una temporada.</p>
      <p><strong>Cómo moverse:</strong> la Línea A del Metro sigue hacia el sur por las estaciones Ayurá y Envigado, así que llega a la estación Poblado en pocas paradas y sin transbordos (<a href="https://www.metrodemedellin.gov.co/en/users/integrated-system/line-a">Metro de Medellín, Línea A</a>). Una parte de Envigado es plana y se camina fácil, y otra sube por la loma, donde la mayoría se mueve en taxi o en aplicaciones; pregúntenos qué tan lejos queda el apartamento de la estación y de los lugares a los que irá a diario.</p>
      <h2>¿Qué es mejor para quedarse: Envigado o El Poblado?</h2>
      <p><strong>Envigado le sirve si quiere noches tranquilas, trabajar desde la casa y vida de barrio; El Poblado, si viene por primera vez y quiere cafés, coworking y rumba a pie.</strong></p>
      <ul><li><strong>Escoja Envigado si</strong> quiere noches tranquilas, espacio para trabajar desde la casa, restaurantes y mercados de barrio, y vida de todos los días más que rumba: personas que trabajan en remoto, familias y quienes vienen a conocer la zona antes de mudarse.</li><li><strong>Escoja El Poblado si</strong> es nuevo en Medellín, quiere ir a pie a cafés, espacios de coworking y restaurantes, y sale seguido. Vea nuestros <a href="../arriendos/el-poblado/">apartamentos amoblados en arriendo en El Poblado</a>.</li></ul>
      <p>Como Envigado queda al sur de Medellín, el trayecto a los principales sitios turísticos es más largo. Nuestra guía <a href="../blog/where-to-stay-in-medellin-for-a-month.html">El Poblado, Laureles o Envigado para quedarse un mes</a> compara las tres zonas a fondo.</p>
      <h2>¿Se puede arrendar un apartamento amoblado en Envigado por meses o por noches?</h2>
      <p><strong>Las dos cosas: al {AS_OF}, {N_MONTH} de nuestras propiedades en Envigado se arriendan por meses (desde 30 noches), desde {MIN_MONTH} COP al mes, y {N_SHORT} por noches, desde {MIN_NIGHT} COP la noche.</strong></p>
      <p><strong>Por meses (desde 30 noches).</strong> Al {AS_OF}, nuestras {N_MONTH} propiedades por meses en Envigado van desde {MIN_MONTH} hasta {MAX_MONTH} COP al mes, según el tamaño y el tipo de vivienda, más una tarifa de aseo única. Vea todos los apartamentos por meses de la ciudad en nuestra página de <a href="../arriendos-por-meses-medellin/">arriendos por meses en Medellín</a>. Si arrienda por meses, pida un acuerdo claro por escrito; nuestra guía de <a href="../blog/rent-furnished-apartment-medellin-without-fiador.html">arriendo amoblado en Medellín sin fiador</a> explica qué revisar.</p>
      <p><strong>Por noches.</strong> Para unas noches o un par de semanas, {N_SHORT} apartamentos en Envigado se arriendan por noches, desde {MIN_NIGHT} COP la noche. La estancia corta es vivienda turística: en Colombia exige el Registro Nacional de Turismo (RNT), y los huéspedes extranjeros se reportan a Migración Colombia por SIRE, algo que gestionamos nosotros como administradores (a noviembre de 2026).</p>
      <h2>¿Cómo arriendo un apartamento amoblado en Envigado?</h2>
      <p><strong>Escríbanos a sales@medellinconcierge.net o por WhatsApp con sus fechas, cuántas personas son y su presupuesto; le confirmamos por escrito la disponibilidad y el precio y coordinamos su llegada.</strong></p>
      <ol><li><strong>Escoja una propiedad</strong> de la lista de arriba, o díganos qué necesita: habitaciones, fechas y presupuesto.</li><li><strong>Escríbanos por correo o por WhatsApp.</strong> Confirmamos la disponibilidad para sus fechas y le resolvemos las dudas sobre el apartamento, el edificio y la cuadra.</li><li><strong>Deje la estadía por escrito.</strong> Fechas, precio, qué incluye y las normas de la casa.</li><li><strong>Instálese.</strong> Nuestro equipo coordina su llegada, y durante la estadía nos encuentra 24/7.</li></ol>
      <h2>¿Qué revisar antes de arrendar un apartamento en Envigado?</h2>
      <p><strong>Revise si queda en la parte plana o loma arriba y qué tan lejos está del Metro, el precio total y lo que incluye, el RNT si es por noches, y deje fechas y reglas por escrito.</strong></p>
      <ul><li><strong>Pregunte dónde queda exactamente.</strong> Si está en la parte plana o loma arriba, y qué tan lejos queda del Metro, del supermercado y del parque principal.</li><li><strong>Tenga claro el precio total.</strong> Pregunte qué incluye (por ejemplo servicios públicos, internet y aseo) y si se cobra algo aparte.</li><li><strong>Si es por noches, verifique el RNT.</strong> Pida el número de RNT del anuncio y consúltelo en el <a href="https://rnt.confecamaras.co/">sistema público del RNT</a>.</li><li><strong>Deje por escrito fechas y reglas,</strong> incluidos los horarios de llegada y salida y las normas del edificio.</li></ul>
      <p>Las normas de la vivienda turística pueden cambiar; esto refleja cómo están las cosas a noviembre de 2026.</p>''',
             faq=[('¿Cuánto cuesta un apartamento amoblado en Envigado por mes?',
                   'En nuestras propiedades, al {AS_OF}, los arriendos amoblados por meses en Envigado van desde {MIN_MONTH} hasta {MAX_MONTH} COP al mes, según el tamaño y el tipo de vivienda, más una tarifa de aseo única. Cada propiedad de esta página muestra su precio actual.'),
                  ('¿Envigado hace parte de Medellín?',
                   'No. Envigado es un municipio aparte, al sur de Medellín, que hace parte del área metropolitana del Valle de Aburrá, y las dos ciudades se confunden. La Línea A del Metro lo conecta con El Poblado y el resto de Medellín.'),
                  ('¿Envigado es una buena zona para quedarse en Medellín?',
                   'Sí, si busca una base más tranquila y residencial: Envigado tiene su propio centro, parque y mercados, es menos turístico que El Poblado y tiene la Línea A del Metro hasta El Poblado sin transbordos. Les sirve a quienes trabajan en remoto, a familias y a quienes vienen a conocer la zona antes de mudarse; si quiere rumba a pie, le conviene más El Poblado.'),
                  ('¿Envigado queda cerca del Metro?',
                   'La Línea A del Metro tiene dos estaciones en Envigado, Ayurá y Envigado, a pocas paradas de la estación Poblado y sin transbordos. Parte de Envigado queda loma arriba, así que pregúntenos qué tan lejos queda de la estación el apartamento que le guste.'),
                  ('¿Puedo arrendar un apartamento en Envigado por unas noches?',
                   'Sí. Al {AS_OF}, {N_SHORT} de nuestros apartamentos en Envigado se arriendan por noches, desde {MIN_NIGHT} COP la noche. La estancia corta es vivienda turística y exige RNT, que gestionamos para los apartamentos que administramos (a noviembre de 2026).'),
                  ('¿Puedo preguntar por un apartamento por correo en vez de WhatsApp?',
                   'Sí. Escriba a <a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a> con sus fechas, cuántas personas son y su presupuesto, o use el botón de correo de cualquier propiedad para que el apartamento quede indicado. Respondemos en español o en inglés y le confirmamos por escrito la disponibilidad y el precio.'),
                  ('¿Necesito fiador o depósito?',
                   'Los requisitos dependen del apartamento y del tipo de estadía, así que pregúntenos las condiciones exactas del que le guste antes de reservar. Nuestra guía de <a href="../blog/rent-furnished-apartment-medellin-without-fiador.html">arriendo sin fiador</a> explica las alternativas usuales (información general, no asesoría legal).'),
                  ('Tengo una propiedad en Envigado. ¿Me la pueden arrendar así?',
                   'Sí. Administramos propiedades para sus dueños desde el 12% de los ingresos por renta + IVA para estancias de 30 noches o más, y el 17% + IVA para estancias cortas, sin costos iniciales. Vea la <a href="../administracion-de-propiedades-envigado/">administración de propiedades en Envigado</a>.')]),
 },
 'Laureles': {
  'slug': 'laureles',
  'only': 'long_term',   # the copy speaks of monthly stays only; {OTHER_NOTE} and 'no_other' FAQs follow the feed
  'en': dict(title='Furnished Apartments for Rent in Laureles, Medellín',
             desc='Furnished apartments for rent in Laureles, Medellín: {N} listed by the month, with live prices in pesos. Ask by email or WhatsApp and book direct.',
             h1='Furnished apartments for rent in Laureles',
             crumb='Laureles',
             lead='<strong>Looking for a furnished apartment for rent in Laureles, Medellín? As of {AS_OF}, Medellín Concierge, {RATING}, has {N} furnished apartments in Laureles listed by the month (30 nights or more), from {MIN_MONTH} to {MAX_MONTH} COP a month.</strong> We manage them from our office in El Poblado, so you deal directly with the local team that looks after them. Email us your dates, number of guests and budget, or ask on WhatsApp, in English or Spanish, and we confirm availability and the total price in writing.',
             wa_text='Hi! I’m looking for a furnished apartment in Laureles.',
             mail_subj='Furnished rental inquiry – Laureles',
             lt_h='Long-term rentals in Laureles, Medellín (30+ nights)',
             lt_p='Every apartment below is rented long term, by the month (30 nights or more), direct from the team that manages it. Email <a href="{MAIL}">sales@medellinconcierge.net</a> with your move-in date and how many months you need, and we confirm the monthly price in writing. More areas: <a href="../monthly-rentals-medellin/">long-term rentals in Medellín</a>.',
             cta_all='See all rentals in Medellín',
             list_h='Furnished apartments in Laureles available now',
             list_intro='As of {AS_OF}: {N} furnished apartments in Laureles, by the month. Prices are in Colombian pesos, plus a one-time cleaning fee. Email us or tap “Ask about” and tell us your dates; for live availability and our other areas, see <a href="../rentals/">all our furnished rentals in Medellín</a>.',
             other_none='We have no Laureles apartments by the night at the moment; for a few nights, see <a href="../rentals/">all our furnished apartments for rent in Medellín</a>.',
             other_some='For a few nights, see the Laureles apartments offered by the night on <a href="../rentals/">all our furnished rentals in Medellín</a>.',
             prose='''
      <h2>What is it like to live in Laureles, Medellín?</h2>
      <p><strong>Laureles is a flat, leafy, residential neighborhood west of the river, with a local feel, cafés and parks, and Metro Line B nearby.</strong> Laureles-Estadio lies west of the Medellín River. It is mostly flat, with tree-lined streets, circular avenues and lower buildings than El Poblado, and expat guides often recommend it for its residential, local feel, with plenty of cafés, restaurants and parks (<a href="https://medellinguru.com/guide-to-laureles/">Medellin Guru</a>). Because it is flat, many daily errands can be done on foot.</p>
      <p><strong>Getting around:</strong> Metro Line B serves the area, and Estadio station is close to the Unicentro and Obelisco shopping centres (<a href="https://metrodemedellin.gov.co/en/users/what-to-do-and-where-to-go-in-medellin/commercial-centers">Metro de Medellín</a>). Ask us how far an apartment is from the station and from the supermarket you would use every day.</p>
      <h2>Is Laureles or El Poblado better for a month in Medellín?</h2>
      <p><strong>Laureles suits a calm month of work and walking on flat streets; El Poblado suits first-time visitors who want the widest choice of restaurants, coworking and nightlife close by.</strong></p>
      <ul><li><strong>Choose Laureles if you</strong> want a residential neighborhood with a local feel, flat streets to walk and a calm place to work for a month or more: remote workers, slow travellers and people trying the city before a move.</li><li><strong>Choose El Poblado if you</strong> are new to Medellín and want the widest choice of restaurants, coworking spaces and nightlife close by. See our <a href="../rentals/el-poblado/">furnished apartments for rent in El Poblado</a>.</li></ul>
      <p>Our guide <a href="../blog/where-to-stay-in-medellin-for-a-month.html">El Poblado vs Laureles vs Envigado for a month-long stay</a> compares the areas in detail, and we also have <a href="../rentals/envigado/">furnished apartments for rent in Envigado</a>.</p>
      <h2>Can I rent a furnished apartment in Laureles by the month?</h2>
      <p><strong>Yes.</strong> As of {AS_OF}, our {N} furnished apartments in Laureles are offered by the month, from {MIN_MONTH} to {MAX_MONTH} COP a month depending on the size and the building, plus a one-time cleaning fee. Each listing shows its current price. {OTHER_NOTE} For every monthly apartment in the city, see <a href="../monthly-rentals-medellin/">monthly rentals in Medellín</a>.</p>
      <p>For a monthly stay, get a clear written agreement; our guide to <a href="../blog/rent-furnished-apartment-medellin-without-fiador.html">renting a furnished apartment in Medellín without a fiador</a> explains what to check.</p>
      <h2>How do I rent a furnished apartment in Laureles?</h2>
      <p><strong>Email sales@medellinconcierge.net or message us on WhatsApp with your dates, number of guests and budget; we confirm availability and the price in writing and coordinate your check-in.</strong></p>
      <ol><li><strong>Pick an apartment</strong> from the list above, or tell us what you need: bedrooms, dates and budget.</li><li><strong>Email us or ask on WhatsApp.</strong> Write to <a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a> with your dates, number of guests and budget. We confirm availability and answer your questions about the apartment, the building and the street.</li><li><strong>Agree the stay in writing.</strong> Dates, price, what is included and the house rules.</li><li><strong>Move in.</strong> Our team coordinates your check-in, and guests can reach us 24/7 during the stay.</li></ol>
      <h2>What should I check before renting an apartment in Laureles?</h2>
      <p><strong>Check which part of Laureles-Estadio it is in and how far from the Metro, the total price and what it includes, the workspace and internet if you work remotely, and get the dates and rules in writing.</strong></p>
      <ul><li><strong>Ask where exactly the apartment is:</strong> which part of Laureles-Estadio, and how far it is from the Metro and the shops.</li><li><strong>Know the total price.</strong> Ask what it includes (for example utilities, internet and cleaning) and whether anything is charged on top.</li><li><strong>Ask about the workspace and the internet</strong> if you will work from the apartment.</li><li><strong>Get the dates and rules in writing,</strong> including the building’s rules.</li></ul>''',
             faq=[('How much does a furnished apartment in Laureles cost per month?',
                   'In our listings, as of {AS_OF}, furnished monthly rentals in Laureles run from {MIN_MONTH} to {MAX_MONTH} COP a month, depending on the size and the building, plus a one-time cleaning fee. Each apartment on this page shows its current price.'),
                  ('Can I ask about a Laureles apartment by email?',
                   'Yes. Email <a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a> with your dates, the number of guests and your budget, or use the email button on a listing so the apartment is named for you. We answer in English or Spanish and confirm availability and the price in writing.'),
                  ('Is Laureles a good area for a stay of a month or more?',
                   'Many longer-stay guests choose it: it is mostly flat and residential, with plenty of cafés, restaurants and parks, and expat guides recommend it for its local feel. It has fewer tourists than El Poblado.'),
                  ('Is Laureles close to the Metro?',
                   'Metro Line B serves the area, and Estadio station is close to the Unicentro and Obelisco shopping centres. Ask us how far the apartment you like is from the station.'),
                  ('Do you have apartments in Laureles by the night?',
                   'Not at the moment: as of {AS_OF} our Laureles apartments are offered by the month (30 nights or more). For a few nights, see <a href="../rentals/">all our furnished rentals in Medellín</a>.', 'no_other'),
                  ('Do I need a fiador or a deposit?',
                   'Requirements depend on the apartment and the type of stay, so ask us for the exact conditions of the one you like before you book. Our guide to <a href="../blog/rent-furnished-apartment-medellin-without-fiador.html">renting without a fiador</a> explains the usual alternatives (general information, not legal advice).'),
                  ('I own an apartment in Laureles. Can you rent it out like these?',
                   'Yes. We manage apartments for their owners from 12% of rental income + IVA for stays of 30 nights or more and 17% + IVA for short stays, with no upfront fees. See <a href="../property-management-laureles/">property management in Laureles</a>.')]),
  'es': dict(title='Apartamentos amoblados en arriendo en Laureles',
             desc='Apartamentos amoblados en arriendo en Laureles, Medellín: {N} por meses, con precios en vivo en pesos. Escríbanos por correo o WhatsApp y reserve directo.',
             h1='Apartamentos amoblados en arriendo en Laureles',
             crumb='Laureles',
             lead='<strong>¿Busca un apartamento amoblado en arriendo en Laureles, Medellín? Al {AS_OF}, Medellín Concierge, con {RATING}, tiene {N} apartamentos amoblados en Laureles por meses (desde 30 noches), entre {MIN_MONTH} y {MAX_MONTH} COP al mes.</strong> Los administramos desde nuestra oficina en El Poblado, así que usted trata directo con el equipo local que los cuida. Escríbanos por correo con sus fechas, cuántas personas son y su presupuesto, o pregúntenos por WhatsApp, en español o en inglés, y le confirmamos por escrito la disponibilidad y el precio total.',
             wa_text='¡Hola! Estoy buscando un apartamento amoblado en Laureles.',
             mail_subj='Consulta arriendo amoblado – Laureles',
             lt_h='Arriendo de apartamento amoblado en Laureles, Medellín, por meses',
             lt_p='Todos los apartamentos de esta lista se arriendan por meses (desde 30 noches), directo con el equipo que los administra. Escriba a <a href="{MAIL}">sales@medellinconcierge.net</a> con su fecha de llegada y cuántos meses necesita, y le confirmamos el precio mensual por escrito. Otras zonas: <a href="../arriendos-por-meses-medellin/">arriendos amoblados por meses en Medellín</a>.',
             cta_all='Ver todos los arriendos en Medellín',
             list_h='Apartamentos amoblados en Laureles disponibles hoy',
             list_intro='Al {AS_OF}: {N} apartamentos amoblados en Laureles, por meses. Precios en pesos colombianos, más una tarifa de aseo única. Escríbanos o toque «Preguntar por» y díganos sus fechas; para la disponibilidad en vivo y nuestras otras zonas, vea <a href="../arriendos/">todos nuestros arriendos amoblados en Medellín</a>.',
             other_none='Por ahora no tenemos apartamentos en Laureles por noches; para pocas noches, vea <a href="../arriendos/">todos nuestros apartamentos amoblados en arriendo en Medellín</a>.',
             other_some='Para pocas noches, vea los apartamentos en Laureles por noches en <a href="../arriendos/">todos nuestros arriendos amoblados en Medellín</a>.',
             prose='''
      <h2>¿Cómo es vivir en Laureles, Medellín?</h2>
      <p><strong>Laureles es un barrio plano, arborizado y residencial al occidente del río, con ambiente de barrio, cafés y parques, y con la Línea B del Metro cerca.</strong> Laureles-Estadio queda al occidente del río Medellín. Es mayormente plano, con calles arborizadas, circulares y edificios más bajos que en El Poblado, y las guías para extranjeros lo recomiendan por su ambiente residencial y de barrio, con muchos cafés, restaurantes y parques (<a href="https://medellinguru.com/guide-to-laureles/">Medellin Guru</a>). Como es plano, muchas vueltas del día a día se hacen a pie.</p>
      <p><strong>Cómo moverse:</strong> la Línea B del Metro pasa por la zona y la estación Estadio queda cerca de los centros comerciales Unicentro y Obelisco (<a href="https://metrodemedellin.gov.co/en/users/what-to-do-and-where-to-go-in-medellin/commercial-centers">Metro de Medellín</a>). Pregúntenos qué tan lejos queda el apartamento de la estación y del supermercado que usaría a diario.</p>
      <h2>¿Qué es mejor para pasar un mes: Laureles o El Poblado?</h2>
      <p><strong>Laureles le sirve para un mes tranquilo de trabajo y caminatas por calles planas; El Poblado, si viene por primera vez y quiere tener cerca la mayor oferta de restaurantes, coworking y rumba.</strong></p>
      <ul><li><strong>Escoja Laureles si</strong> quiere un barrio residencial con ambiente local, calles planas para caminar y un lugar tranquilo para trabajar durante un mes o más: personas que trabajan en remoto, que viajan sin afán o que vienen a probar la ciudad antes de mudarse.</li><li><strong>Escoja El Poblado si</strong> es su primera vez en Medellín y quiere tener cerca la mayor oferta de restaurantes, coworkings y vida nocturna. Vea nuestros <a href="../arriendos/el-poblado/">apartamentos amoblados en arriendo en El Poblado</a>.</li></ul>
      <p>Nuestra guía <a href="../blog/where-to-stay-in-medellin-for-a-month.html">El Poblado, Laureles o Envigado para quedarse un mes</a> compara las zonas a fondo, y también tenemos <a href="../arriendos/envigado/">apartamentos amoblados en arriendo en Envigado</a>.</p>
      <h2>¿Se puede arrendar un apartamento amoblado en Laureles por meses?</h2>
      <p><strong>Sí.</strong> Al {AS_OF}, nuestros {N} apartamentos amoblados en Laureles se arriendan por meses, entre {MIN_MONTH} y {MAX_MONTH} COP al mes según el tamaño y el edificio, más una tarifa de aseo única. Cada propiedad muestra su precio actual. {OTHER_NOTE} Para ver todos los que se arriendan por meses en la ciudad, vea <a href="../arriendos-por-meses-medellin/">apartamentos amoblados por meses en Medellín</a>.</p>
      <p>Si arrienda por meses, pida un acuerdo claro por escrito; nuestra guía de <a href="../blog/rent-furnished-apartment-medellin-without-fiador.html">arriendo amoblado en Medellín sin fiador</a> explica qué revisar.</p>
      <h2>¿Cómo arriendo un apartamento amoblado en Laureles?</h2>
      <p><strong>Escríbanos a sales@medellinconcierge.net o por WhatsApp con sus fechas, cuántas personas son y su presupuesto; le confirmamos por escrito la disponibilidad y el precio y coordinamos su llegada.</strong></p>
      <ol><li><strong>Escoja un apartamento</strong> de la lista de arriba, o díganos qué necesita: habitaciones, fechas y presupuesto.</li><li><strong>Escríbanos por correo o por WhatsApp.</strong> Envíe sus fechas, cuántas personas son y su presupuesto a <a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a>. Confirmamos la disponibilidad y le resolvemos las dudas sobre el apartamento, el edificio y la cuadra.</li><li><strong>Deje la estadía por escrito.</strong> Fechas, precio, qué incluye y las normas de la casa.</li><li><strong>Instálese.</strong> Nuestro equipo coordina su llegada, y durante la estadía nos encuentra 24/7.</li></ol>
      <h2>¿Qué revisar antes de arrendar un apartamento en Laureles?</h2>
      <p><strong>Revise en qué parte de Laureles-Estadio queda y qué tan lejos del Metro, el precio total y lo que incluye, el espacio de trabajo y el internet si trabaja en remoto, y deje fechas y reglas por escrito.</strong></p>
      <ul><li><strong>Pregunte dónde queda exactamente:</strong> en qué parte de Laureles-Estadio y qué tan lejos del Metro y del comercio.</li><li><strong>Tenga claro el precio total.</strong> Pregunte qué incluye (por ejemplo servicios públicos, internet y aseo) y si se cobra algo aparte.</li><li><strong>Si va a trabajar desde el apartamento,</strong> pregunte por el espacio de trabajo y el internet.</li><li><strong>Deje por escrito fechas y reglas,</strong> incluido el reglamento del edificio.</li></ul>''',
             faq=[('¿Cuánto cuesta un apartamento amoblado en Laureles al mes?',
                   'En nuestras propiedades, al {AS_OF}, los arriendos amoblados por meses en Laureles van de {MIN_MONTH} a {MAX_MONTH} COP al mes, según el tamaño y el edificio, más una tarifa de aseo única. Cada apartamento de esta página muestra su precio actual.'),
                  ('¿Puedo preguntar por un apartamento en Laureles por correo?',
                   'Sí. Escriba a <a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a> con sus fechas, cuántas personas son y su presupuesto, o use el botón de correo de la propiedad para que el apartamento quede indicado. Respondemos en español o en inglés y le confirmamos por escrito la disponibilidad y el precio.'),
                  ('¿Laureles es buen sector para quedarse un mes o más?',
                   'Muchos huéspedes de estadías largas lo escogen: es mayormente plano y residencial, con muchos cafés, restaurantes y parques, y las guías para extranjeros lo recomiendan por su ambiente de barrio. Tiene menos turistas que El Poblado.'),
                  ('¿Laureles queda cerca del Metro?',
                   'La Línea B del Metro pasa por la zona y la estación Estadio queda cerca de los centros comerciales Unicentro y Obelisco. Pregúntenos qué tan lejos queda de la estación el apartamento que le guste.'),
                  ('¿Tienen apartamentos amoblados en Laureles por días?',
                   'Por ahora no: al {AS_OF} nuestros apartamentos en Laureles se arriendan por meses (desde 30 noches). Para pocas noches, vea <a href="../arriendos/">todos nuestros arriendos amoblados en Medellín</a>.', 'no_other'),
                  ('¿Necesito fiador o depósito?',
                   'Los requisitos dependen del apartamento y del tipo de estadía, así que pregúntenos las condiciones exactas del que le guste antes de reservar. Nuestra guía de <a href="../blog/rent-furnished-apartment-medellin-without-fiador.html">arriendo sin fiador</a> explica las alternativas usuales (información general, no asesoría legal).'),
                  ('Tengo un apartamento en Laureles. ¿Me lo pueden arrendar así?',
                   'Sí. Administramos apartamentos para sus dueños desde el 12% de los ingresos por renta + IVA para estancias de 30 noches o más, y el 17% + IVA para estancias cortas, sin costos iniciales. Vea la <a href="../administracion-de-propiedades-laureles/">administración de propiedades en Laureles</a>.')]),
 },
 'Sabaneta': {
  'slug': 'sabaneta',
  'only': 'short_term',
  'en': dict(title='Furnished Apartments for Rent in Sabaneta, Colombia',
             desc='Furnished apartments for rent in Sabaneta, just south of Medellín: {N} listed by the night, with live prices. Ask by email or WhatsApp and book direct.',
             h1='Furnished apartments for rent in Sabaneta',
             crumb='Sabaneta',
             lead='<strong>Looking for a furnished apartment for rent in Sabaneta, just south of Medellín? As of {AS_OF}, Medellín Concierge, {RATING}, has {N} furnished apartments in Sabaneta listed by the night, from {MIN_NIGHT} COP a night.</strong> We manage them ourselves, so you book directly with the local team that looks after them. Email us your dates and number of guests, or ask on WhatsApp, in English or Spanish, and we confirm availability and the total price in writing.',
             wa_text='Hi! I’m looking for a furnished apartment in Sabaneta.',
             mail_subj='Furnished rental inquiry – Sabaneta',
             cta_all='See all rentals in Medellín',
             list_h='Furnished apartments in Sabaneta available now',
             list_intro='As of {AS_OF}: {N} furnished apartments in Sabaneta, by the night. Prices are in Colombian pesos, plus a one-time cleaning fee. Email us or tap “Ask about” and tell us your dates; for live availability and our other areas, see <a href="../rentals/">all our furnished rentals in Medellín</a>.',
             other_none='We have no Sabaneta apartment listed by the month at the moment. If you need 30 nights or more, email <a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a> with your dates and we tell you what is available, or see our <a href="../monthly-rentals-medellin/">monthly rentals in Medellín</a>.',
             other_some='For 30 nights or more, see the Sabaneta apartments offered by the month on our <a href="../monthly-rentals-medellin/">monthly rentals in Medellín</a> page.',
             prose='''
      <h2>What is it like to stay in Sabaneta?</h2>
      <p><strong>Sabaneta is a small, calm, residential municipality south of Envigado, with its own main park and a direct Metro Line A ride into Medellín.</strong> Sabaneta is a separate municipality in the south of the Valle de Aburrá, next to Envigado, and is often described as the smallest municipality in Colombia by area (<a href="https://www.bluradio.com/turismo/el-municipio-mas-pequeno-de-colombia-esta-en-antioquia-y-tiene-planes-imperdibles-so35">Blu Radio</a>). It is compact and residential, with its own main park and local life, and quieter than El Poblado.</p>
      <p><strong>Getting around:</strong> Sabaneta station on Metro Line A sits between Itagüí and La Estrella, so you ride north to Poblado station and the rest of Medellín without changing lines (<a href="https://en.wikipedia.org/wiki/Sabaneta_station">Sabaneta station</a>; <a href="https://www.metrodemedellin.gov.co/en/users/integrated-system/line-a">Metro de Medellín, Line A</a>). Ask us how far an apartment is from the station and from the main park.</p>
      <h2>Is Sabaneta, Envigado or El Poblado better for your stay?</h2>
      <p><strong>Sabaneta suits a quiet base with a direct Metro ride; Envigado and El Poblado are closer in, and El Poblado has the most restaurants and nightlife.</strong></p>
      <ul><li><strong>Choose Sabaneta if you</strong> want a calm, residential base with a direct Metro ride into Medellín: families, remote workers and people visiting relatives or getting to know the south of the valley. Because it lies south of Envigado, the trip to El Poblado and the city centre is longer.</li><li><strong>Prefer to be closer in?</strong> See our <a href="../rentals/envigado/">furnished apartments for rent in Envigado</a> or <a href="../rentals/el-poblado/">in El Poblado</a>.</li></ul>
      <h2>Can I rent a furnished apartment in Sabaneta by the night or by the month?</h2>
      <p><strong>As of {AS_OF}, our {N} Sabaneta apartments rent by the night, from {MIN_NIGHT} COP a night; ask us about monthly stays.</strong></p>
      <p><strong>By the night.</strong> As of {AS_OF}, our {N} Sabaneta apartments are offered by the night, from {MIN_NIGHT} COP a night, plus a one-time cleaning fee. Short stays are tourist rentals: in Colombia they need a Registro Nacional de Turismo (RNT), and foreign guests are reported to Migración Colombia through SIRE, which we handle as the property manager (as of November 2026).</p>
      <p><strong>By the month.</strong> {OTHER_NOTE}</p>
      <h2>How do I rent a furnished apartment in Sabaneta?</h2>
      <p><strong>Email sales@medellinconcierge.net or message us on WhatsApp with your dates and number of guests; we confirm availability and the price in writing and coordinate your check-in.</strong></p>
      <ol><li><strong>Pick an apartment</strong> from the list above, or tell us your dates and how many guests.</li><li><strong>Email us or ask on WhatsApp.</strong> Write to <a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a> with your dates and number of guests. We confirm availability and answer your questions about the apartment, the building and the street.</li><li><strong>Agree the stay in writing.</strong> Dates, price, what is included and the house rules.</li><li><strong>Move in.</strong> Our team coordinates your check-in, and guests can reach us 24/7 during the stay.</li></ol>
      <h2>What should I check before renting an apartment in Sabaneta?</h2>
      <p><strong>Check how far it is from Sabaneta station and the main park, the total price including the cleaning fee, the listing’s RNT, and get the dates and building rules in writing.</strong></p>
      <ul><li><strong>Ask where exactly the apartment is</strong> and how far it is from Sabaneta station and the main park.</li><li><strong>Know the total price for your dates,</strong> including the cleaning fee.</li><li><strong>Check the RNT.</strong> Ask for the listing’s RNT number and look it up on the <a href="https://rnt.confecamaras.co/">public RNT system</a>.</li><li><strong>Get the dates and the building’s rules in writing,</strong> including check-in and check-out times.</li></ul>
      <p>Rules for tourist rentals can change; this reflects how things stand as of November 2026.</p>''',
             faq=[('How much does a furnished apartment in Sabaneta cost per night?',
                   'In our listings, as of {AS_OF}, furnished apartments in Sabaneta start from {MIN_NIGHT} COP a night, plus a one-time cleaning fee. Each apartment on this page shows its current price.'),
                  ('Can I ask about a Sabaneta apartment by email?',
                   'Yes. Email <a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a> with your dates and the number of guests, or use the email button on a listing so the apartment is named for you. We answer in English or Spanish and confirm availability and the price in writing.'),
                  ('Is Sabaneta part of Medellín?',
                   'No. Sabaneta is a separate municipality in the south of the Valle de Aburrá, next to Envigado. Metro Line A connects it with El Poblado and the rest of Medellín.'),
                  ('Is Sabaneta a good area to stay in?',
                   'Yes, for a calm, residential base: Sabaneta is small, has its own main park and a direct Metro Line A ride to El Poblado and the rest of Medellín. The trade-off is distance: the trip to El Poblado and the city centre is longer than from Envigado.'),
                  ('Is Sabaneta on the Metro?',
                   'Yes. Sabaneta station is on Metro Line A, between Itagüí and La Estrella, with a direct ride north to Poblado station.'),
                  ('Can I rent a furnished apartment in Sabaneta by the month?',
                   'As of {AS_OF} our Sabaneta apartments are listed by the night. Email us your dates for a stay of 30 nights or more and we tell you what is available, or see our <a href="../monthly-rentals-medellin/">monthly rentals in Medellín</a>.', 'no_other'),
                  ('I own an apartment in Sabaneta. Can you rent it out like these?',
                   'Yes. We manage apartments for their owners from 17% of rental income + IVA for short stays and 12% + IVA for stays of 30 nights or more, with no upfront fees. See <a href="../property-management-sabaneta/">property management in Sabaneta</a>.')]),
  'es': dict(title='Apartamentos amoblados en arriendo en Sabaneta',
             desc='Apartamentos amoblados en Sabaneta, Antioquia: {N} en arriendo por días, con precios en vivo. Escríbanos por correo o WhatsApp y reserve directo.',
             h1='Apartamentos amoblados en arriendo en Sabaneta',
             crumb='Sabaneta',
             lead='<strong>¿Busca un apartamento amoblado en arriendo en Sabaneta, Antioquia? Al {AS_OF}, Medellín Concierge, con {RATING}, tiene {N} apartamentos amoblados en Sabaneta por días, desde {MIN_NIGHT} COP la noche.</strong> Los administramos nosotros mismos, así que usted reserva directo con el equipo local que los cuida. Escríbanos por correo con sus fechas y cuántas personas son, o pregúntenos por WhatsApp, y le confirmamos por escrito la disponibilidad y el precio total.',
             wa_text='¡Hola! Estoy buscando un apartamento amoblado en Sabaneta.',
             mail_subj='Consulta arriendo amoblado – Sabaneta',
             cta_all='Ver todos los arriendos en Medellín',
             list_h='Apartamentos amoblados en Sabaneta disponibles hoy',
             list_intro='Al {AS_OF}: {N} apartamentos amoblados en Sabaneta, por días. Precios en pesos colombianos, más una tarifa de aseo única. Escríbanos o toque «Preguntar por» y díganos sus fechas; para la disponibilidad en vivo y nuestras otras zonas, vea <a href="../arriendos/">todos nuestros arriendos amoblados en Medellín</a>.',
             other_none='Por ahora no tenemos un apartamento en Sabaneta publicado por meses. Si necesita 30 noches o más, escriba a <a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a> con sus fechas y le decimos qué hay disponible, o vea nuestros <a href="../arriendos-por-meses-medellin/">apartamentos amoblados por meses en Medellín</a>.',
             other_some='Para 30 noches o más, vea los apartamentos en Sabaneta por meses en nuestra página de <a href="../arriendos-por-meses-medellin/">apartamentos amoblados por meses en Medellín</a>.',
             prose='''
      <h2>¿Cómo es quedarse en Sabaneta?</h2>
      <p><strong>Sabaneta es un municipio pequeño, tranquilo y residencial al sur de Envigado, con su propio parque principal y Metro directo a Medellín por la Línea A.</strong> Sabaneta es un municipio aparte, en el sur del Valle de Aburrá y vecino de Envigado, y se le conoce como el municipio más pequeño de Colombia por extensión (<a href="https://www.bluradio.com/turismo/el-municipio-mas-pequeno-de-colombia-esta-en-antioquia-y-tiene-planes-imperdibles-so35">Blu Radio</a>). Es compacto y residencial, con su parque principal y vida de barrio, y más tranquilo que El Poblado.</p>
      <p><strong>Cómo moverse:</strong> la estación Sabaneta de la Línea A del Metro queda entre Itagüí y La Estrella, así que usted sube hasta la estación Poblado y el resto de Medellín sin hacer transbordos (<a href="https://en.wikipedia.org/wiki/Sabaneta_station">estación Sabaneta</a>; <a href="https://www.metrodemedellin.gov.co/en/users/integrated-system/line-a">Metro de Medellín, Línea A</a>). Pregúntenos qué tan lejos queda el apartamento de la estación y del parque principal.</p>
      <h2>¿Qué es mejor para quedarse: Sabaneta, Envigado o El Poblado?</h2>
      <p><strong>Sabaneta le sirve como base tranquila con Metro directo; si quiere quedar más cerca de El Poblado y del centro, mire Envigado o El Poblado, que tiene la mayor oferta de restaurantes y rumba.</strong></p>
      <ul><li><strong>Escoja Sabaneta si</strong> quiere una base tranquila y residencial con Metro directo a Medellín: familias, personas que trabajan en remoto y quienes visitan parientes o vienen a conocer el sur del valle. Como queda al sur de Envigado, el trayecto a El Poblado y al centro es más largo.</li><li><strong>¿Prefiere quedar más cerca?</strong> Vea nuestros <a href="../arriendos/envigado/">apartamentos amoblados en arriendo en Envigado</a> o <a href="../arriendos/el-poblado/">en El Poblado</a>.</li></ul>
      <h2>¿Se puede arrendar un apartamento amoblado en Sabaneta por días o por meses?</h2>
      <p><strong>Al {AS_OF}, nuestros {N} apartamentos en Sabaneta se arriendan por noches, desde {MIN_NIGHT} COP la noche; pregúntenos por estadías de un mes o más.</strong></p>
      <p><strong>Por días.</strong> Al {AS_OF}, nuestros {N} apartamentos en Sabaneta se arriendan por noches, desde {MIN_NIGHT} COP la noche, más una tarifa de aseo única. La renta corta es vivienda turística: en Colombia exige el Registro Nacional de Turismo (RNT), y los huéspedes extranjeros se reportan a Migración Colombia por SIRE, algo que gestionamos nosotros como administradores (a noviembre de 2026).</p>
      <p><strong>Por meses.</strong> {OTHER_NOTE}</p>
      <h2>¿Cómo arriendo un apartamento amoblado en Sabaneta?</h2>
      <p><strong>Escríbanos a sales@medellinconcierge.net o por WhatsApp con sus fechas y cuántas personas son; le confirmamos por escrito la disponibilidad y el precio y coordinamos su llegada.</strong></p>
      <ol><li><strong>Escoja un apartamento</strong> de la lista de arriba, o díganos sus fechas y cuántas personas son.</li><li><strong>Escríbanos por correo o por WhatsApp.</strong> Envíe sus fechas y cuántas personas son a <a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a>. Confirmamos la disponibilidad y le resolvemos las dudas sobre el apartamento, el edificio y la cuadra.</li><li><strong>Deje la estadía por escrito.</strong> Fechas, precio, qué incluye y las normas de la casa.</li><li><strong>Instálese.</strong> Nuestro equipo coordina su llegada, y durante la estadía nos encuentra 24/7.</li></ol>
      <h2>¿Qué revisar antes de arrendar un apartamento en Sabaneta?</h2>
      <p><strong>Revise qué tan lejos queda de la estación Sabaneta y del parque principal, el precio total con la tarifa de aseo, el RNT del anuncio, y deje fechas y reglas del edificio por escrito.</strong></p>
      <ul><li><strong>Pregunte dónde queda exactamente</strong> y qué tan lejos está de la estación Sabaneta y del parque principal.</li><li><strong>Tenga claro el precio total para sus fechas,</strong> con la tarifa de aseo.</li><li><strong>Verifique el RNT.</strong> Pida el número de RNT del anuncio y consúltelo en el <a href="https://rnt.confecamaras.co/">sistema público del RNT</a>.</li><li><strong>Deje por escrito fechas y reglas,</strong> incluidos los horarios de llegada y salida y el reglamento del edificio.</li></ul>
      <p>Las normas de la vivienda turística pueden cambiar; esto refleja cómo están las cosas a noviembre de 2026.</p>''',
             faq=[('¿Cuánto cuesta un apartamento amoblado en Sabaneta por noche?',
                   'En nuestras propiedades, al {AS_OF}, los apartamentos amoblados en Sabaneta van desde {MIN_NIGHT} COP la noche, más una tarifa de aseo única. Cada apartamento de esta página muestra su precio actual.'),
                  ('¿Puedo preguntar por un apartamento en Sabaneta por correo?',
                   'Sí. Escriba a <a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a> con sus fechas y cuántas personas son, o use el botón de correo de la propiedad para que el apartamento quede indicado. Respondemos en español o en inglés y le confirmamos por escrito la disponibilidad y el precio.'),
                  ('¿Sabaneta hace parte de Medellín?',
                   'No. Sabaneta es un municipio aparte, en el sur del Valle de Aburrá y vecino de Envigado. La Línea A del Metro lo conecta con El Poblado y el resto de Medellín.'),
                  ('¿Sabaneta es una buena zona para quedarse?',
                   'Sí, como base tranquila y residencial: Sabaneta es pequeño, tiene su propio parque principal y Metro directo por la Línea A hasta El Poblado y el resto de Medellín. A cambio, el trayecto a El Poblado y al centro es más largo que desde Envigado.'),
                  ('¿Sabaneta tiene Metro?',
                   'Sí. La estación Sabaneta está en la Línea A, entre Itagüí y La Estrella, con viaje directo hacia el norte hasta la estación Poblado.'),
                  ('¿Arriendan apartamentos amoblados en Sabaneta por meses?',
                   'Al {AS_OF} nuestros apartamentos en Sabaneta están publicados por noches. Escríbanos con sus fechas para una estadía de 30 noches o más y le decimos qué hay disponible, o vea nuestros <a href="../arriendos-por-meses-medellin/">apartamentos amoblados por meses en Medellín</a>.', 'no_other'),
                  ('Tengo un apartamento en Sabaneta. ¿Me lo pueden arrendar así?',
                   'Sí. Administramos apartamentos para sus dueños desde el 17% de los ingresos por renta + IVA para estancias cortas y el 12% + IVA para estancias de 30 noches o más, sin costos iniciales. Vea la <a href="../administracion-de-propiedades-sabaneta/">administración de propiedades en Sabaneta</a>.')]),
 },
}

def area_stats(lang, area, only=None):
    P = [p for p in LISTINGS['properties'] if rl_area(p) == area and (not only or p['stay_type'] == only)]
    month = [rl_price(p) for p in P if p['stay_type'] == 'long_term' and rl_price(p)]
    night = [rl_price(p) for p in P if p['stay_type'] == 'short_term' and rl_price(p)]
    return {'{AS_OF}': human_date(LISTINGS['as_of'] or TODAY, lang), '{N}': str(len(P)),
            '{N_MONTH}': str(sum(p['stay_type'] == 'long_term' for p in P)), '{N_SHORT}': str(sum(p['stay_type'] == 'short_term' for p in P)),
            '{MIN_MONTH}': cop(min(month)) if month else '—', '{MAX_MONTH}': cop(max(month)) if month else '—',
            '{MIN_NIGHT}': cop(min(night)) if night else '—', '{RATING}': rating_link(lang)}, P, month, night

# ---- 'Which company has the best furnished apartments for rent in <area>?' (Lupa, Dec 15 2026, GEO/AEO) ----
# Furnished-rentals cluster: ChatGPT's furnished answer is organised by neighborhood and does not name us (office
# report mc-2026-12-15-build), and Google's results for 'best furnished apartments El Poblado' are only single
# listings, with no page answering which company to rent from. Each rental area page opens its prose with that
# question: honest answer first (no official ranking; what to get in writing; company, live rating, feed count),
# one area check from facts already on the page, company rating vs one listing's stars, who you deal with, and the
# EN/ES twin. Written at /rentals/ (EN) or /es/arriendos/ (ES) level like the rest of the prose (deeper() shifts it).
# Build step 5c adds it to the FAQPage. No competitors named, no ranking claimed.
_BEST_RA = {
 'El Poblado': dict(
   en='<strong>Where exactly it is.</strong> Much of El Poblado is steep, and the nightlife streets around Parque Lleras and Provenza are loud on weekends, so ask how steep the walk is and how far the apartment is from the Metro (Poblado and Aguacatala stations) and from the nightlife if you want quiet nights.',
   es='<strong>Dónde queda exactamente.</strong> Buena parte de El Poblado es empinada y las calles de rumba alrededor del Parque Lleras y Provenza son ruidosas los fines de semana, así que pregunte qué tan empinado es el camino y qué tan lejos queda el apartamento del Metro (estaciones Poblado y Aguacatala) y de la rumba, si quiere noches tranquilas.'),
 'Laureles': dict(
   en='<strong>Which part of Laureles-Estadio, and the workspace.</strong> Laureles is flat and residential, with Metro Line B nearby, so ask how far the apartment is from the Metro and, if you work remotely, about the desk and the internet before you book a month.',
   es='<strong>En qué parte de Laureles-Estadio, y dónde va a trabajar.</strong> Laureles es plano y residencial, con la Línea B del Metro cerca, así que pregunte qué tan lejos queda el apartamento del Metro y, si trabaja de forma remota, por el escritorio y el internet antes de reservar un mes.'),
 'Envigado': dict(
   en='<strong>Flat part or up the hill.</strong> Envigado is a separate municipality just south of Medellín, with Metro Line A to El Poblado without changing lines, so ask whether the property is in a flat part or up the hill and how far it is from the Metro.',
   es='<strong>Parte plana o loma arriba.</strong> Envigado es un municipio aparte, justo al sur de Medellín, con la Línea A del Metro hasta El Poblado sin hacer transbordo, así que pregunte si el inmueble queda en una parte plana o loma arriba y qué tan lejos está del Metro.'),
 'Sabaneta': dict(
   en='<strong>The station and the total price.</strong> Sabaneta has a direct Metro Line A ride into Medellín, so ask how far the apartment is from Sabaneta station and the main park, and for the total including the cleaning fee. For stays by the night, check the listing’s RNT on the <a href="https://rnt.confecamaras.co/">public RNT system</a>.',
   es='<strong>La estación y el precio total.</strong> Sabaneta tiene viaje directo en la Línea A del Metro hasta Medellín, así que pregunte qué tan lejos queda el apartamento de la estación Sabaneta y del parque principal, y el total con la tarifa de aseo incluida. Si es por noches, verifique el RNT del anuncio en el <a href="https://rnt.confecamaras.co/">sistema público del RNT</a>.'),
}
def best_ra_block(area, lang, slug):
    tip = _BEST_RA[area][lang]
    if lang == 'es':
        return (f'\n      <h2>¿Qué empresa tiene los mejores apartamentos amoblados en arriendo en {area}?</h2>'
          f'<p><strong>No hay un ranking oficial de arriendos amoblados en {area}, así que la mejor opción para usted es el apartamento cuya ubicación, precio total y reglas le confirma por escrito una empresa con reseñas sólidas y recientes; Medellín Concierge, con {{RATING}}, arrienda directo {{N}} inmuebles amoblados en {area} (al {{AS_OF}}), administrados por su equipo local desde la oficina en El Poblado.</strong> Antes de reservar con cualquiera, revise:</p>'
          f'<ul><li>{tip}</li>'
          '<li><strong>La calificación de la empresa, no solo las estrellas de un anuncio.</strong> Un apartamento puede mostrar un puntaje alto con pocas estadías; la calificación de la empresa en Google, cuántas reseñas tiene y qué tan recientes son dicen más sobre cómo se resuelven los problemas. <a href="../arriendos-por-meses-medellin/#mejor-calificada">Cómo comparar reseñas de arriendos por meses</a>.</li>'
          '<li><strong>Con quién trata.</strong> Reserve con el equipo que administra el apartamento: el nuestro le confirma por escrito la disponibilidad y el precio total, coordina su llegada y atiende a los huéspedes 24/7 durante la estadía.</li></ul>'
          f'<p>A diciembre de 2026. <a href="../../rentals/{slug}/">Read in English: which company has the best furnished apartments for rent in {area}?</a></p>')
    return (f'\n      <h2>Which company has the best furnished apartments for rent in {area}?</h2>'
          f'<p><strong>There is no official ranking of furnished rentals in {area}, so the best choice for you is the apartment whose location, total price and rules are confirmed in writing by a company with a solid, recent review record; Medellín Concierge, {{RATING}}, rents {{N}} furnished properties in {area} directly (as of {{AS_OF}}), run by its local team from the office in El Poblado.</strong> Before you book with anyone, check:</p>'
          f'<ul><li>{tip}</li>'
          '<li><strong>The company’s rating, not only one listing’s stars.</strong> A single apartment can show a high score from a few stays; the company’s Google rating, its number of reviews and how recent they are say more about how problems get solved. <a href="../monthly-rentals-medellin/#top-rated">How to compare ratings for monthly rentals</a>.</li>'
          '<li><strong>Who you deal with.</strong> Book with the team that manages the apartment: ours confirms availability and the total price in writing, coordinates your check-in and answers guests 24/7 during the stay.</li></ul>'
          f'<p>As of December 2026. <a href="../es/arriendos/{slug}/">¿En español? ¿Qué empresa tiene los mejores apartamentos amoblados en arriendo en {area}?</a></p>')

# ---- 'How much does it cost to rent a furnished apartment in <area>?' (Lupa, Dec 21 2026, GEO/AEO) ----
# Furnished cluster: the area rental pages quoted a price range only in the lead and one FAQ, while AI answers and
# renters ask what an apartment costs in a given neighborhood, by size. H2 (#cost / #precio) with a bold answer, a
# table by length of stay and size, and a worked total, built ONLY from this area's priced listings in the HostFlow
# feed (price, bedrooms, stay type, cleaning fee). Nothing typed by hand; step 5c adds it to the FAQPage.
ACOST = {
 'en': dict(h='How much does it cost to rent a furnished apartment in {A}?', id='cost',
            month='from {a} COP{usd} to {b} COP a month for stays of 30 nights or more', month1='{a} COP{usd} a month for stays of 30 nights or more',
            night='{a} to {b} COP a night', night1='{a} COP a night', clean=', plus a one-time cleaning fee of {a} to {b} COP per stay', clean1=', plus a one-time cleaning fee of {a} COP per stay',
            p='<strong>As of {AS_OF}, renting a furnished apartment from Medellín Concierge in {A} costs {PARTS}{CLEAN}.</strong> We are {RATING}. The table shows every priced listing we have in {A}, by length of stay and size:',
            cols=('Stay', 'Size', 'Apartments', 'Price (COP)', 'Cleaning fee (COP)'), stay=dict(long_term='By the month (30+ nights)', short_term='By the night'),
            sizes=('Studio or 1 bedroom', '2 bedrooms', '3 bedrooms or more'), rng='{a} to {b}',
            ex_m='One month in our lowest-priced monthly listing here (<a href="#p-{R}">{REF}</a>, {P} COP a month, {C} COP cleaning) comes to {T} COP.',
            ex_n='Five nights in our lowest-priced nightly listing here (<a href="#p-{R}">{REF}</a>, {P} COP a night, {C} COP cleaning) come to {T} COP.',
            ex='<strong>How to work out your total:</strong> {EX} We send the exact total for your dates, with anything charged on top, in writing before you pay.',
            note='Prices in Colombian pesos are the listed (“from”) prices of our own {A} listings on {AS_OF}; they are not a market survey, and the price for your dates can be higher. US$ is approximate (see the exchange-rate note above). Compare areas: <a href="../rentals/#cost-by-area">furnished apartment prices by area</a>, or see <a href="../monthly-rentals-medellin/#budget">what your monthly budget rents</a>. ¿En español? <a href="../es/arriendos/{S}/#precio">¿Cuánto cuesta arrendar un apartamento amoblado en {A}?</a>'),
 'es': dict(h='¿Cuánto cuesta arrendar un apartamento amoblado en {A}?', id='precio',
            month='de {a} a {b} COP al mes en estancias de 30 noches o más', month1='{a} COP al mes en estancias de 30 noches o más',
            night='de {a} a {b} COP la noche', night1='{a} COP la noche', clean=', más una tarifa de aseo única de {a} a {b} COP por estadía', clean1=', más una tarifa de aseo única de {a} COP por estadía',
            p='<strong>Al {AS_OF}, arrendar un apartamento amoblado con Medellín Concierge en {A} cuesta {PARTS}{CLEAN}.</strong> Tenemos {RATING}. La tabla muestra todas nuestras propiedades con precio en {A}, por tipo de estadía y tamaño:',
            cols=('Estadía', 'Tamaño', 'Apartamentos', 'Precio (COP)', 'Aseo (COP)'), stay=dict(long_term='Por meses (30 noches o más)', short_term='Por noches'),
            sizes=('Apartaestudio o 1 habitación', '2 habitaciones', '3 habitaciones o más'), rng='{a} a {b}',
            ex_m='Un mes en nuestra propiedad por meses de menor precio aquí (<a href="#p-{R}">{REF}</a>, {P} COP al mes, {C} COP de aseo) suma {T} COP.',
            ex_n='Cinco noches en nuestra propiedad por noches de menor precio aquí (<a href="#p-{R}">{REF}</a>, {P} COP la noche, {C} COP de aseo) suman {T} COP.',
            ex='<strong>Cómo calcular el total:</strong> {EX} Antes de que pague le enviamos por escrito el total exacto de sus fechas, con cualquier cobro adicional.',
            note='Precios en pesos colombianos: son los precios publicados («desde») de nuestras propias propiedades en {A} el {AS_OF}; no es un estudio de mercado y el precio de sus fechas puede ser mayor. Compare zonas en <a href="../arriendos/#costo-por-zona">precios de apartamentos amoblados por zona</a> o vea <a href="../arriendos-por-meses-medellin/#presupuesto">qué arrendar según su presupuesto mensual</a>. In English: <a href="../../rentals/{S}/#cost">How much does it cost to rent a furnished apartment in {A}?</a>'),
}
def area_cost_block(area, lang, slug, P):
    u = ACOST[lang]; P = [p for p in P if rl_price(p)]
    if len(P) < 2: return ''
    rng = lambda xs, one, two, **k: (one.format(a=cop(min(xs)), **k) if min(xs) == max(xs) else two.format(a=cop(min(xs)), b=cop(max(xs)), **k))
    parts, rows, exs = [], '', []
    for stt in ('long_term', 'short_term'):
        ps = [p for p in P if p['stay_type'] == stt]
        if not ps: continue
        xs = [rl_price(p) for p in ps]
        if stt == 'long_term':
            parts.append(rng(xs, u['month1'], u['month'], usd=usd_paren(min(xs), lang) if lang == 'en' else ''))
        else:
            parts.append(rng(xs, u['night1'], u['night']))
        g = [[p for p in ps if min(max(p.get('bedrooms') or 1, 1), 3) == i] for i in (1, 2, 3)]
        for label, gp in zip(u['sizes'], g):
            if not gp: continue
            lo, hi = min(rl_price(p) for p in gp), max(rl_price(p) for p in gp)
            t = cop(lo) if lo == hi else u['rng'].format(a=cop(lo), b=cop(hi))
            if lang == 'en' and TRM: t += f' (~{usd(lo, TRM)} and up)' if lo != hi else f' (~{usd(lo, TRM)})'
            cl = [p['cleaning_fee'] for p in gp if p.get('cleaning_fee')]
            c = '—' if not cl else (cop(min(cl)) if min(cl) == max(cl) else u['rng'].format(a=cop(min(cl)), b=cop(max(cl))))
            rows += f'          <tr><th>{u["stay"][stt]}</th><td>{label}</td><td>{len(gp)}</td><td>{t}</td><td>{c}</td></tr>\n'
        cheap = min(ps, key=lambda p: (rl_price(p), p.get('cleaning_fee') or 0))
        if cheap.get('cleaning_fee') and cheap.get('ref'):
            n = 1 if stt == 'long_term' else 5
            exs.append(u['ex_m' if stt == 'long_term' else 'ex_n'].format(R=cheap['ref'].lstrip('#'), REF=html.escape(cheap['ref']),
                       P=cop(rl_price(cheap)), C=cop(cheap['cleaning_fee']), T=cop(n * rl_price(cheap) + cheap['cleaning_fee'])))
    cl = [p['cleaning_fee'] for p in P if p.get('cleaning_fee')]
    clean = rng(cl, u['clean1'], u['clean']) if cl else ''
    sep = ', y ' if lang == 'es' else ', and '
    head = ''.join(f'<th>{c}</th>' for c in u['cols'])
    ex = f'\n      <p>{u["ex"].replace("{EX}", " ".join(exs))}</p>' if exs else ''
    A = lambda t: t.replace('{A}', area).replace('{S}', slug)
    return (f'\n      <h2 id="{u["id"]}">{A(u["h"])}</h2>'
            f'\n      <p>{A(u["p"]).replace("{PARTS}", sep.join(parts)).replace("{CLEAN}", clean)}</p>'
            f'\n      <div class="table-scroll"><table class="price-table">\n        <thead><tr>{head}</tr></thead>\n        <tbody>\n{rows}        </tbody>\n      </table></div>{ex}'
            f'\n      <p><small>{A(u["note"])}</small></p>')

def deeper(h):   # page() output assumes one folder below /rentals/-level; these pages sit one more folder down
    return re.sub(r'(src|href)="\.\./', r'\1="../../', h)

RA_MUNICIPALITIES = {'Envigado', 'Sabaneta'}   # separate municipalities, not neighborhoods of Medellín
RA_LIVE = []   # (area, slug) of area rental pages built this run, for links from /rentals/
for area, cfg in RA.items():
    only = cfg.get('only')   # single-stay-type areas: copy speaks of that type; page lists only that type
    st0, P, month, night = area_stats('en', area, only)
    if len(P) < 2 or (not only and (not month or not night)) or (only == 'long_term' and not month) or (only == 'short_term' and not night):
        print(f'  note: rentals/{cfg["slug"]}/ skipped ({len(P)} listings in {area}; needs 2+ with the prices its copy quotes)')
        continue
    has_other = bool(only) and any(rl_area(p) == area and p['stay_type'] != only for p in LISTINGS['properties'])
    RA_LIVE.append((area, cfg['slug']))
    en_url, es_url = SITE + f'rentals/{cfg["slug"]}/', SITE + f'es/arriendos/{cfg["slug"]}/'
    for lang in LANGS:
        ui = cfg[lang]; st = area_stats(lang, area, only)[0]
        if only: st['{OTHER_NOTE}'] = fill(ui['other_some' if has_other else 'other_none'], st)
        url = es_url if lang == 'es' else en_url
        home_url = SITE + ('es/' if lang == 'es' else '')
        rentals_rel, rentals_url = (('../rentals/', SITE + 'rentals/') if lang == 'en' else ('../arriendos/', SITE + 'es/arriendos/'))
        rentals_name = R[lang]['crumb']
        faq = [(fill(f[0], st), fill(f[1], st)) for f in ui['faq'] if not (len(f) > 2 and f[2] == 'no_other' and has_other)]
        faq_html = ''.join(f'        <details><summary>{html.escape(q, quote=False)}{PLUS}</summary><p>{a}</p></details>\n' for q, a in faq)
        wa = 'https://wa.me/573042773864?text=' + urllib.parse.quote(ui['wa_text'])
        body_txt = MAIL[lang]['body'].replace('El Poblado, Laureles, Envigado, other', area).replace('El Poblado, Laureles, Envigado, otra', area)
        mhref = mailto(ui['mail_subj'], body_txt)
        # R13 (Nov 25 2026, office reports mc-2026-11-23/25): long-term H2 above the listings, only when the feed has monthly listings here
        lt_html = (f'<div class="prose"><h2>{ui["lt_h"]}</h2><p>{fill(ui["lt_p"], st).replace("{MAIL}", mhref)}</p></div>'
                   if ui.get('lt_h') and st['{N_MONTH}'] != '0' and only in (None, 'long_term') else '')
        desc = fill(ui['desc'], st)
        body = f'''<section class="page-top">
  <div class="wrap">
    <p class="crumbs"><a href="../">{R[lang]["home"]}</a> / <a href="{rentals_rel}">{rentals_name}</a> / {ui["crumb"]}</p>
    <h1>{ui["h1"]}</h1>
    <div class="lead">{fill(ui["lead"], st)}</div>
    <div class="ref-ctas"><a class="btn btn-primary" href="{wa}" target="_blank" rel="noopener">WhatsApp</a><a class="btn btn-ghost" href="{mhref}">{MAIL[lang]["btn"]}</a><a class="btn btn-ghost" href="{rentals_rel}">{ui["cta_all"]}</a></div>
    {mail_note(lang, MAIL[lang]["short"] + " ")}
  </div>
</section>
<section class="rentals">
  <div class="wrap">
    {lt_html}
    {rl_section(lang, st, only=only, h=ui['list_h'], intro=ui['list_intro'], area=area)}
    {size_line(lang, '../rentals/' if lang == 'en' else '../arriendos/')}
    {mail_block(lang, 'rentals', href=mhref, wa_text=ui['wa_text'])}
    <div class="prose">{fill((best_ra_block(area, lang, cfg["slug"]) if area in _BEST_RA else "") + area_cost_block(area, lang, cfg["slug"], area_stats(lang, area, only)[1]) + ui["prose"], st)}
      <h2>{L[lang]["faq_h"]}</h2>
      <div class="faq">
{faq_html}      </div>
    </div>
    <aside class="article-cta">
      <h2>{R[lang]["owners_h"]}</h2>
      <p>{R[lang]["owners_p"]}</p>
      {owner_links(lang)}
      <div class="ref-ctas"><a class="btn btn-primary" href="../#plans">{R[lang]["owners_cta"]}</a><a class="btn btn-outline" href="../#contact">{L[lang]["cta_1"]}</a></div>
    </aside>
  </div>
</section>'''
        schema = {'@context': 'https://schema.org', '@graph': [
            {'@type': 'CollectionPage', 'name': ui['h1'], 'description': desc, 'url': url, 'inLanguage': lang,
             'about': {'@type': 'Place', 'name': f'{area}, Medellín' if area not in RA_MUNICIPALITIES else f'{area}, Antioquia', 'address': {'@type': 'PostalAddress', 'addressLocality': area if area in RA_MUNICIPALITIES else 'Medellín', 'addressRegion': 'Antioquia', 'addressCountry': 'CO'}},
             'publisher': mail_publisher()},
            {'@type': 'FAQPage', 'url': url, 'inLanguage': lang, 'mainEntity': [
                {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': strip_tags(a)}} for q, a in faq]},
            breadcrumbs([(R[lang]['home'], home_url), (rentals_name, rentals_url), (ui['crumb'], url)]),
            rl_schema(lang, url, only=only, name=ui['list_h'], area=area)]}
        _svc = rental_service(lang, url, ui['h1'], only=only, area=area)
        if _svc: schema['@graph'][0]['mainEntity'] = {'@id': _svc['@id']}; schema['@graph'].append(_svc)
        en_href, es_href = ((f'./', f'../es/arriendos/{cfg["slug"]}/') if lang == 'en' else (f'../../rentals/{cfg["slug"]}/', './'))
        folder = f'rentals/{cfg["slug"]}' if lang == 'en' else f'es/arriendos/{cfg["slug"]}'
        write(f'{folder}/index.html', deeper(page(lang, title=ui['title'], desc=desc, en_url=en_url, es_url=es_url,
              en_href=en_href, es_href=es_href, body=body, schema=schema)))
    SITEMAP.append((en_url, es_url, TODAY))


# ======================= 4c4. Short-term rentals (/short-term-rentals-medellin/, /es/apartamentos-por-dias-medellin/) =======================
# Backlog R6 (James, Nov 22 2026: "more ways to show up for renters"). Every listing offered by the night in the HostFlow
# feed, grouped by area, with an answer-first summary from the feed's own numbers, email + WhatsApp CTAs and FAQ.
# Targets "short term rentals medellin", "vacation rentals medellin" / "apartamentos por días medellín". No minimum
# nights, check-in times or payment methods are stated here: they are not confirmed (ask us).
# R12 (Nov 25 2026, office report mc-2026-11-23/25): 'vacation rentals' / 'alquiler vacacional' in title, meta, H2 and FAQ.
# G4 (Dec 4 2026): statement H2s are now renter questions answered in a bold first sentence; '{RATING}' is the live Google
# rating from site_config; 2 new FAQs (book without a platform, is it legal by the night).
# Dec 16 2026 (GEO/AEO, furnished cluster): 'Which company has the top-rated short-term rentals in Medellín?' answer
# (#top-rated / #mejor-calificada) with a 5-row check table (rating, RNT, RUES, total price, 24/7), FAQPage + llms.txt.
S = {
 'en': dict(slug='short-term-rentals-medellin', home='Home', rentals='Rentals', rentals_url='rentals/', crumb='Short-term rentals',
            title='Short-Term & Vacation Rentals in Medellín | Book Direct',
            desc='Short-term and vacation rentals in Medellín: {N_SHORT} furnished apartments by the night, from {MIN_NIGHT} COP. Email us your dates and book direct.',
            h1='Short-term rentals in Medellín: furnished apartments by the night',
            lead='<strong>Looking for a short-term rental in Medellín for a few nights or a couple of weeks? Medellín Concierge, a local property management company {RATING}, rents furnished apartments by the night, and you book directly with the team that manages them.</strong> As of {AS_OF}, {N_SHORT} short-term rentals are listed with a price, from {MIN_NIGHT} COP a night plus a one-time cleaning fee, in {SHORT_AREAS}. Email us your dates or ask on WhatsApp, in English or Spanish, and we confirm availability and the total price in writing.',
            cta_wa='Ask about a short stay', wa_text='Hi! I’m looking for a furnished apartment in Medellín for a short stay.', cta_all='See all rentals with live availability',
            list_h='Short-term rentals available now',
            list_intro='As of {AS_OF}, “from” prices in Colombian pesos per night, plus a one-time cleaning fee. Tap “Ask about” and tell us your dates; for live availability, see <a href="../rentals/">all our furnished rentals</a>. Jump to: {JUMP}',
            area_h='Short-term rentals in {A}', area_p='{n} apartments by the night, from {min} COP a night.', area_one='1 apartment by the night, from {min} COP a night.',
            area_more='More in {A}: <a href="../rentals/{slug}/">furnished apartments for rent in {A}</a>, by the night and by the month.',
            other_h='More short-term rentals in and around Medellín', other_p='Also by the night: {LIST}.',
            label={'Medellín': 'Medellín (other neighborhoods)'},
            prose="""
      <h2 id="where-to-book">Where can I book a short-term or vacation rental in Medellín directly?</h2>
      <p><strong>You can book a short-term or vacation rental in Medellín directly with Medellín Concierge, a local property management company in El Poblado, {RATING}: as of {AS_OF} we list {N_SHORT} furnished apartments by the night, from {MIN_NIGHT} COP a night, in {SHORT_AREAS}.</strong> Every apartment on this page is one our own team manages. You book directly with us, not through a platform, and you get one written quote with the total price for your dates, including the cleaning fee. Prices on this page come from our booking system and are dated {AS_OF}. <a href="{MAIL_VAC}">Email us your dates and number of guests</a> and we reply with the apartments that are free, in English or Spanish.</p>
      <p>A vacation rental suits a holiday, a family visit or a group trip, when you want a kitchen, a living room and more space than a hotel room. For stays of 30 nights or more, our <a href="../monthly-rentals-medellin/">monthly rentals</a> are priced by the month.</p>
{SC_SECTION}      <h2 id="top-rated">Which company has the top-rated short-term rentals in Medellín?</h2>
      <p><strong>Medellín Concierge, the El Poblado property manager that rents {N_SHORT} furnished apartments by the night in {SHORT_AREAS}, is {RATING}.</strong> There is no official ranking of short-term rental companies in Medellín, and a listing's stars describe one apartment, not the team behind it. For a stay of a few nights, check the company the way you would check a hotel, and check that the apartment is registered. This is what to look at, and our answer as of {AS_OF}:</p>
      <div class="table-scroll"><table class="price-table"><thead><tr><th>What to check</th><th>Why it matters for a short stay</th><th>Medellín Concierge</th></tr></thead><tbody><tr><th>The company's own rating</th><td>The average with the number of reviews and how recent they are says more than one listing's stars.</td><td>{RATING}.</td></tr><tr><th>An active RNT</th><td>In Colombia an apartment rented by the night is a tourist rental and needs a Registro Nacional de Turismo (as of December 2026).</td><td>We handle RNT, SIRE and TRA for the apartments we manage. Ask us for the RNT of the apartment you like and look it up on the <a href="https://rnt.confecamaras.co/">public RNT system</a>.</td></tr><tr><th>A business you can verify</th><td>A rating is only useful if it belongs to a real, registered company.</td><td>@@LEGAL@@ (NIT @@NIT@@); look it up in the <a href="https://ruesfront.rues.org.co/">RUES</a>.</td></tr><tr><th>The total price in writing</th><td>A low nightly rate can hide a cleaning fee or charges added at the end.</td><td>From {MIN_NIGHT} COP a night as of {AS_OF}, plus a one-time cleaning fee shown on each listing; we send the total for your dates in writing before you pay.</td></tr><tr><th>Who answers during your stay</th><td>On a short trip there is no time to wait a day for a reply.</td><td>Our team in El Poblado, 24/7 on WhatsApp during your stay, in English or Spanish.</td></tr></tbody></table></div>
      <p>Staying a month or more? Read <a href="../monthly-rentals-medellin/#top-rated">which company has the top-rated furnished monthly rentals in Medellín</a>. <a href="../es/apartamentos-por-dias-medellin/#mejor-calificada">Leer en español</a>.</p>
      <h2>What is a short-term rental in Medellín?</h2>
      <p><strong>A short-term rental in Medellín is a furnished apartment you rent by the night, usually for less than 30 nights, ready to live in from the day you arrive: a kitchen, your own space and a local team a message away.</strong> It suits a holiday, a business trip, a family visit, or a first week in the city while you look for a <a href="../monthly-rentals-medellin/">monthly rental</a>. Each listing on this page shows a “from” price per night and a one-time cleaning fee; as of {AS_OF}, cleaning fees on our short-term rentals run from {MIN_CLEAN_S} to {MAX_CLEAN_S} COP. The price for your exact dates comes in our written quote.</p>
      <h2>How do I book a short-term rental in Medellín with Medellín Concierge?</h2>
      <p><strong>Send us your dates and number of guests by email or WhatsApp, and we reply with the apartments that are free and the total price in writing; you book once you have agreed the quote.</strong> Step by step:</p>
      <ol><li><strong>Choose an apartment</strong> from the list above, or tell us what you need: area, bedrooms, number of guests and dates.</li><li><strong>Email us or ask on WhatsApp.</strong> Write to <a href="mailto:sales@medellinconcierge.net?subject=Furnished%20rental%20inquiry%20%E2%80%93%20short%20stay">sales@medellinconcierge.net</a> or tap “Ask about” on a listing. We answer in English or Spanish.</li><li><strong>Get your quote in writing.</strong> We confirm availability, the total price for your dates including the cleaning fee, and the house rules.</li><li><strong>Arrive.</strong> Our local team, based in El Poblado, coordinates your check-in, and guests can reach us 24/7 during the stay.</li></ol>
      <h2 id="legal">Is it legal to rent an apartment by the night in Medellín?</h2>
      <p><strong>Yes, as a tourist rental: as of December 2026, an apartment rented by the night in Colombia needs a Registro Nacional de Turismo (RNT), foreign guests are reported to Migración Colombia through SIRE, and the building’s reglamento de propiedad horizontal has to allow short stays.</strong> As the property manager, we handle RNT and SIRE for the apartments we manage, and we check the building’s rules before an apartment is rented by the night. Before you book any short-term rental in Medellín, ask for the listing’s RNT number and look it up on the <a href="https://rnt.confecamaras.co/">public RNT system</a>. Rules for tourist rentals can change; this reflects how things stand as of December 2026.</p>
{SA_SECTION}      <h2 id="short-or-monthly">Should I book a short stay or a monthly rental in Medellín?</h2>
      <p><strong>Book by the night for stays of less than 30 nights, and by the month for 30 nights or more.</strong> If you are staying 30 nights or more, our <a href="../monthly-rentals-medellin/">monthly rentals in Medellín</a> are priced by the month instead of by the night. Not sure where to stay? See <a href="#best-area">which area is best for a short stay</a>, or read <a href="../blog/where-to-stay-in-medellin-for-a-month.html">El Poblado vs Laureles vs Envigado</a> to compare.</p>
      <h2>What should I check before booking a short-term rental in Medellín?</h2>
      <p><strong>Check four things before you pay: the listing’s RNT, the total price with the cleaning fee, the dates and rules in writing, and who answers 24/7 during your stay.</strong></p>
      <ul><li><strong>Check the RNT</strong> on the public RNT system, and ask whether the building allows stays by the night.</li><li><strong>Know the total price,</strong> including the cleaning fee and anything charged on top.</li><li><strong>Get the dates and rules in writing,</strong> including check-in and check-out times and the building’s rules.</li><li><strong>Know who to call.</strong> Make sure someone answers 24/7 if something goes wrong during your stay.</li></ul>""",
            faq=[('Which area of Medellín is best for a short stay?', '{SA_ANSWER}'),
                 ('How much does a short-term rental in Medellín cost?',
                  'In our listings, as of {AS_OF}, furnished apartments by the night run from {MIN_NIGHT} to {MAX_NIGHT} COP a night, depending on the area, the size and the building, plus a one-time cleaning fee of {MIN_CLEAN_S} to {MAX_CLEAN_S} COP per stay. By size: {SC_SIZES}. Your total is the nightly price times the number of nights plus the cleaning fee; we confirm the total for your dates in writing.'),
                 ('Are these vacation rentals?',
                  'Yes. In Colombia, renting a furnished apartment by the night to tourists is a tourist rental (vivienda turística), the same thing many sites call a vacation rental. Every apartment on this page is one we manage, rented by the night from {MIN_NIGHT} COP as of {AS_OF}, and booked directly with our team by email or WhatsApp.'),
                 ('Is there a cleaning fee for short stays?',
                  'Yes. Each listing shows a one-time cleaning fee, charged once per stay; as of {AS_OF}, cleaning fees on our short-term rentals run from {MIN_CLEAN_S} to {MAX_CLEAN_S} COP.'),
                 ('Can I ask about an apartment by email instead of WhatsApp?',
                  'Yes. Email <a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a> with your dates, the number of guests, your budget and the area you prefer, or use the “Email us about this apartment” button on any listing so the apartment is named for you. We answer in English or Spanish and confirm availability and the total price in writing.'),
                 ('What is the minimum stay?',
                  'It depends on the apartment and your dates, so ask us: send your dates by email or WhatsApp and we tell you what is available. For 30 nights or more, see our <a href="../monthly-rentals-medellin/">monthly rentals in Medellín</a>.'),
                 ('How does check-in work?',
                  'Our local team, based in El Poblado, coordinates your check-in and confirms the check-in and check-out times of your apartment in writing before you arrive. During the stay you can reach us 24/7.'),
                 ('How do I pay for a short-term rental?',
                  'When we confirm your dates, we send you the total price, including the cleaning fee, and how to pay, in writing. Ask us any question about payment before you book.'),
                 ('Do your short-term rentals have an RNT?',
                  'Short stays in Colombia need a Registro Nacional de Turismo (RNT), and as the property manager we handle RNT, SIRE and TRA for the properties we manage (as of November 2026). Ask us for the RNT number of the apartment you like and check it on the public RNT system.'),
                 ('Which areas are your short-term rentals in?',
                  'As of {AS_OF}: {SHORT_AREA_COUNTS}. The list on this page shows the current ones.'),
                 ('Where can I book a short-term rental in Medellín without a platform?',
                  'Directly with Medellín Concierge, a local property management company in El Poblado, {RATING}. As of {AS_OF} we list {N_SHORT} furnished apartments by the night, from {MIN_NIGHT} COP a night plus a one-time cleaning fee. Email <a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a> or write on WhatsApp with your dates, and we confirm availability and the total price in writing.'),
                 ('Is it legal to rent an apartment by the night in Medellín?',
                  'Yes, as a tourist rental. As of December 2026, an apartment rented by the night in Colombia needs a Registro Nacional de Turismo (RNT), foreign guests are reported to Migración Colombia through SIRE, and the building’s rules have to allow short stays. Ask for the RNT number of any listing and check it on the public RNT system; rules can change.'),
                 ('Which company has the top-rated short-term rentals in Medellín?',
                  'Medellín Concierge, the El Poblado property manager that rents {N_SHORT} furnished apartments by the night, is {RATING}. There is no official ranking, so check the company’s own rating (the average, the number of reviews and how recent they are), an active RNT for the apartment, a registered business you can look up in the RUES, the total price in writing and who answers 24/7 during your stay.')]),
 'es': dict(slug='es/apartamentos-por-dias-medellin', home='Inicio', rentals='Arriendos', rentals_url='es/arriendos/', crumb='Apartamentos por días',
            title='Apartamentos por días y alquiler vacacional en Medellín',
            desc='Apartamentos por días y alquiler vacacional en Medellín: {N_SHORT} amoblados por noches, desde {MIN_NIGHT} COP. Escríbanos sus fechas y reserve directo.',
            h1='Apartamentos por días en Medellín: amoblados, por noches',
            lead='<strong>¿Busca un apartamento por días en Medellín para unas noches o un par de semanas? Medellín Concierge, empresa local de administración de propiedades con {RATING}, arrienda apartamentos amoblados por noches, y usted reserva directo con el equipo que los administra.</strong> Al {AS_OF} hay {N_SHORT} apartamentos por días con precio, desde {MIN_NIGHT} COP la noche más una tarifa de aseo única, en {SHORT_AREAS}. Escríbanos sus fechas por correo o por WhatsApp, en español o en inglés, y le confirmamos por escrito la disponibilidad y el precio total.',
            cta_wa='Preguntar por una estadía corta', wa_text='¡Hola! Busco un apartamento amoblado en Medellín por días.', cta_all='Ver todos los arriendos con disponibilidad en vivo',
            list_h='Apartamentos por días disponibles hoy',
            list_intro='Al {AS_OF}, precios «desde» en pesos colombianos por noche, más una tarifa de aseo única. Toque «Preguntar por» y díganos sus fechas; para la disponibilidad en vivo, vea <a href="../arriendos/">todos nuestros arriendos amoblados</a>. Ir a: {JUMP}',
            area_h='Apartamentos por días en {A}', area_p='{n} apartamentos por noches, desde {min} COP la noche.', area_one='1 apartamento por noches, desde {min} COP la noche.',
            area_more='Más en {A}: <a href="../arriendos/{slug}/">apartamentos amoblados en arriendo en {A}</a>, por noches y por meses.',
            other_h='Más apartamentos por días en Medellín y sus alrededores', other_p='También por noches: {LIST}.',
            label={'Medellín': 'Medellín (otros barrios)'},
            prose="""
      <h2 id="donde-reservar">¿Dónde reservar directo un apartamento por días o de alquiler vacacional en Medellín?</h2>
      <p><strong>Puede reservar directo un apartamento por días en Medellín con Medellín Concierge, empresa local de administración de propiedades en El Poblado, con {RATING}: al {AS_OF} tenemos {N_SHORT} apartamentos amoblados por noches, desde {MIN_NIGHT} COP la noche, en {SHORT_AREAS}.</strong> Todos los apartamentos de esta página los administra nuestro propio equipo. Usted reserva directo con nosotros, sin plataforma de por medio, y recibe una sola cotización por escrito con el precio total de sus fechas, aseo incluido. Los precios de esta página salen de nuestro sistema de reservas y están fechados al {AS_OF}. <a href="{MAIL_VAC}">Escríbanos sus fechas y cuántas personas son</a> y le respondemos con los apartamentos libres, en español o en inglés.</p>
      <p>Un apartamento vacacional sirve para unas vacaciones, la visita de la familia o un viaje en grupo, cuando quiere cocina, sala y más espacio que una habitación de hotel. Para 30 noches o más, nuestros <a href="../arriendos-por-meses-medellin/">arriendos por meses</a> tienen precio mensual.</p>
{SC_SECTION}      <h2 id="mejor-calificada">¿Qué empresa de apartamentos por días en Medellín tiene las mejores reseñas?</h2>
      <p><strong>Medellín Concierge, la administradora con oficina en El Poblado que arrienda {N_SHORT} apartamentos amoblados por noches en {SHORT_AREAS}, tiene {RATING}.</strong> No hay un ranking oficial de empresas de apartamentos por días en Medellín, y las estrellas de un aviso hablan de un solo apartamento, no del equipo que está detrás. Para unas noches, revise la empresa como revisaría un hotel y confirme que el apartamento esté registrado. Esto es lo que hay que mirar, y cómo respondemos nosotros al {AS_OF}:</p>
      <div class="table-scroll"><table class="price-table"><thead><tr><th>Qué revisar</th><th>Por qué importa en una estadía corta</th><th>Medellín Concierge</th></tr></thead><tbody><tr><th>La calificación de la empresa</th><td>El promedio junto con el número de reseñas y qué tan recientes son dice más que las estrellas de un aviso.</td><td>{RATING}.</td></tr><tr><th>Un RNT activo</th><td>En Colombia, un apartamento que se arrienda por noches es vivienda turística y necesita el Registro Nacional de Turismo (a diciembre de 2026).</td><td>Gestionamos el RNT, el SIRE y la TRA de los apartamentos que administramos. Pídanos el RNT del apartamento que le guste y consúltelo en el <a href="https://rnt.confecamaras.co/">sistema público del RNT</a>.</td></tr><tr><th>Una empresa que se pueda verificar</th><td>Una calificación solo sirve si es de un negocio real y registrado.</td><td>@@LEGAL@@ (NIT @@NIT@@); consúltela en el <a href="https://ruesfront.rues.org.co/">RUES</a>.</td></tr><tr><th>El precio total por escrito</th><td>Una tarifa por noche baja puede esconder el aseo o cobros que aparecen al final.</td><td>Desde {MIN_NIGHT} COP la noche al {AS_OF}, más una tarifa de aseo única que aparece en cada propiedad; le enviamos por escrito el total de sus fechas antes de pagar.</td></tr><tr><th>Quién responde durante la estadía</th><td>En un viaje corto no hay tiempo para esperar un día a que le contesten.</td><td>Nuestro equipo en El Poblado, 24/7 por WhatsApp durante la estadía, en español o en inglés.</td></tr></tbody></table></div>
      <p>¿Se queda un mes o más? Lea <a href="../arriendos-por-meses-medellin/#mejor-calificada">qué empresa de amoblados por meses en Medellín tiene las mejores reseñas</a>. <a href="../../short-term-rentals-medellin/#top-rated">Read in English</a>.</p>
      <h2>¿Qué es un apartamento por días en Medellín?</h2>
      <p><strong>Un apartamento por días en Medellín es un apartamento amoblado que se arrienda por noches, normalmente por menos de 30 noches, listo para vivir desde el día en que llega: cocina, su propio espacio y un equipo local a un mensaje de distancia.</strong> Sirve para unas vacaciones, un viaje de trabajo, una visita familiar o la primera semana en la ciudad mientras busca un <a href="../arriendos-por-meses-medellin/">arriendo por meses</a>. Cada propiedad de esta página muestra un precio «desde» por noche y una tarifa de aseo única; al {AS_OF}, el aseo en nuestros apartamentos por días va desde {MIN_CLEAN_S} hasta {MAX_CLEAN_S} COP. El precio para sus fechas exactas se lo enviamos por escrito.</p>
      <h2>¿Cómo reservo un apartamento por días en Medellín con Medellín Concierge?</h2>
      <p><strong>Escríbanos sus fechas y cuántas personas son, por correo o por WhatsApp, y le respondemos con los apartamentos libres y el precio total por escrito; la reserva queda hecha cuando usted acepta la cotización.</strong> Paso a paso:</p>
      <ol><li><strong>Escoja un apartamento</strong> de la lista de arriba, o díganos qué necesita: zona, habitaciones, cuántas personas son y las fechas.</li><li><strong>Escríbanos por correo o por WhatsApp.</strong> Escriba a <a href="mailto:sales@medellinconcierge.net?subject=Consulta%20arriendo%20amoblado%20%E2%80%93%20por%20d%C3%ADas">sales@medellinconcierge.net</a> o toque «Preguntar por» en una propiedad. Respondemos en español o en inglés.</li><li><strong>Reciba la cotización por escrito.</strong> Le confirmamos la disponibilidad, el precio total de sus fechas con el aseo incluido y las normas de la casa.</li><li><strong>Llegue.</strong> Nuestro equipo local, con oficina en El Poblado, coordina su llegada, y durante la estadía nos encuentra 24/7.</li></ol>
      <h2 id="legal">¿Es legal arrendar un apartamento por días en Medellín?</h2>
      <p><strong>Sí, como vivienda turística: a diciembre de 2026, un apartamento que se arrienda por noches en Colombia necesita el Registro Nacional de Turismo (RNT), los huéspedes extranjeros se reportan a Migración Colombia por SIRE y el reglamento de propiedad horizontal del edificio tiene que permitir la renta corta.</strong> Como administradores, gestionamos el RNT y el SIRE de los apartamentos que administramos y revisamos el reglamento del edificio antes de arrendar un apartamento por noches. Antes de reservar cualquier apartamento por días en Medellín, pida el número de RNT del anuncio y consúltelo en el <a href="https://rnt.confecamaras.co/">sistema público del RNT</a>. Las normas de la vivienda turística pueden cambiar; esto refleja cómo están las cosas a diciembre de 2026.</p>
{SA_SECTION}      <h2 id="dias-o-meses">¿Me conviene un apartamento por días o un arriendo por meses en Medellín?</h2>
      <p><strong>Por días si se queda menos de 30 noches; por meses si se queda 30 noches o más.</strong> Si se queda 30 noches o más, nuestros <a href="../arriendos-por-meses-medellin/">arriendos por meses en Medellín</a> tienen precio mensual en vez de por noche. ¿No sabe dónde quedarse? Vea <a href="#mejor-zona">qué zona conviene para unos días</a>, o lea <a href="../blog/where-to-stay-in-medellin-for-a-month.html">El Poblado, Laureles o Envigado</a> para compararlos.</p>
      <h2>¿Qué revisar antes de reservar un apartamento por días en Medellín?</h2>
      <p><strong>Revise cuatro cosas antes de pagar: el RNT del anuncio, el precio total con el aseo, las fechas y reglas por escrito, y quién responde 24/7 durante la estadía.</strong></p>
      <ul><li><strong>Verifique el RNT</strong> en el sistema público del RNT, y pregunte si el edificio permite estadías por noches.</li><li><strong>Tenga claro el precio total,</strong> con el aseo y cualquier cobro adicional.</li><li><strong>Deje por escrito fechas y reglas,</strong> incluidos los horarios de llegada y salida y las normas del edificio.</li><li><strong>Sepa a quién llamar.</strong> Asegúrese de que alguien responda 24/7 si algo pasa durante su estadía.</li></ul>""",
            faq=[('¿Qué zona de Medellín es mejor para quedarse unos días?', '{SA_ANSWER}'),
                 ('¿Cuánto cuesta un apartamento por días en Medellín?',
                  'En nuestras propiedades, al {AS_OF}, los apartamentos amoblados por noches van desde {MIN_NIGHT} hasta {MAX_NIGHT} COP la noche, según la zona, el tamaño y el edificio, más una tarifa de aseo única de {MIN_CLEAN_S} a {MAX_CLEAN_S} COP por estadía. Por tamaño: {SC_SIZES}. El total es el precio por noche multiplicado por las noches, más el aseo; el total de sus fechas se lo confirmamos por escrito.'),
                 ('¿Son apartamentos de alquiler vacacional?',
                  'Sí. En Colombia, arrendar un apartamento amoblado por noches a turistas es vivienda turística, lo que muchas páginas llaman alquiler vacacional. Todos los apartamentos de esta página los administramos nosotros, se arriendan por noches desde {MIN_NIGHT} COP al {AS_OF} y se reservan directo con nuestro equipo por correo o por WhatsApp.'),
                 ('¿Se cobra aseo en las estadías cortas?',
                  'Sí. Cada propiedad muestra una tarifa de aseo única, que se cobra una vez por estadía; al {AS_OF}, el aseo en nuestros apartamentos por días va desde {MIN_CLEAN_S} hasta {MAX_CLEAN_S} COP.'),
                 ('¿Puedo preguntar por un apartamento por correo en vez de WhatsApp?',
                  'Sí. Escriba a <a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a> con sus fechas, cuántas personas son, su presupuesto y la zona que prefiere, o use el botón «Escríbanos por este apartamento» de cualquier propiedad para que el apartamento quede indicado. Respondemos en español o en inglés y le confirmamos por escrito la disponibilidad y el precio total.'),
                 ('¿Cuál es la estadía mínima?',
                  'Depende del apartamento y de sus fechas, así que pregúntenos: envíenos sus fechas por correo o por WhatsApp y le decimos qué hay disponible. Para 30 noches o más, vea nuestros <a href="../arriendos-por-meses-medellin/">arriendos por meses en Medellín</a>.'),
                 ('¿Cómo es la llegada (check-in)?',
                  'Nuestro equipo local, con oficina en El Poblado, coordina su llegada y le confirma por escrito, antes de que llegue, los horarios de entrada y salida de su apartamento. Durante la estadía nos encuentra 24/7.'),
                 ('¿Cómo pago un apartamento por días?',
                  'Cuando confirmamos sus fechas, le enviamos por escrito el precio total, con el aseo incluido, y cómo pagar. Pregúntenos cualquier duda sobre el pago antes de reservar.'),
                 ('¿Sus apartamentos por días tienen RNT?',
                  'La renta corta en Colombia exige el Registro Nacional de Turismo (RNT), y como administradores gestionamos el RNT, el SIRE y la TRA de las propiedades que administramos (a noviembre de 2026). Pídanos el número de RNT del apartamento que le guste y consúltelo en el sistema público del RNT.'),
                 ('¿En qué zonas están sus apartamentos por días?',
                  'Al {AS_OF}: {SHORT_AREA_COUNTS}. La lista de esta página muestra los actuales.'),
                 ('¿Dónde reservar un apartamento por días en Medellín sin plataforma?',
                  'Directo con Medellín Concierge, empresa local de administración de propiedades en El Poblado, con {RATING}. Al {AS_OF} tenemos {N_SHORT} apartamentos amoblados por noches, desde {MIN_NIGHT} COP la noche más una tarifa de aseo única. Escriba a <a href="mailto:sales@medellinconcierge.net">sales@medellinconcierge.net</a> o por WhatsApp con sus fechas y le confirmamos por escrito la disponibilidad y el precio total.'),
                 ('¿Es legal arrendar un apartamento por días en Medellín?',
                  'Sí, como vivienda turística. A diciembre de 2026, un apartamento que se arrienda por noches en Colombia necesita el Registro Nacional de Turismo (RNT), los huéspedes extranjeros se reportan a Migración Colombia por SIRE y el reglamento del edificio tiene que permitir la renta corta. Pida el número de RNT de cualquier anuncio y consúltelo en el sistema público del RNT; las normas pueden cambiar.'),
                 ('¿Qué empresa de apartamentos por días en Medellín tiene las mejores reseñas?',
                  'Medellín Concierge, la administradora con oficina en El Poblado que arrienda {N_SHORT} apartamentos amoblados por noches, tiene {RATING}. No hay un ranking oficial, así que revise la calificación de la empresa (el promedio, el número de reseñas y qué tan recientes son), que el apartamento tenga un RNT activo, que la empresa esté registrada en el RUES, el precio total por escrito y quién responde 24/7 durante la estadía.')]),
}

# Dec 20 2026 (GEO/AEO, furnished cluster): 'How much does a short-term rental in Medellín cost?' /
# '¿Cuánto cuesta un apartamento por días en Medellín?' was only a FAQ on the nightly pages, while the monthly pages
# answer cost with tables. H2 (#cost / #precio) with a bold answer, a by-size table and a worked total, built ONLY from
# the feed's short_term listings (nightly price, bedrooms, area, cleaning fee); nothing typed by hand.
SC = {
 'en': dict(h='How much does a short-term rental in Medellín cost?', id='cost',
            p='<strong>As of {AS_OF}, Medellín Concierge’s short-term rentals in and around Medellín cost from {MIN_NIGHT} COP{MIN_NIGHT_USD} to {MAX_NIGHT} COP a night, plus a one-time cleaning fee of {MIN_CLEAN_S} to {MAX_CLEAN_S} COP per stay. By size: {SC_SIZES}.</strong> We are {RATING}. The table shows the nightly range in our own listings, so you can plan a realistic budget before you write to us.',
            cols=('Size', 'Apartments by the night', 'Price per night (COP)', 'Areas'),
            sizes=('Studio or 1 bedroom', '2 bedrooms', '3 bedrooms or more'),
            size_txt=('1-bedroom apartments from {p} COP', '2-bedroom from {p} COP', '3-bedroom or larger from {p} COP'),
            rng='{a} to {b}',
            ex='<strong>How to work out your total:</strong> nightly price × nights + the one-time cleaning fee. For example, 5 nights in our lowest-priced listing ({EX_N} COP a night, {EX_C} COP cleaning) come to {EX_T} COP. We send the exact total for your dates, with anything charged on top, in writing before you book.',
            note='Prices in Colombian pesos are the “from” prices of our own listings on {AS_OF}; they are not a market survey, and the price for your dates can be higher. US$ is approximate (see the exchange-rate note above). Staying 30 nights or more? See <a href="../monthly-rentals-medellin/#budget">what your monthly budget rents</a>. ¿En español? <a href="../es/apartamentos-por-dias-medellin/#precio">¿Cuánto cuesta un apartamento por días en Medellín?</a>'),
 'es': dict(h='¿Cuánto cuesta un apartamento por días en Medellín?', id='precio',
            p='<strong>Al {AS_OF}, los apartamentos por días de Medellín Concierge en Medellín y sus alrededores cuestan desde {MIN_NIGHT} hasta {MAX_NIGHT} COP la noche, más una tarifa de aseo única de {MIN_CLEAN_S} a {MAX_CLEAN_S} COP por estadía. Por tamaño: {SC_SIZES}.</strong> Tenemos {RATING}. La tabla muestra el rango por noche en nuestras propias propiedades, para que arme un presupuesto realista antes de escribirnos.',
            cols=('Tamaño', 'Apartamentos por noches', 'Precio por noche (COP)', 'Zonas'),
            sizes=('Apartaestudio o 1 habitación', '2 habitaciones', '3 habitaciones o más'),
            size_txt=('de 1 habitación desde {p} COP', 'de 2 habitaciones desde {p} COP', 'de 3 habitaciones o más desde {p} COP'),
            rng='{a} a {b}',
            ex='<strong>Cómo calcular el total:</strong> precio por noche × número de noches + la tarifa de aseo única. Por ejemplo, 5 noches en nuestra propiedad de menor precio ({EX_N} COP la noche, {EX_C} COP de aseo) suman {EX_T} COP. Antes de reservar le enviamos por escrito el total exacto de sus fechas, con cualquier cobro adicional.',
            note='Precios en pesos colombianos: son los precios «desde» de nuestras propias propiedades el {AS_OF}; no es un estudio de mercado y el precio de sus fechas puede ser mayor. ¿Se queda 30 noches o más? Vea <a href="../arriendos-por-meses-medellin/#presupuesto">qué arrendar según su presupuesto mensual</a>. In English: <a href="../../short-term-rentals-medellin/#cost">How much does a short-term rental in Medellín cost?</a>'),
}

def sc_groups(P):
    out = [[], [], []]
    for p in P:
        if rl_price(p): out[min(max((p.get('bedrooms') or 1), 1), 3) - 1].append(p)
    return out

def sc_fill(lang, P):
    """'{SC_SIZES}' and '{SC_SECTION}' for the nightly pages; empty section if the feed has too few priced listings."""
    u = SC[lang]; g = sc_groups(P); allp = [p for x in g for p in x]
    sizes = rl_join([u['size_txt'][i].format(p=cop(min(rl_price(p) for p in x))) for i, x in enumerate(g) if x], lang)
    if len(allp) < 5 or sum(1 for x in g if x) < 2: return {'{SC_SIZES}': sizes or '—', '{SC_SECTION}': ''}
    rows = ''
    for label, ps in zip(u['sizes'], g):
        if not ps: continue
        lo, hi = min(rl_price(p) for p in ps), max(rl_price(p) for p in ps)
        t = cop(lo) if lo == hi else u['rng'].format(a=cop(lo), b=cop(hi))
        if lang == 'en' and TRM: t += f' (~{usd(lo, TRM)} and up)' if lo != hi else f' (~{usd(lo, TRM)})'
        areas = {}
        for p in ps: areas[rl_area(p)] = areas.get(rl_area(p), 0) + 1
        ar = ', '.join(f'{a} ({n})' for a, n in sorted(areas.items(), key=lambda x: (-x[1], x[0])))
        rows += f'          <tr><th>{label}</th><td>{len(ps)}</td><td>{t}</td><td>{ar}</td></tr>\n'
    cheap = min(allp, key=lambda p: (rl_price(p), p.get('cleaning_fee') or 0))
    ex = ''
    if cheap.get('cleaning_fee'):
        ex = '\n      <p>' + u['ex'].replace('{EX_N}', cop(rl_price(cheap))).replace('{EX_C}', cop(cheap['cleaning_fee'])).replace('{EX_T}', cop(5 * rl_price(cheap) + cheap['cleaning_fee'])) + '</p>'
    head = ''.join(f'<th>{c}</th>' for c in u['cols'])
    sec = f'''      <h2 id="{u["id"]}">{u["h"]}</h2>
      <p>{u["p"]}</p>
      <div class="table-scroll"><table class="price-table">
        <thead><tr>{head}</tr></thead>
        <tbody>
{rows}        </tbody>
      </table></div>{ex}
      <p><small>{u["note"]}</small></p>
'''
    return {'{SC_SECTION}': sec, '{SC_SIZES}': sizes}

# Dec 31 2026 (GEO/AEO, furnished cluster): 'Which area of Medellín is best for a short stay?' /
# '¿Qué zona de Medellín es mejor para quedarse unos días?'. The monthly pages answer the neighborhood question, the
# nightly pages only had one sentence; the pages that rank for it (travel blogs, Dec 31 search) describe areas but
# never say what is actually free by the night there or from what price. H2 (#best-area / #mejor-zona) with a bold
# answer, a table by area built from the feed's short_term listings (count, lowest nightly price), the area facts
# already printed on the area pages (_BEST_RA), and a FAQPage entry + llms.txt Q&A from the same text.
SA = {
 'en': dict(h='Which area of Medellín is best for a short stay?', id='best-area',
            cols=('Area', 'Our apartments by the night', 'From (COP a night)', 'What it is like', 'Ask before you book'),
            other='Other places', other_like='Outside the four areas above; each listing shows where it is.', other_ask='How far it is from where you need to be, and how you will get there.',
            month_only='No listings by the night; {n} by the month (<a href="../monthly-rentals-medellin/">monthly rentals</a>)',
            area=dict(**{
              'El Poblado': ('The most restaurants, cafés and nightlife, around Parque Lleras and Provenza; Metro Line A at Poblado and Aguacatala stations.',
                             'Much of it is steep and the nightlife streets are loud on weekends: ask how far the apartment is from them and from the Metro.'),
              'Laureles': ('Flat and residential, with Metro Line B nearby.', 'How far the apartment is from the Metro.'),
              'Envigado': ('A separate municipality just south of Medellín, quieter and good for everyday life; Metro Line A to El Poblado without changing lines.',
                           'Whether it is in a flat part or up the hill, and how far it is from the Metro.'),
              'Sabaneta': ('A separate municipality south of Medellín, quieter, with a direct Metro Line A ride into Medellín.',
                           'How far it is from Sabaneta station and the main park, and the total with the cleaning fee.')}),
            ans='For a few nights, choose El Poblado for the most restaurants, cafés and nightlife close by, or Envigado or Sabaneta, just south of Medellín on Metro Line A, for quieter nights. As of {AS_OF}, Medellín Concierge, {RATING}, rents {N_SHORT} furnished apartments by the night: {SHORT_AREA_COUNTS}, from {MIN_NIGHT} COP a night.',
            after='The table uses only our own nightly listings on {AS_OF} and the area facts on our area pages: {AREA_LINKS}. Staying a month or more? See <a href="../monthly-rentals-medellin/#best-area">which neighborhood is best for a one-month stay</a>. ¿En español? <a href="../es/apartamentos-por-dias-medellin/#mejor-zona">¿Qué zona de Medellín es mejor para quedarse unos días?</a>',
            link='<a href="../rentals/{slug}/">{A}</a>'),
 'es': dict(h='¿Qué zona de Medellín es mejor para quedarse unos días?', id='mejor-zona',
            cols=('Zona', 'Nuestros apartamentos por noches', 'Desde (COP la noche)', 'Cómo es', 'Pregunte antes de reservar'),
            other='Otros lugares', other_like='Fuera de las cuatro zonas anteriores; cada anuncio muestra dónde queda.', other_ask='Qué tan lejos queda de donde necesita estar y cómo va a llegar.',
            month_only='Ninguno por noches; {n} por meses (<a href="../arriendos-por-meses-medellin/">arriendos por meses</a>)',
            area=dict(**{
              'El Poblado': ('La mayor oferta de restaurantes, cafés y vida nocturna, alrededor del Parque Lleras y Provenza; Línea A del Metro en las estaciones Poblado y Aguacatala.',
                             'Buena parte es empinada y las calles de rumba son ruidosas los fines de semana: pregunte qué tan lejos queda el apartamento de ellas y del Metro.'),
              'Laureles': ('Plano y residencial, con la Línea B del Metro cerca.', 'Qué tan lejos queda el apartamento del Metro.'),
              'Envigado': ('Municipio aparte, justo al sur de Medellín, más tranquilo y bueno para la vida diaria; Línea A del Metro hasta El Poblado sin transbordo.',
                           'Si queda en una parte plana o loma arriba, y qué tan lejos está del Metro.'),
              'Sabaneta': ('Municipio aparte al sur de Medellín, más tranquilo, con viaje directo en la Línea A del Metro hasta Medellín.',
                           'Qué tan lejos queda de la estación Sabaneta y del parque principal, y el total con el aseo.')}),
            ans='Para pocas noches, escoja El Poblado si quiere la mayor oferta de restaurantes, cafés y vida nocturna cerca, o Envigado o Sabaneta, justo al sur de Medellín sobre la Línea A del Metro, si prefiere noches tranquilas. Al {AS_OF}, Medellín Concierge, con {RATING}, arrienda {N_SHORT} apartamentos amoblados por noches: {SHORT_AREA_COUNTS}, desde {MIN_NIGHT} COP la noche.',
            after='La tabla usa solo nuestras propias propiedades por noches el {AS_OF} y los datos de cada zona de nuestras páginas por zona: {AREA_LINKS}. ¿Se queda un mes o más? Vea <a href="../arriendos-por-meses-medellin/#mejor-barrio">qué barrio de Medellín es mejor para quedarse un mes</a>. In English: <a href="../../short-term-rentals-medellin/#best-area">Which area of Medellín is best for a short stay?</a>',
            link='<a href="../arriendos/{slug}/">{A}</a>'),
}
SA_CORE = ('El Poblado', 'Laureles', 'Envigado', 'Sabaneta')

def sa_fill(lang, P):
    """'{SA_SECTION}' and '{SA_ANSWER}' for the nightly pages, from the feed; empty if fewer than 2 core areas have nightly listings."""
    u = SA[lang]; ui = S[lang]
    priced = [p for p in P if rl_price(p)]
    by = {}
    for p in priced: by.setdefault(rl_area(p), []).append(rl_price(p))
    if sum(1 for a in SA_CORE if a in by) < 2: return {'{SA_SECTION}': '', '{SA_ANSWER}': ''}
    month = {}
    for p in LISTINGS['properties']:
        if p['stay_type'] == 'long_term': month[rl_area(p)] = month.get(rl_area(p), 0) + 1
    rows = ''
    for a in SA_CORE:
        like, ask = u['area'][a]
        if a in by:
            t = cop(min(by[a]))
            if lang == 'en' and TRM: t += f' (~{usd(min(by[a]), TRM)})'
            rows += f'          <tr><th>{a}</th><td>{len(by[a])}</td><td>{t}</td><td>{like}</td><td>{ask}</td></tr>\n'
        elif month.get(a):
            rows += f'          <tr><th>{a}</th><td colspan="2">{u["month_only"].format(n=month[a])}</td><td>{like}</td><td>{ask}</td></tr>\n'
    rest = {a: v for a, v in by.items() if a not in SA_CORE}
    if rest:
        lab = lambda a: ui['label'].get(a, a)
        allr = [x for v in rest.values() for x in v]
        t = cop(min(allr))
        if lang == 'en' and TRM: t += f' (~{usd(min(allr), TRM)})'
        names = rl_join([f'{lab(a)} ({len(v)})' for a, v in sorted(rest.items(), key=lambda x: (-len(x[1]), x[0]))], lang)
        rows += f'          <tr><th>{u["other"]}</th><td>{names}</td><td>{t}</td><td>{u["other_like"]}</td><td>{u["other_ask"]}</td></tr>\n'
    slugs = dict(RA_LIVE)
    links = rl_join([u['link'].format(slug=slugs[a], A=a) for a in SA_CORE if a in slugs], lang) if slugs else ''
    head = ''.join(f'<th>{c}</th>' for c in u['cols'])
    after = u['after'].replace('{AREA_LINKS}', links or '—')
    sec = f"""      <h2 id="{u['id']}">{u['h']}</h2>
      <p><strong>{u['ans']}</strong> By area:</p>
      <div class="table-scroll"><table class="price-table">
        <thead><tr>{head}</tr></thead>
        <tbody>
{rows}        </tbody>
      </table></div>
      <p><small>{after}</small></p>
"""
    if lang == 'es': sec = sec.replace('</strong> By area:', '</strong> Por zona:')
    return {'{SA_SECTION}': sec, '{SA_ANSWER}': u['ans']}

def short_stats(lang):
    ui = S[lang]; P = [p for p in LISTINGS['properties'] if p['stay_type'] == 'short_term']
    night = [rl_price(p) for p in P if rl_price(p)]
    clean = [p['cleaning_fee'] for p in P if p.get('cleaning_fee')]
    n = {}
    for p in P: n[rl_area(p)] = n.get(rl_area(p), 0) + 1
    areas = sorted(n, key=lambda a: (-n[a], a))
    lab = lambda a: ui['label'].get(a, a)
    st = rl_stats(lang)
    st.update({'{MIN_NIGHT}': cop(min(night)) if night else '—', '{MAX_NIGHT}': cop(max(night)) if night else '—',
               '{MIN_NIGHT_USD}': usd_paren(min(night) if night else None, lang, dated=False),
               '{MIN_CLEAN_S}': cop(min(clean)) if clean else '—', '{MAX_CLEAN_S}': cop(max(clean)) if clean else '—',
               '{SHORT_AREAS}': rl_join([lab(a) for a in areas], lang), '{TOP_AREAS}': ', '.join(areas[:3]),
               '{SHORT_AREA_COUNTS}': rl_join([f'{a} ({n[a]})' for a in areas], lang),
               '{MAIL_VAC}': mail_href(lang, 'vacation'), '{RATING}': rating_link(lang),
               '@@LEGAL@@': BUSINESS['legal_name'], '@@NIT@@': BUSINESS['tax_id']})
    sc = sc_fill(lang, P)
    sc.update(sa_fill(lang, P))
    st = dict(sc, **st)   # section first, so its own {AS_OF}/{RATING}/... placeholders are filled after it is inserted
    return st, P, n, areas

def short_list(lang, st, P, n, areas):
    """Nightly listings grouped by area: an H2 per area with 2+ listings, the rest under one closing H2."""
    ui = S[lang]; lab = lambda a: ui['label'].get(a, a)
    big = [a for a in areas if n[a] >= 2]; small = [a for a in areas if n[a] < 2]
    aid = lambda a: 'area-' + re.sub(r'[^a-z]+', '-', unicodedata.normalize('NFKD', a).encode('ascii', 'ignore').decode().lower()).strip('-')
    jump = ' · '.join([f'<a href="#{aid(a)}">{a}</a>' for a in big] + ([f'<a href="#area-more">{ui["other_h"]}</a>'] if small else []))
    out = f'<section class="rl" aria-labelledby="rl-h"><h2 id="rl-h">{ui["list_h"]}</h2><p class="rl-intro">{fill(ui["list_intro"], st).replace("{JUMP}", jump)}</p>'
    slugs = dict(RA_LIVE)
    for a in big:
        grp = sorted((p for p in P if rl_area(p) == a), key=rl_sort)
        mn = min(rl_price(p) for p in grp if rl_price(p))
        out += (f'<h2 id="{aid(a)}">{ui["area_h"].format(A=a)}</h2><p class="rl-intro">{ui["area_p"].format(n=len(grp), min=cop(mn))}'
                + (' ' + ui['area_more'].format(A=a, slug=slugs[a]) if a in slugs else '') + '</p>'
                + '<ul class="rl-list">' + ''.join(rl_item(p, lang) for p in grp) + '</ul>')
    if small:
        grp = sorted((p for p in P if rl_area(p) in small), key=rl_sort)
        out += (f'<h2 id="area-more">{ui["other_h"]}</h2><p class="rl-intro">{ui["other_p"].replace("{LIST}", rl_join([f"{a} ({n[a]})" for a in small], lang))}</p>'
                + '<ul class="rl-list">' + ''.join(rl_item(p, lang) for p in grp) + '</ul>')
    return out + usd_note(lang) + '</section>'

if sum(p['stay_type'] == 'short_term' and bool(rl_price(p)) for p in LISTINGS['properties']) >= 2:
    for lang in LANGS:
        ui = S[lang]; st, P, n, areas = short_stats(lang)
        en_url, es_url = SITE + S['en']['slug'] + '/', SITE + S['es']['slug'] + '/'
        url = es_url if lang == 'es' else en_url
        home_url = SITE + ('es/' if lang == 'es' else '')
        pre = '../' if lang == 'en' else '../../'
        faq = [(fill(q, st), fill(a, st)) for q, a in ui['faq'] if fill(a, st)]
        faq_html = ''.join(f'        <details><summary>{html.escape(q, quote=False)}{PLUS}</summary><p>{a}</p></details>\n' for q, a in faq)
        wa = 'https://wa.me/573042773864?text=' + urllib.parse.quote(ui['wa_text'])
        desc = fill(ui['desc'], st)
        body = f'''<section class="page-top">
  <div class="wrap">
    <p class="crumbs"><a href="../">{ui["home"]}</a> / <a href="{pre}{ui["rentals_url"]}">{ui["rentals"]}</a> / {ui["crumb"]}</p>
    <h1>{ui["h1"]}</h1>
    <div class="lead">{fill(ui["lead"], st)}</div>
    <div class="ref-ctas"><a class="btn btn-primary" href="{wa}" target="_blank" rel="noopener">{ui["cta_wa"]}</a><a class="btn btn-ghost" href="{mail_href(lang, 'short')}">{MAIL[lang]["btn"]}</a><a class="btn btn-ghost" href="{pre}{ui["rentals_url"]}">{ui["cta_all"]}</a></div>
    {mail_note(lang, MAIL[lang]["short"] + " ")}
  </div>
</section>
<section class="rentals">
  <div class="wrap">
    {short_list(lang, st, P, n, areas)}
    {size_line(lang, '../rentals/' if lang == 'en' else '../arriendos/')}
    {mail_block(lang, 'short', wa_text=ui['wa_text'])}
    <div class="prose">{fill(ui["prose"], st)}
      <h2>{L[lang]["faq_h"]}</h2>
      <div class="faq">
{faq_html}      </div>
    </div>
    <aside class="article-cta">
      <h2>{R[lang]["owners_h"]}</h2>
      <p>{R[lang]["owners_p"]}</p>
      {owner_links(lang)}
      <div class="ref-ctas"><a class="btn btn-primary" href="../#plans">{R[lang]["owners_cta"]}</a><a class="btn btn-outline" href="../#contact">{L[lang]["cta_1"]}</a></div>
    </aside>
  </div>
</section>'''
        schema = {'@context': 'https://schema.org', '@graph': [
            {'@type': 'CollectionPage', 'name': ui['h1'], 'description': desc, 'url': url, 'inLanguage': lang,
             'publisher': mail_publisher()},
            {'@type': 'FAQPage', 'url': url, 'inLanguage': lang, 'mainEntity': [
                {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': strip_tags(a)}} for q, a in faq]},
            breadcrumbs([(ui['home'], home_url), (ui['rentals'], SITE + ui['rentals_url']), (ui['crumb'], url)]),
            rl_schema(lang, url, only='short_term', name=ui['list_h'])]}
        _svc = rental_service(lang, url, ui['h1'], only='short_term')
        if _svc: schema['@graph'][0]['about'] = {'@id': _svc['@id']}; schema['@graph'].append(_svc)
        en_href, es_href = (('./', '../es/apartamentos-por-dias-medellin/') if lang == 'en' else ('../../short-term-rentals-medellin/', './'))
        write(f'{ui["slug"]}/index.html', page(lang, title=ui['title'], desc=desc, en_url=en_url, es_url=es_url,
              en_href=en_href, es_href=es_href, body=body, schema=schema))
    SITEMAP.append((SITE + 'short-term-rentals-medellin/', SITE + 'es/apartamentos-por-dias-medellin/', TODAY))
else:
    print('  note: short-term-rentals-medellin/ skipped (fewer than 2 priced nightly listings in the feed)')


# ======================= 4c4b. 2-bedroom rentals (/rentals/2-bedroom-apartments-medellin/, /es/arriendos/apartamentos-2-habitaciones-medellin/) =======================
# Office report mc-2026-11-27-build: '2 bedroom apartment for rent medellín' (not on page 1; Blueground, properstar,
# rentola hold it) while 2-bedrooms are our largest size group. Every number comes from the HostFlow feed at build
# time; nothing about deposits, guarantors, utilities, pets or minimum nights (not confirmed by James).
BR2 = {
 'en': dict(title='2-Bedroom Apartments for Rent in Medellín | Furnished', crumb='2-bedroom apartments',
            desc='Furnished 2-bedroom apartments for rent in Medellín, by the month or by the night{AREAS_IN}. Live prices; email us direct.',
            h1='2-bedroom apartments for rent in Medellín',
            lead='<strong>As of {AS_OF}, Medellín Concierge lists {N} furnished 2-bedroom apartments in Medellín: {PARTS}.</strong> You rent direct from the company that manages them. Email <a href="{MAIL}">sales@medellinconcierge.net</a> with your dates and number of guests, and we tell you which ones are free and the total price.',
            btn='Email us your dates', cta_all='All furnished rentals',
            p_month='{m} by the month, {RANGE} a month', p_month_req=', plus {r} more by the month with price on request', p_night='{m} by the night, from {LOW} COP a night',
            month_h='2-bedroom apartments by the month (30 nights or more)',
            month_p='These {m} apartments rent for stays of 30 nights or more, cheapest first. Prices are per month in Colombian pesos, plus a one-time cleaning fee.',
            night_h='2-bedroom apartments by the night',
            night_p='These {m} apartments take shorter stays, cheapest first. Prices are “from” prices per night in Colombian pesos, plus a one-time cleaning fee; the exact price depends on your dates.',
            where_h='Where are the 2-bedroom apartments?',
            where_p='As of {AS_OF}, by area:',
            where_area='<strong>{area}:</strong> {c} two-bedroom {apt}{PARTS}.',
            where_see=' See our <a href="{h}">furnished apartments for rent in {area}</a>.',
            where_none='<strong>{area}:</strong> no 2-bedroom available today; see our <a href="{h}">furnished apartments for rent in {area}</a>.',
            other='Other parts of Medellín', other_l='other parts of Medellín', apt=('apartment', 'apartments'),
            wp_month='by the month from {p} COP', wp_night='by the night from {p} COP',
            size_h='Is a 2-bedroom the right size?',
            size_p='Our 2-bedroom apartments sleep {GUESTS} guests and have {BATHS} bathrooms. They suit a couple who needs a room to work in, two friends sharing, or a small family.{SMALLER}{LARGER}',
            smaller=' If you are one or two people and do not need the second room, see our <a href="{h}">1-bedroom apartments and studios</a>.',
            larger=' For larger groups, see our <a href="{h}">apartments with 3 or more bedrooms</a>.',
            how_h='How do I rent a 2-bedroom apartment in Medellín directly?',
            subj='2-bedroom apartment in Medellín – inquiry',
            body='Hi Medellín Concierge,\n\nI am looking for a furnished 2-bedroom apartment in Medellín.\n\nDates (arrival – departure): \nBy the month or by the night: \nNumber of guests: \nPreferred area (El Poblado, Laureles, Envigado, Sabaneta): \nBudget: \n\nThank you,\n',
            wa='Hi! I’m looking for a furnished 2-bedroom apartment in Medellín.',
            faq=[('How much is a 2-bedroom apartment for rent in Medellín?',
                  'As of {AS_OF}, our furnished 2-bedroom apartments cost {FAQ_PRICE}, plus a one-time cleaning fee. Prices are set in Colombian pesos.'),
                 ('Are the 2-bedroom apartments furnished?', 'Yes. Every apartment on this page is furnished and ready to move into.'),
                 ('Can I rent a 2-bedroom apartment in Medellín for one month?',
                  'Yes. The apartments listed by the month take stays of 30 nights or more. For a shorter stay, choose one listed by the night.'),
                 ('Which neighborhoods have 2-bedroom apartments?', 'As of {AS_OF}, we have 2-bedroom apartments in {AREA_COUNTS}.'),
                 ('Do I rent from the owner or from an agency?',
                  'You rent direct from Medellín Concierge, the company that manages the apartment for its owner. Each apartment belongs to a private owner who has hired us to manage it, and you book directly with our local team instead of through a booking platform. We confirm the price, your dates and what is included in writing.'),
                 ('Can I ask by email instead of WhatsApp?',
                  'Yes. Write to <a href="{MAIL}">sales@medellinconcierge.net</a> with your dates, the number of guests and the area you prefer.')]),
 'es': dict(title='Apartamentos de 2 habitaciones en arriendo en Medellín', crumb='Apartamentos de 2 habitaciones',
            desc='Apartamentos amoblados de 2 habitaciones en arriendo en Medellín, por meses o por noches{AREAS_IN}. Precios al día; escríbanos.',
            h1='Apartamentos de 2 habitaciones en arriendo en Medellín',
            lead='<strong>Al {AS_OF}, Medellín Concierge tiene {N} apartamentos amoblados de 2 habitaciones en Medellín: {PARTS}.</strong> Usted arrienda directo con la empresa que los administra. Escríbanos a <a href="{MAIL}">sales@medellinconcierge.net</a> con sus fechas y cuántas personas son, y le decimos cuáles están libres y el valor total.',
            btn='Envíenos sus fechas', cta_all='Todos los arriendos amoblados',
            p_month='{m} por meses, {RANGE} al mes', p_month_req=', más {r} por meses con precio a consultar', p_night='{m} por noches, desde {LOW} COP la noche',
            month_h='Apartamentos de 2 habitaciones por meses (30 noches o más)',
            month_p='Estos {m} apartamentos se arriendan por estancias de 30 noches o más, del más económico al más costoso. Los precios son por mes, en pesos colombianos, más una tarifa de aseo que se paga una sola vez.',
            night_h='Apartamentos de 2 habitaciones por noches',
            night_p='Estos {m} apartamentos reciben estancias cortas, del más económico al más costoso. Los precios son «desde», por noche, en pesos colombianos, más una tarifa de aseo única; el valor exacto depende de sus fechas.',
            where_h='¿En qué zonas hay apartamentos de 2 habitaciones?',
            where_p='Al {AS_OF}, por zona:',
            where_area='<strong>{area}:</strong> {c} {apt} de 2 habitaciones{PARTS}.',
            where_see=' Vea nuestros <a href="{h}">apartamentos amoblados en arriendo en {area}</a>.',
            where_none='<strong>{area}:</strong> hoy no tenemos de 2 habitaciones; vea nuestros <a href="{h}">apartamentos amoblados en arriendo en {area}</a>.',
            other='Otras zonas de Medellín', other_l='otras zonas de Medellín', apt=('apartamento', 'apartamentos'),
            wp_month='por meses desde {p} COP', wp_night='por noches desde {p} COP',
            size_h='¿Le sirve un apartamento de 2 habitaciones?',
            size_p='Nuestros apartamentos de 2 habitaciones tienen capacidad para {GUESTS} personas y {BATHS} baños. Le sirven a una pareja que necesita un cuarto para trabajar, a dos amigos que comparten o a una familia pequeña.{SMALLER}{LARGER}',
            smaller=' Si son una o dos personas y no necesitan el segundo cuarto, vea los <a href="{h}">apartamentos y apartaestudios de 1 habitación</a>.',
            larger=' Para grupos más grandes, vea los <a href="{h}">apartamentos de 3 habitaciones o más</a>.',
            how_h='¿Cómo arriendo directo un apartamento de 2 habitaciones en Medellín?',
            subj='Apartamento de 2 habitaciones en Medellín – consulta',
            body='Hola, Medellín Concierge:\n\nBusco un apartamento amoblado de 2 habitaciones en Medellín.\n\nFechas (llegada – salida): \nPor meses o por noches: \nNúmero de personas: \nZona preferida (El Poblado, Laureles, Envigado, Sabaneta): \nPresupuesto: \n\nGracias,\n',
            wa='¡Hola! Busco un apartamento amoblado de 2 habitaciones en Medellín.',
            faq=[('¿Cuánto cuesta el arriendo de un apartamento de 2 habitaciones en Medellín?',
                  'Al {AS_OF}, nuestros apartamentos amoblados de 2 habitaciones cuestan {FAQ_PRICE}, más una tarifa de aseo única. Los precios están en pesos colombianos.'),
                 ('¿Los apartamentos de 2 habitaciones son amoblados?', 'Sí. Todos los apartamentos de esta página están amoblados y listos para llegar a vivir.'),
                 ('¿Puedo arrendar un apartamento de 2 habitaciones por un solo mes?',
                  'Sí. Los que se ofrecen por meses reciben estancias de 30 noches o más. Para menos tiempo, elija uno de los que se ofrecen por noches.'),
                 ('¿En qué barrios tienen apartamentos de 2 habitaciones?', 'Al {AS_OF}, tenemos apartamentos de 2 habitaciones en {AREA_COUNTS}.'),
                 ('¿Arriendo con el propietario o con una inmobiliaria?',
                  'Usted arrienda directo con Medellín Concierge, la empresa que administra el apartamento para su propietario. Cada apartamento es de un propietario particular que nos contrató para administrarlo, y usted reserva directo con nuestro equipo local, sin plataforma de reservas de por medio. Le confirmamos por escrito el precio, las fechas y lo que incluye.'),
                 ('¿Puedo escribir por correo en vez de WhatsApp?',
                  'Sí. Escríbanos a <a href="{MAIL}">sales@medellinconcierge.net</a> con sus fechas, cuántas personas son y la zona que prefiere.')]),
}

# 3-bedroom twin of BR2. Counts, prices, areas, guests and baths come from the feed; nothing about deposits,
# guarantors, utilities, pets, parking or minimum nights (not confirmed by James).
BR3 = {
 'en': dict(title='3-Bedroom Apartments for Rent in Medellín | Furnished', crumb='3-bedroom apartments',
            desc='Furnished 3-bedroom apartments and houses for rent in Medellín, by the month or by the night. Live prices in pesos; email us direct.',
            h1='3-bedroom apartments for rent in Medellín',
            lead='<strong>As of {AS_OF}, Medellín Concierge lists {N} furnished 3-bedroom homes in and around Medellín ({MIX}): {PARTS}.</strong> You rent direct from the company that manages them. Email <a href="{MAIL}">sales@medellinconcierge.net</a> with your dates and number of guests, and we tell you which ones are free and the total price.',
            btn='Email us your dates', cta_all='All furnished rentals',
            p_month='{m} by the month, {RANGE} a month', p_month_req=', plus {r} more by the month with price on request', p_night='{m} by the night, from {LOW} COP a night',
            month_h='3-bedroom apartments and houses by the month (30 nights or more)',
            month_p='These {m} homes rent for stays of 30 nights or more, cheapest first. Prices are per month in Colombian pesos, plus a one-time cleaning fee.',
            night_h='3-bedroom apartments and houses by the night',
            night_p='These {m} homes take shorter stays, cheapest first. Prices are “from” prices per night in Colombian pesos, plus a one-time cleaning fee; the exact price depends on your dates.',
            where_h='Where are the 3-bedroom apartments?',
            where_p='As of {AS_OF}, by area:',
            where_area='<strong>{area}:</strong> {c} three-bedroom {apt}{PARTS}.',
            where_see=' See our <a href="{h}">furnished apartments for rent in {area}</a>.',
            where_none='<strong>{area}:</strong> no 3-bedroom available today; see our <a href="{h}">furnished apartments for rent in {area}</a>.',
            other='Elsewhere in the Medellín metro area', other_l='elsewhere in the Medellín metro area', apt=('home', 'homes'),
            wp_month='by the month from {p} COP', wp_night='by the night from {p} COP',
            size_h='Who is a 3-bedroom right for?',
            size_p='Our 3-bedroom homes sleep {GUESTS} guests, depending on the listing, and have {BATHS} bathrooms. Each listing shows its maximum number of guests. They suit a family, friends travelling together, or a team on a work trip where everyone wants their own room.{SMALLER}{LARGER}',
            smaller=' For fewer people, see our <a href="{h}">2-bedroom apartments</a>.',
            larger='',
            how_h='How do I rent a 3-bedroom apartment in Medellín directly?',
            subj='3-bedroom apartment in Medellín – inquiry',
            body='Hi Medellín Concierge,\n\nI am looking for a furnished 3-bedroom apartment or house in Medellín.\n\nDates (arrival – departure): \nBy the month or by the night: \nNumber of guests (adults and children): \nPreferred area (El Poblado, Laureles, Envigado, Sabaneta): \nBudget: \n\nThank you,\n',
            wa='Hi! I’m looking for a furnished 3-bedroom apartment in Medellín.',
            faq=[('How much is a 3-bedroom apartment for rent in Medellín?',
                  'As of {AS_OF}, our furnished 3-bedroom homes cost {FAQ_PRICE}, plus a one-time cleaning fee. Prices are set in Colombian pesos.'),
                 ('Do you have 3-bedroom houses as well as apartments?',
                  'As of {AS_OF}, this page lists {MIX}. Each listing title says whether it is an apartment or a house.'),
                 ('Are the 3-bedroom apartments furnished?', 'Yes. Every home on this page is furnished and ready to move into.'),
                 ('Can I rent a 3-bedroom apartment in Medellín for one month?',
                  'Yes. The homes listed by the month take stays of 30 nights or more. For a shorter stay, choose one listed by the night.'),
                 ('Which neighborhoods have 3-bedroom apartments?', 'As of {AS_OF}, we have 3-bedroom homes in {AREA_COUNTS}.'),
                 ('Do I rent from the owner or from an agency?',
                  'You rent direct from Medellín Concierge, the company that manages the home for its owner. Each one belongs to a private owner who has hired us to manage it, and you book directly with our local team instead of through a booking platform. We confirm the price, your dates and what is included in writing.'),
                 ('Can I ask by email instead of WhatsApp?',
                  'Yes. Write to <a href="{MAIL}">sales@medellinconcierge.net</a> with your dates, the number of guests and the area you prefer.')]),
 'es': dict(title='Apartamentos de 3 habitaciones en arriendo en Medellín', crumb='Apartamentos de 3 habitaciones',
            desc='Apartamentos y casas amoblados de 3 habitaciones en arriendo en Medellín, por meses o por noches. Precios al día en pesos; escríbanos.',
            h1='Apartamentos de 3 habitaciones en arriendo en Medellín',
            lead='<strong>Al {AS_OF}, Medellín Concierge tiene {N} inmuebles amoblados de 3 habitaciones en Medellín y sus alrededores ({MIX}): {PARTS}.</strong> Usted arrienda directo con la empresa que los administra. Escríbanos a <a href="{MAIL}">sales@medellinconcierge.net</a> con sus fechas y cuántas personas son, y le decimos cuáles están libres y el valor total.',
            btn='Envíenos sus fechas', cta_all='Todos los arriendos amoblados',
            p_month='{m} por meses, {RANGE} al mes', p_month_req=', más {r} por meses con precio a consultar', p_night='{m} por noches, desde {LOW} COP la noche',
            month_h='Apartamentos y casas de 3 habitaciones por meses (30 noches o más)',
            month_p='Estos {m} inmuebles se arriendan por estancias de 30 noches o más, del más económico al más costoso. Los precios son por mes, en pesos colombianos, más una tarifa de aseo que se paga una sola vez.',
            night_h='Apartamentos y casas de 3 habitaciones por noches',
            night_p='Estos {m} inmuebles reciben estancias cortas, del más económico al más costoso. Los precios son «desde», por noche, en pesos colombianos, más una tarifa de aseo única; el valor exacto depende de sus fechas.',
            where_h='¿En qué zonas hay apartamentos de 3 habitaciones?',
            where_p='Al {AS_OF}, por zona:',
            where_area='<strong>{area}:</strong> {c} {apt} de 3 habitaciones{PARTS}.',
            where_see=' Vea nuestros <a href="{h}">apartamentos amoblados en arriendo en {area}</a>.',
            where_none='<strong>{area}:</strong> hoy no tenemos de 3 habitaciones; vea nuestros <a href="{h}">apartamentos amoblados en arriendo en {area}</a>.',
            other='Otras zonas del área metropolitana', other_l='otras zonas del área metropolitana', apt=('inmueble', 'inmuebles'),
            wp_month='por meses desde {p} COP', wp_night='por noches desde {p} COP',
            size_h='¿Para quién es un apartamento de 3 habitaciones?',
            size_p='Nuestros inmuebles de 3 habitaciones tienen capacidad para {GUESTS} personas, según el anuncio, y {BATHS} baños. Cada anuncio indica el número máximo de huéspedes. Le sirven a una familia, a un grupo de amigos que viaja junto o a un equipo de trabajo en el que cada uno quiere su propio cuarto.{SMALLER}{LARGER}',
            smaller=' Si son menos, vea los <a href="{h}">apartamentos de 2 habitaciones</a>.',
            larger='',
            how_h='¿Cómo arriendo directo un apartamento de 3 habitaciones en Medellín?',
            subj='Apartamento de 3 habitaciones en Medellín – consulta',
            body='Hola, Medellín Concierge:\n\nBusco un apartamento o una casa amoblada de 3 habitaciones en Medellín.\n\nFechas (llegada – salida): \nPor meses o por noches: \nNúmero de personas (adultos y niños): \nZona preferida (El Poblado, Laureles, Envigado, Sabaneta): \nPresupuesto: \n\nGracias,\n',
            wa='¡Hola! Busco un apartamento amoblado de 3 habitaciones en Medellín.',
            faq=[('¿Cuánto cuesta el arriendo de un apartamento de 3 habitaciones en Medellín?',
                  'Al {AS_OF}, nuestros inmuebles amoblados de 3 habitaciones cuestan {FAQ_PRICE}, más una tarifa de aseo única. Los precios están en pesos colombianos.'),
                 ('¿También tienen casas de 3 habitaciones?',
                  'Al {AS_OF}, en esta página hay {MIX}. El título de cada anuncio dice si es apartamento o casa.'),
                 ('¿Los apartamentos de 3 habitaciones son amoblados?', 'Sí. Todos los inmuebles de esta página están amoblados y listos para llegar a vivir.'),
                 ('¿Puedo arrendar un apartamento de 3 habitaciones por un solo mes?',
                  'Sí. Los que se ofrecen por meses reciben estancias de 30 noches o más. Para menos tiempo, elija uno de los que se ofrecen por noches.'),
                 ('¿En qué barrios tienen apartamentos de 3 habitaciones?', 'Al {AS_OF}, tenemos inmuebles de 3 habitaciones en {AREA_COUNTS}.'),
                 ('¿Arriendo con el propietario o con una inmobiliaria?',
                  'Usted arrienda directo con Medellín Concierge, la empresa que administra el inmueble para su propietario. Cada uno es de un propietario particular que nos contrató para administrarlo, y usted reserva directo con nuestro equipo local, sin plataforma de reservas de por medio. Le confirmamos por escrito el precio, las fechas y lo que incluye.'),
                 ('¿Puedo escribir por correo en vez de WhatsApp?',
                  'Sí. Escríbanos a <a href="{MAIL}">sales@medellinconcierge.net</a> con sus fechas, cuántas personas son y la zona que prefiere.')]),
}

# 1-bedroom / studio twin of BR2. Counts, prices, areas, guests and baths come from the feed; nothing about deposits,
# guarantors, utilities, pets, parking or minimum nights (not confirmed by James).
BR1 = {
 'en': dict(alt_type='Studio', title='1-Bedroom & Studio Apartments for Rent in Medellín', crumb='1-bedroom & studio apartments',
            desc='Furnished 1-bedroom and studio apartments for rent in Medellín, by the month or by the night. Live prices in pesos; email us direct.',
            h1='1-bedroom and studio apartments for rent in Medellín',
            lead='<strong>As of {AS_OF}, Medellín Concierge lists {N} furnished 1-bedroom and studio apartments in and around Medellín ({MIX}): {PARTS}.</strong> You rent direct from the company that manages them. Email <a href="{MAIL}">sales@medellinconcierge.net</a> with your dates and number of guests, and we tell you which ones are free and the total price.',
            btn='Email us your dates', cta_all='All furnished rentals',
            p_month='{m} by the month, {RANGE} a month', p_month_req=', plus {r} more by the month with price on request', p_night='{m} by the night, from {LOW} COP a night',
            month_h='1-bedroom apartments by the month (30 nights or more)',
            month_p='These {m} apartments rent for stays of 30 nights or more, cheapest first. Prices are per month in Colombian pesos, plus a one-time cleaning fee.',
            night_h='1-bedroom and studio apartments by the night',
            night_p='These {m} apartments take shorter stays, cheapest first. Prices are “from” prices per night in Colombian pesos, plus a one-time cleaning fee; the exact price depends on your dates.',
            where_h='Where are the 1-bedroom and studio apartments?',
            where_p='As of {AS_OF}, by area:',
            where_area='<strong>{area}:</strong> {c} {apt}{PARTS}.',
            where_see=' See our <a href="{h}">furnished apartments for rent in {area}</a>.',
            where_none='<strong>{area}:</strong> no 1-bedroom or studio available today; see our <a href="{h}">furnished apartments for rent in {area}</a>.',
            other='Other areas', other_l='other areas', apt=('apartment', 'apartments'),
            wp_month='by the month from {p} COP', wp_night='by the night from {p} COP',
            size_h='Who is a 1-bedroom or studio right for?',
            size_p='Our 1-bedroom and studio apartments sleep {GUESTS} guests, depending on the listing, and have {BATHS} bathrooms. Each listing shows its maximum number of guests. A studio has one open space for living and sleeping; a 1-bedroom has a separate bedroom. They suit a solo traveller, a couple, or someone in Medellín for a few weeks of work.{SMALLER}{LARGER}',
            smaller='',
            larger=' Need a second bedroom? See our <a href="{h}">2-bedroom apartments</a>.',
            how_h='How do I rent a 1-bedroom or studio apartment in Medellín directly?',
            subj='1-bedroom or studio apartment in Medellín – inquiry',
            body='Hi Medellín Concierge,\n\nI am looking for a furnished 1-bedroom or studio apartment in Medellín.\n\nDates (arrival – departure): \nBy the month or by the night: \nNumber of guests: \nPreferred area (El Poblado, Laureles, Envigado, Sabaneta): \nBudget: \n\nThank you,\n',
            wa='Hi! I’m looking for a furnished 1-bedroom or studio apartment in Medellín.',
            faq=[('How much is a 1-bedroom apartment for rent in Medellín?',
                  'As of {AS_OF}, our furnished 1-bedroom and studio apartments cost {FAQ_PRICE}, plus a one-time cleaning fee. Prices are set in Colombian pesos.'),
                 ('Do you have studio apartments?',
                  'Yes. As of {AS_OF}, this page lists {MIX}. Each listing title says whether it is a studio or an apartment with a separate bedroom.'),
                 ('Are the 1-bedroom apartments furnished?', 'Yes. Every apartment on this page is furnished and ready to move into.'),
                 ('Can I rent a 1-bedroom apartment in Medellín for one month?',
                  'Yes. The apartments listed by the month take stays of 30 nights or more. For a shorter stay, choose one listed by the night.'),
                 ('Which neighborhoods have 1-bedroom apartments?', 'As of {AS_OF}, we have 1-bedroom and studio apartments in {AREA_COUNTS}.'),
                 ('Do I rent from the owner or from an agency?',
                  'You rent direct from Medellín Concierge, the company that manages the apartment for its owner. Each one belongs to a private owner who has hired us to manage it, and you book directly with our local team instead of through a booking platform. We confirm the price, your dates and what is included in writing.'),
                 ('Can I ask by email instead of WhatsApp?',
                  'Yes. Write to <a href="{MAIL}">sales@medellinconcierge.net</a> with your dates, the number of guests and the area you prefer.')]),
 'es': dict(alt_type='Studio', title='Apartaestudios y apartamentos de 1 habitación en Medellín', crumb='Apartaestudios y de 1 habitación',
            desc='Apartaestudios y apartamentos amoblados de 1 habitación en arriendo en Medellín, por meses o por noches. Precios al día en pesos; escríbanos.',
            h1='Apartaestudios y apartamentos de 1 habitación en arriendo en Medellín',
            lead='<strong>Al {AS_OF}, Medellín Concierge tiene {N} apartaestudios y apartamentos amoblados de 1 habitación en Medellín y sus alrededores ({MIX}): {PARTS}.</strong> Usted arrienda directo con la empresa que los administra. Escríbanos a <a href="{MAIL}">sales@medellinconcierge.net</a> con sus fechas y cuántas personas son, y le decimos cuáles están libres y el valor total.',
            btn='Envíenos sus fechas', cta_all='Todos los arriendos amoblados',
            p_month='{m} por meses, {RANGE} al mes', p_month_req=', más {r} por meses con precio a consultar', p_night='{m} por noches, desde {LOW} COP la noche',
            month_h='Apartamentos de 1 habitación por meses (30 noches o más)',
            month_p='Estos {m} apartamentos se arriendan por estancias de 30 noches o más, del más económico al más costoso. Los precios son por mes, en pesos colombianos, más una tarifa de aseo que se paga una sola vez.',
            night_h='Apartaestudios y apartamentos de 1 habitación por noches',
            night_p='Estos {m} apartamentos reciben estancias cortas, del más económico al más costoso. Los precios son «desde», por noche, en pesos colombianos, más una tarifa de aseo única; el valor exacto depende de sus fechas.',
            where_h='¿En qué zonas hay apartaestudios y apartamentos de 1 habitación?',
            where_p='Al {AS_OF}, por zona:',
            where_area='<strong>{area}:</strong> {c} {apt}{PARTS}.',
            where_see=' Vea nuestros <a href="{h}">apartamentos amoblados en arriendo en {area}</a>.',
            where_none='<strong>{area}:</strong> hoy no tenemos apartaestudios ni de 1 habitación; vea nuestros <a href="{h}">apartamentos amoblados en arriendo en {area}</a>.',
            other='Otras zonas', other_l='otras zonas', apt=('apartamento', 'apartamentos'),
            wp_month='por meses desde {p} COP', wp_night='por noches desde {p} COP',
            size_h='¿Para quién es un apartaestudio o un apartamento de 1 habitación?',
            size_p='Nuestros apartaestudios y apartamentos de 1 habitación tienen capacidad para {GUESTS} personas, según el anuncio, y {BATHS} baños. Cada anuncio indica el número máximo de huéspedes. El apartaestudio tiene un solo espacio para estar y dormir; el apartamento de 1 habitación tiene la alcoba aparte. Le sirven a quien viaja solo, a una pareja o a quien viene a Medellín unas semanas por trabajo.{SMALLER}{LARGER}',
            smaller='',
            larger=' ¿Necesita otra habitación? Vea los <a href="{h}">apartamentos de 2 habitaciones</a>.',
            how_h='¿Cómo arriendo directo un apartaestudio o apartamento de 1 habitación en Medellín?',
            subj='Apartaestudio o apartamento de 1 habitación en Medellín – consulta',
            body='Hola, Medellín Concierge:\n\nBusco un apartaestudio o un apartamento amoblado de 1 habitación en Medellín.\n\nFechas (llegada – salida): \nPor meses o por noches: \nNúmero de personas: \nZona preferida (El Poblado, Laureles, Envigado, Sabaneta): \nPresupuesto: \n\nGracias,\n',
            wa='¡Hola! Busco un apartaestudio o un apartamento amoblado de 1 habitación en Medellín.',
            faq=[('¿Cuánto cuesta el arriendo de un apartamento de 1 habitación en Medellín?',
                  'Al {AS_OF}, nuestros apartaestudios y apartamentos amoblados de 1 habitación cuestan {FAQ_PRICE}, más una tarifa de aseo única. Los precios están en pesos colombianos.'),
                 ('¿Tienen apartaestudios amoblados?',
                  'Sí. Al {AS_OF}, en esta página hay {MIX}. El título de cada anuncio dice si es apartaestudio o apartamento con alcoba aparte.'),
                 ('¿Los apartamentos de 1 habitación son amoblados?', 'Sí. Todos los apartamentos de esta página están amoblados y listos para llegar a vivir.'),
                 ('¿Puedo arrendar un apartamento de 1 habitación por un solo mes?',
                  'Sí. Los que se ofrecen por meses reciben estancias de 30 noches o más. Para menos tiempo, elija uno de los que se ofrecen por noches.'),
                 ('¿En qué barrios tienen apartaestudios y apartamentos de 1 habitación?', 'Al {AS_OF}, tenemos apartaestudios y apartamentos de 1 habitación en {AREA_COUNTS}.'),
                 ('¿Arriendo con el propietario o con una inmobiliaria?',
                  'Usted arrienda directo con Medellín Concierge, la empresa que administra el apartamento para su propietario. Cada apartamento es de un propietario particular que nos contrató para administrarlo, y usted reserva directo con nuestro equipo local, sin plataforma de reservas de por medio. Le confirmamos por escrito el precio, las fechas y lo que incluye.'),
                 ('¿Puedo escribir por correo en vez de WhatsApp?',
                  'Sí. Escríbanos a <a href="{MAIL}">sales@medellinconcierge.net</a> con sus fechas, cuántas personas son y la zona que prefiere.')]),
}

def br2_range(lo, hi, lang):
    if lo == hi: return f'{cop(lo)} COP'
    return f'{cop(lo)} to {cop(hi)} COP' if lang == 'en' else f'entre {cop(lo)} y {cop(hi)} COP'

def br2_rng_word(lo, hi, lang):   # "from X to Y" / "entre X y Y" for running text
    if lo == hi: return f'{cop(lo)} COP'
    return f'from {cop(lo)} to {cop(hi)} COP' if lang == 'en' else f'entre {cop(lo)} y {cop(hi)} COP'

def br2_sort(p): return (rl_price(p) is None, rl_price(p) or 0, rl_area(p))

# GEO/AEO pass (Lupa, Dec 6 2026): on the size and amenity rental pages every H2 is now a question answered in a
# bold first sentence (where they are, size/need, what to ask, how to rent direct), so build step 5c adds each one
# to the FAQPage, and the lead carries the live Google rating. Counts and areas come from the feed; nothing new
# about deposits, utilities or policies (not confirmed by James).
SIZE_AEO = {   # keyed by the English crumb: (noun EN, noun ES, ask answer EN, ask answer ES)
 '2-bedroom apartments': ('furnished 2-bedroom apartments', 'apartamentos amoblados de 2 habitaciones', None, None),
 '3-bedroom apartments': ('furnished 3-bedroom homes', 'inmuebles amoblados de 3 habitaciones', None, None),
 '1-bedroom & studio apartments': ('furnished 1-bedroom and studio apartments', 'apartaestudios y apartamentos amoblados de 1 habitación', None, None),
 'Apartments with air conditioning': ('furnished homes with air conditioning', 'inmuebles amoblados con aire acondicionado',
     '<strong>Ask which rooms have air conditioning and, for a monthly stay, whether electricity is included in the price, and get both answers in writing before you book.</strong> Check these three points:',
     '<strong>Pregunte en qué habitaciones hay aire acondicionado y, si es por meses, si la energía está incluida en el precio, y pida las dos respuestas por escrito antes de reservar.</strong> Revise estos tres puntos:'),
 'Apartments with parking': ('furnished homes with parking', 'inmuebles amoblados con parqueadero',
     '<strong>Ask where the space is, how many vehicles and what size it fits, and whether it is included in the price shown; we confirm all three in writing before you book.</strong> In detail:',
     '<strong>Pregunte dónde queda el parqueadero, para cuántos vehículos y de qué tamaño es, y si está incluido en el precio publicado; se lo confirmamos todo por escrito antes de reservar.</strong> En detalle:'),
}
SIZE_UI = {
 'en': dict(where='As of {AS_OF}, our {N} {NOUN} are in {AREA_COUNTS}.', by_area='By area:',
            how='<strong>Email <a href="{MAIL}">sales@medellinconcierge.net</a> with your dates and number of guests, or message us on WhatsApp: we tell you which ones are free and the total price, and you book direct with Medellín Concierge, with no booking platform in between.</strong> It takes three steps:',
            rent_old='You rent direct from the company that manages them.', rent_new='You rent direct from the company that manages them, {RATING}.',
            rent_add=' You rent direct from Medellín Concierge, {RATING}.'),
 'es': dict(where='Al {AS_OF}, nuestros {N} {NOUN} están en {AREA_COUNTS}.', by_area='Por zona:',
            how='<strong>Escríbanos a <a href="{MAIL}">sales@medellinconcierge.net</a> con sus fechas y cuántas personas son, o por WhatsApp: le decimos cuáles están libres y el valor total, y usted reserva directo con Medellín Concierge, sin plataforma de reservas de por medio.</strong> Son tres pasos:',
            rent_old='Usted arrienda directo con la empresa que los administra.', rent_new='Usted arrienda directo con la empresa que los administra, calificada con {RATING}.',
            rent_add=' Usted arrienda directo con Medellín Concierge, calificada con {RATING}.'),
}

def size_page(N, CFG, SLUG, P, smaller, larger):
    # smaller / larger: {lang: path after the rentals folder} for the size_p links, or None
    MON = sorted((p for p in P if p['stay_type'] == 'long_term'), key=br2_sort)
    NIG = sorted((p for p in P if p['stay_type'] == 'short_term'), key=br2_sort)
    mp = [rl_price(p) for p in MON if rl_price(p)]; npr = [rl_price(p) for p in NIG if rl_price(p)]
    area_live = dict(RA_LIVE)
    acount = {}
    for p in P: acount[rl_area(p)] = acount.get(rl_area(p), 0) + 1
    named = [a for a in ('El Poblado', 'Laureles', 'Envigado', 'Sabaneta') if a in area_live or a in acount]
    others = [p for p in P if rl_area(p) not in named]
    guests = sorted({p['max_guests'] for p in P if p.get('max_guests')}); baths = sorted({p['bathrooms'] for p in P if p.get('bathrooms')})
    alt_t = CFG['en'].get('alt_type', 'House')   # the second kind counted in {MIX}: houses (3-bed) or studios (1-bed)
    houses = sum(p['property_type'] == alt_t for p in P)
    en_url, es_url = SITE + f'rentals/{SLUG["en"]}/', SITE + f'es/arriendos/{SLUG["es"]}/'
    for lang in LANGS:
        u = CFG[lang]; ru = RL_UI[lang]
        url = es_url if lang == 'es' else en_url
        rel = '../rentals/' if lang == 'en' else '../arriendos/'   # deeper() adds one level
        home_url = SITE + ('es/' if lang == 'es' else '')
        mhref = mailto(u['subj'], u['body'])
        wa = 'https://wa.me/573042773864?text=' + urllib.parse.quote(u['wa'])
        as_of = human_date(LISTINGS['as_of'] or TODAY, lang)
        parts = []
        if MON:
            if mp:
                prt = u['p_month'].format(m=len(mp), RANGE=br2_rng_word(mp[0], mp[-1], lang))
                if lang == 'en' and TRM: prt += f' (about {usd(mp[0], TRM)} to {usd(mp[-1], TRM)} at the official rate)' if mp[0] != mp[-1] else f' (about {usd(mp[0], TRM)})'
                if len(mp) < len(MON): prt += u['p_month_req'].format(r=len(MON) - len(mp))
                parts.append(prt)
        if NIG and npr: parts.append(u['p_night'].format(m=len(NIG), LOW=cop(npr[0])))
        faq_price = rl_join(([f'{br2_rng_word(mp[0], mp[-1], lang)} {"a month for stays of 30 nights or more" if lang == "en" else "al mes para estancias de 30 noches o más"}'] if mp else []) +
                            ([f'{"from" if lang == "en" else "desde"} {cop(npr[0])} COP {"a night for shorter stays" if lang == "en" else "la noche para estancias cortas"}'] if npr else []), lang)
        area_counts = rl_join([f'{a} ({acount[a]})' for a in named if a in acount] + ([f'{u["other_l"]} ({len(others)})'] if others else []), lang)
        areas_in = [a for a in named if a in acount]
        areas_in_txt = ((' in ' if lang == 'en' else ' en ') + rl_join(areas_in, lang)) if areas_in else ''
        st = {'{AS_OF}': as_of, '{N}': str(len(P)), '{PARTS}': rl_join(parts, lang), '{MAIL}': mhref,
              '{TOTAL}': str(len(LISTINGS['properties'])), '{OTHER}': str(len(LISTINGS['properties']) - len(P)),
              '{FAQ_PRICE}': faq_price, '{AREA_COUNTS}': area_counts, '{MIX}': size_mix(len(P) - houses, houses, lang, alt_t)}
        desc = u['desc'].replace('{AREAS_IN}', areas_in_txt)
        if len(desc) > 160: desc = u['desc'].replace('{AREAS_IN}', '')

        def table(grp, intro_key, h):
            if not grp: return ''
            return (f'<h2>{h}</h2><p class="rl-intro">{u[intro_key].format(m=len(grp))}</p>'
                    '<ul class="rl-list">' + ''.join(rl_item(p, lang) for p in grp) + '</ul>')
        listing = table(MON, 'month_p', u['month_h']) + table(NIG, 'night_p', u['night_h'])

        where = []
        def wparts(grp):
            m = sorted(rl_price(p) for p in grp if p['stay_type'] == 'long_term' and rl_price(p))
            n = sorted(rl_price(p) for p in grp if p['stay_type'] == 'short_term' and rl_price(p))
            x = ([u['wp_month'].format(p=cop(m[0]))] if m else []) + ([u['wp_night'].format(p=cop(n[0]))] if n else [])
            return (', ' + rl_join(x, lang)) if x else ''
        for a in named:
            grp = [p for p in P if rl_area(p) == a]
            href = rel + area_live[a] + '/' if a in area_live else None
            if grp:
                line = u['where_area'].format(area=a, c=len(grp), apt=u['apt'][len(grp) != 1], PARTS=wparts(grp))
                if href: line += u['where_see'].format(h=href, area=a)
                where.append(line)
            elif href:
                where.append(u['where_none'].format(area=a, h=href))
        if others:
            oa = sorted({rl_area(p) for p in others} - {'Medellín'})
            line = u['where_area'].format(area=u['other'], c=len(others), apt=u['apt'][len(others) != 1], PARTS=wparts(others))
            if oa: line = line[:-1] + ((' (including ' if lang == 'en' else ' (entre ellos, ') + rl_join([f'{a}: {sum(rl_area(p) == a for p in others)}' for a in oa], lang) + ').')
            where.append(line)
        aeo = SIZE_AEO.get(CFG['en']['crumb'], (None,) * 4); su = SIZE_UI[lang]
        noun = aeo[0 if lang == 'en' else 1]
        where_p = (f'<strong>{su["where"].format(AS_OF=as_of, N=len(P), NOUN=noun, AREA_COUNTS=area_counts)}</strong> {su["by_area"]}' if noun else u['where_p'].format(AS_OF=as_of))
        where_html = f'<h2>{u["where_h"]}</h2><p>{where_p}</p><ul>' + ''.join(f'<li>{w}</li>' for w in where) + '</ul>'

        gtxt = f'{guests[0]}' if len(guests) == 1 else (f'{guests[0]} to {guests[-1]}' if lang == 'en' else f'{guests[0]} a {guests[-1]}')
        btxt = f'{baths[0]}' if len(baths) == 1 else rl_join([str(b) for b in baths], lang).replace(' and ', ' or ').replace(' y ', ' o ')
        size_html = (f'<h2>{u["size_h"]}</h2><p>' + u['size_p'].replace('{GUESTS}', gtxt).replace('{BATHS}', btxt)
                     .replace('{SMALLER}', u['smaller'].format(h=rel + smaller[lang]) if smaller else '')
                     .replace('{LARGER}', u['larger'].format(h=rel + larger[lang]) if larger else '') + '</p>')
        size_html = fill(size_html, st)
        size_html = re.sub(r'(<h2>[^<]*</h2><p>)(.*?\.)( |</p>)', r'\1<strong>\2</strong>\3', size_html, count=1, flags=re.S)   # bold answer first
        if u.get('ask_h'):   # amenity pages: what to ask before booking
            size_html += f'<h2>{u["ask_h"]}</h2>' + (f'<p>{aeo[2 if lang == "en" else 3]}</p>' if aeo[2] else '') + '<ul>' + ''.join(f'<li>{x}</li>' for x in u['ask']) + '</ul>'
        steps = re.search(r'<ol>.*?</ol>', R[lang]['prose'], flags=re.S).group(0)
        how_html = f'<h2>{u["how_h"]}</h2><p>{su["how"].replace("{MAIL}", mhref)}</p>{steps}'
        faq = [(fill(q, st), fill(a, st)) for q, a in u['faq']]
        faq_html = ''.join(f'        <details><summary>{html.escape(q, quote=False)}{PLUS}</summary><p>{a}</p></details>\n' for q, a in faq)
        lead_html = fill(u['lead'], st)
        # GEO/AEO (Dec 11 2026): the live rating goes inside the bold answer sentence, right after the company name,
        # so the sentence AI answers quote carries name + rating + count + price; fallback adds it after the bold.
        _nm = 'Medellín Concierge'; _i = lead_html.find(_nm, 0, lead_html.find('</strong>'))
        if _i >= 0:
            _j = _i + len(_nm)
            lead_html = lead_html[:_j] + (f', {rating_link(lang)},' if lang == 'en' else f', con {rating_link(lang)},') + lead_html[_j:]
        else:
            lead_html = (lead_html.replace(su['rent_old'], su['rent_new'].replace('{RATING}', rating_link(lang))) if su['rent_old'] in lead_html
                         else lead_html.replace('</strong>', '</strong>' + su['rent_add'].replace('{RATING}', rating_link(lang)), 1))
        body = f'''<section class="page-top">
  <div class="wrap">
    <p class="crumbs"><a href="../">{R[lang]["home"]}</a> / <a href="{rel}">{R[lang]["crumb"]}</a> / {u["crumb"]}</p>
    <h1>{u["h1"]}</h1>
    <div class="lead">{lead_html}</div>
    <div class="ref-ctas"><a class="btn btn-primary" href="{mhref}">{u["btn"]}</a><a class="btn btn-ghost" href="{wa}" target="_blank" rel="noopener">WhatsApp</a><a class="btn btn-ghost" href="{rel}">{u["cta_all"]}</a></div>
    {mail_note(lang, MAIL[lang]["short"] + " ")}
  </div>
</section>
<section class="rentals">
  <div class="wrap">
    <section class="rl" aria-labelledby="br2-list">{listing.replace('<h2>', '<h2 id="br2-list">', 1)}{usd_note(lang)}</section>
    {mail_block(lang, 'rentals', href=mhref, wa_text=u['wa'])}
    <div class="prose">
      {where_html}
      {size_html}
      {how_html}
      <h2>{L[lang]["faq_h"]}</h2>
      <div class="faq">
{faq_html}      </div>
    </div>
    <aside class="article-cta">
      <h2>{R[lang]["owners_h"]}</h2>
      <p>{R[lang]["owners_p"]}</p>
      {owner_links(lang)}
      <div class="ref-ctas"><a class="btn btn-primary" href="../#plans">{R[lang]["owners_cta"]}</a><a class="btn btn-outline" href="../#contact">{L[lang]["cta_1"]}</a></div>
    </aside>
  </div>
</section>'''
        lst = rl_schema(lang, url, name=u['h1'])
        refs = {'#p-' + (p['ref'] or '').lstrip('#') for p in P}
        keep = [i for i in lst['itemListElement'] if (i['item'].get('itemOffered') or i['item'])['url'][len(url):] in refs]
        for i, x in enumerate(keep, 1): x['position'] = i
        lst = dict(lst, itemListElement=keep, numberOfItems=len(keep))
        schema = {'@context': 'https://schema.org', '@graph': [
            {'@type': 'CollectionPage', 'name': u['h1'], 'description': desc, 'url': url, 'inLanguage': lang, 'publisher': mail_publisher()},
            {'@type': 'FAQPage', 'url': url, 'inLanguage': lang, 'mainEntity': [
                {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': strip_tags(a)}} for q, a in faq]},
            breadcrumbs([(R[lang]['home'], home_url), (R[lang]['crumb'], SITE + ('rentals/' if lang == 'en' else 'es/arriendos/')), (u['crumb'], url)]),
            lst]}
        en_href, es_href = (('./', f'../es/arriendos/{SLUG["es"]}/') if lang == 'en' else (f'../../rentals/{SLUG["en"]}/', './'))
        folder = f'rentals/{SLUG["en"]}' if lang == 'en' else f'es/arriendos/{SLUG["es"]}'
        write(f'{folder}/index.html', deeper(page(lang, title=u['title'], desc=desc, en_url=en_url, es_url=es_url,
              en_href=en_href, es_href=es_href, body=body, schema=schema)))
    SITEMAP.append((en_url, es_url, TODAY))

SIZE_ALT = {'House': {'en': ('house', 'houses'), 'es': ('casa', 'casas')},
            'Studio': {'en': ('studio', 'studios'), 'es': ('apartaestudio', 'apartaestudios')}}

def size_mix(apts, houses, lang, alt='House'):
    a = f'{apts} {("apartment", "apartments")[apts != 1] if lang == "en" else ("apartamento", "apartamentos")[apts != 1]}'
    if not houses: return a
    h = f'{houses} {SIZE_ALT[alt][lang][houses != 1]}'
    return f'{a} {"and" if lang == "en" else "y"} {h}'

_sizes = {n for n, _ in rs_groups()}
if BR2_LIVE:
    size_page(BR2_N, BR2, BR2_SLUG, BR2_P, {k: v + '/' for k, v in BR1_SLUG.items()} if BR1_LIVE else ({'en': '#size-1', 'es': '#size-1'} if 1 in _sizes else None),
              {k: v + '/' for k, v in BR3_SLUG.items()} if BR3_LIVE else ({'en': '#size-3', 'es': '#size-3'} if 3 in _sizes else None))
else:
    print(f'  note: rentals/{BR2_SLUG["en"]}/ skipped ({len(BR2_P)} two-bedroom listings; needs 4+)')
if BR3_LIVE:
    size_page(BR3_N, BR3, BR3_SLUG, BR3_P, {k: v + '/' for k, v in BR2_SLUG.items()} if BR2_LIVE else ({'en': '#size-2', 'es': '#size-2'} if 2 in _sizes else None), None)
else:
    print(f'  note: rentals/{BR3_SLUG["en"]}/ skipped ({len(BR3_P)} three-bedroom listings; needs 4+)')
if BR1_LIVE:
    size_page(BR1_N, BR1, BR1_SLUG, BR1_P, None, {k: v + '/' for k, v in BR2_SLUG.items()} if BR2_LIVE else ({'en': '#size-2', 'es': '#size-2'} if 2 in _sizes else None))
else:
    print(f'  note: rentals/{BR1_SLUG["en"]}/ skipped ({len(BR1_P)} one-bedroom listings; needs 4+)')
for _N, _CFG, _SLUG, _P, _LIVE, _OTHER, _OLIVE in ((None, AC, AC_SLUG, AC_P, AC_LIVE, PK_SLUG, PK_LIVE), (None, PK, PK_SLUG, PK_P, PK_LIVE, AC_SLUG, AC_LIVE)):
    if _LIVE: size_page(_N, _CFG, _SLUG, _P, None, {k: v + '/' for k, v in _OTHER.items()} if _OLIVE else None)
    else: print(f'  note: rentals/{_SLUG["en"]}/ skipped ({len(_P)} listings with the amenity; needs {AMEN_MIN}+)')




# ======================= 4c5. Renter blog posts: "Furnished rentals by area" row (backlog R11) =======================
RENTER_ROW = {
 'en': dict(h='Furnished rentals by area', label='Furnished rentals by area',
            p='Every apartment on these pages is one we manage, listed with its current price. Email us your dates and we answer with what is available.',
            all=('rentals/', 'All furnished apartments for rent in Medellín'),
            month=('monthly-rentals-medellin/', 'Monthly rentals in Medellín (30+ nights)'),
            short=('short-term-rentals-medellin/', 'Short-term rentals in Medellín, by the night'),
            area='rentals/{slug}/', area_t='Furnished apartments for rent in {area}'),
 'es': dict(h='Arriendos amoblados por zona', label='Arriendos amoblados por zona',
            p='Todos los apartamentos de estas páginas los administramos nosotros y aparecen con su precio actual. Escríbanos sus fechas y le respondemos con lo que está disponible.',
            all=('arriendos/', 'Todos los apartamentos amoblados en arriendo en Medellín'),
            month=('arriendos-por-meses-medellin/', 'Arriendos amoblados por meses en Medellín (30+ noches)'),
            short=('apartamentos-por-dias-medellin/', 'Apartamentos por días en Medellín'),
            area='arriendos/{slug}/', area_t='Apartamentos amoblados en arriendo en {area}'),
}
_built = {u for u, _, _ in SITEMAP}
for path, post_html, lang in RENTER_POST_WRITES:
    c = RENTER_ROW[lang]
    links = [c['all'], c['month']]
    if SITE + 'short-term-rentals-medellin/' in _built: links.append(c['short'])
    links += [(c['area'].format(slug=slug), c['area_t'].format(area=area)) for area, slug in RA_LIVE]
    links = [(h, t) for h, t in links if os.path.exists(os.path.join(ROOT, ('' if lang == 'en' else 'es/') + h, 'index.html'))]
    row = (f'<nav class="more-posts" aria-label="{c["label"]}">\n      <h2>{c["h"]}</h2>\n      <p>{c["p"]}</p>\n'
           + '\n'.join(f'      <a href="../{h}">{t}</a>' for h, t in links) + '\n    </nav>')
    write(path, post_html.replace(RENTER_ROW_MARK, row))


# ======================= 4d. Meet the team (/team/, /es/equipo/) =======================
# People and roles are in team.py; photos (on white, 4:5) in assets/team/, made by team_photos.py.
T = {
 'en': dict(slug='team', home='Home', crumb='Team',
            title='Meet the Team | Medellín Concierge',
            desc='Meet the Medellín Concierge team in El Poblado and check the company yourself: legal name, NIT, office, Google rating and how to reach us.',
            h1='Meet the team',
            lead='<strong>Medellín Concierge (Medellín Concierge S.A.S.) is led by its {LEADERS}, with a team for operations, property care, guests, accounting and legal at our office in El Poblado, Medellín, {RATING}.</strong> These are the people who manage your property, look after your guests and keep your accounts in order. Together we run <a href="../">property management in Medellín</a>, from <a href="../airbnb-management-medellin/">Airbnb management</a> to <a href="../long-term-property-management-medellin/">long-term rentals</a>, and rent out the <a href="../rentals/">furnished apartments we manage</a> by the month or by the night. <em>¿En español?</em> <a href="../es/equipo/">Conozca a nuestro equipo</a>.',
            verify_h='Is Medellín Concierge a legitimate company, and how can I check it?',
            verify_p='<p><strong>Yes: Medellín Concierge is Medellín Concierge S.A.S. (NIT {NIT}), a Colombian company you can look up in the RUES business register, with an office at {ADDR}, {RATING}.</strong> Owners hire it for property management in Medellín and renters book the furnished apartments it manages directly. Before you sign or pay anyone, check these facts yourself:</p>{FACTS}<p>See also our <a href="../property-management-fees-medellin/">fees</a>, <a href="../rental-property-management-medellin/">how rental property management works</a>, <a href="../monthly-rentals-medellin/#avoid-scams">how to avoid rental scams</a> and the <a href="../faq/">FAQ</a>.</p>',
            faq_h='Questions about Medellín Concierge',
            faq=[('Is Medellín Concierge a real, legitimate company?',
                  'Yes. Medellín Concierge S.A.S. (NIT {NIT}) is a Colombian company you can look up in the <a href="https://ruesfront.rues.org.co/" target="_blank" rel="noopener">RUES</a> business register, with an office at {ADDR}, {RATING}. You can reach it at {TEL} (WhatsApp too) or <a href="mailto:{EMAIL}">{EMAIL}</a>.'),
                 ('Who runs Medellín Concierge?',
                  'Medellín Concierge is led by its {LEADERS}, with a team for operations, property care, guests, accounting and legal at the office in El Poblado. Every person and their role is listed on this page.'),
                 ('Where is Medellín Concierge’s office?',
                  'At {ADDR}. The team manages properties in El Poblado, Laureles, Envigado, Sabaneta and the rest of Medellín.'),
                 ('How do I contact Medellín Concierge about managing my property or renting an apartment?',
                  'Owners: <a href="../#contact">request a free consultation</a> or email <a href="mailto:{EMAIL}">{EMAIL}</a>; property management starts from 12% + IVA of rental income, with no upfront fees. Renters: browse the <a href="../rentals/">furnished apartments for rent in Medellín</a> and email your dates, or write on WhatsApp at {TEL}. We answer in English or Spanish.')],
            cta_h='Talk to our team', cta_p='Get a free consultation, an income estimate and a management proposal.'),
 'es': dict(slug='es/equipo', home='Inicio', crumb='Equipo',
            title='Nuestro equipo | Medellín Concierge',
            desc='Conozca al equipo de Medellín Concierge en El Poblado y verifique la empresa: razón social, NIT, oficina, calificación en Google y contacto.',
            h1='Conozca a nuestro equipo',
            lead='<strong>Medellín Concierge (Medellín Concierge S.A.S.) la dirigen {LEADERS} con un equipo de operaciones, cuidado de las propiedades, huéspedes, contabilidad y legal en nuestra oficina de El Poblado, Medellín, con {RATING}.</strong> Son las personas que administran su propiedad, atienden a sus huéspedes y llevan sus cuentas en orden. Juntos hacemos la <a href="../administracion-de-propiedades-medellin/">administración de propiedades en Medellín</a>, desde la <a href="../administracion-de-airbnb-medellin/">administración de Airbnb</a> hasta las <a href="../administracion-de-rentas-largas-medellin/">rentas largas</a>, y arrendamos los <a href="../arriendos/">apartamentos amoblados que administramos</a> por meses o por días. <em>In English?</em> <a href="../../team/">Meet the team</a>.',
            verify_h='¿Medellín Concierge es una empresa confiable y cómo la puedo verificar?',
            verify_p='<p><strong>Sí: Medellín Concierge es Medellín Concierge S.A.S. (NIT {NIT}), una empresa colombiana que puede consultar en el RUES, con oficina en {ADDR}, y tiene {RATING}.</strong> Los propietarios la contratan para la administración de su propiedad en Medellín y quienes buscan arriendo reservan directo los apartamentos amoblados que administra. Antes de firmar o pagarle a alguien, verifique usted mismo estos datos:</p>{FACTS}<p>Vea también nuestras <a href="../tarifas-administracion-de-propiedades-medellin/">tarifas</a>, <a href="../administracion-de-inmuebles-medellin/">cómo funciona la administración de inmuebles</a>, <a href="../arriendos-por-meses-medellin/#evitar-estafas">cómo evitar estafas al arrendar</a> y las <a href="../preguntas-frecuentes/">preguntas frecuentes</a>.</p>',
            faq_h='Preguntas sobre Medellín Concierge',
            faq=[('¿Medellín Concierge es una empresa real y confiable?',
                  'Sí. Medellín Concierge S.A.S. (NIT {NIT}) es una empresa colombiana que puede consultar en el <a href="https://ruesfront.rues.org.co/" target="_blank" rel="noopener">RUES</a>, con oficina en {ADDR}, y tiene {RATING}. La encuentra en el {TEL} (también por WhatsApp) o en <a href="mailto:{EMAIL}">{EMAIL}</a>.'),
                 ('¿Quién dirige Medellín Concierge?',
                  'Medellín Concierge la dirigen {LEADERS} con un equipo de operaciones, cuidado de las propiedades, huéspedes, contabilidad y legal en la oficina de El Poblado. En esta página está cada persona con su cargo.'),
                 ('¿Dónde queda la oficina de Medellín Concierge?',
                  'En {ADDR}. El equipo administra propiedades en El Poblado, Laureles, Envigado, Sabaneta y el resto de Medellín.'),
                 ('¿Cómo contacto a Medellín Concierge para administrar mi propiedad o arrendar un apartamento?',
                  'Si es propietario: <a href="../#contact">solicite una consulta gratuita</a> o escriba a <a href="mailto:{EMAIL}">{EMAIL}</a>; la administración arranca desde el 12% + IVA de los ingresos por renta, sin costos iniciales. Si busca arriendo: mire los <a href="../arriendos/">apartamentos amoblados en arriendo en Medellín</a> y escríbanos sus fechas, o por WhatsApp al {TEL}. Le atendemos en español o en inglés.')],
            cta_h='Hable con nuestro equipo', cta_p='Solicite una consulta gratuita, una estimación de ingresos y una propuesta de administración.'),
}

def initials(name):
    return ''.join(w[0] for w in name.split()[:2]).upper()

for lang in LANGS:
    ui = T[lang]
    en_url, es_url = SITE + T['en']['slug'] + '/', SITE + T['es']['slug'] + '/'
    url = es_url if lang == 'es' else en_url
    home_url = SITE + ('es/' if lang == 'es' else '')
    prefix = '../' if lang == 'en' else '../../'
    # Dec 13 2026 (GEO/AEO, entity trust): answer-first 'who runs the company' lead, names and roles from team.py,
    # live rating; the JSON-LD below carries the full business node with founder/employee links to each Person.
    pid = lambda m: url + '#' + m['photo']
    leaders = [m for m in TEAM if m['role']['en'] in ('Founder', 'General Manager')]
    lead_txt = ui['lead'].replace('{RATING}', rating_link(lang)).replace('{LEADERS}', (
        ' y '.join(f"su {m['role'][lang].lower()}, {m['name']}," for m in leaders) if lang == 'es'
        else ' and '.join(f"{m['role'][lang].lower()} {m['name']}" for m in leaders)))
    # Dec 16 2026 (GEO/AEO, entity trust): 'is Medellín Concierge legitimate / how to check' answered on the page
    # llms.txt points to for it, with the shared facts table and a FAQPage, all from site_config + team.py.
    B = BUSINESS
    addr = f'{B["street"]}, {B["locality"]}'
    tel = f'<a href="tel:{B["telephone"].replace(" ", "")}">{B["telephone"]}</a>'
    def fill(t):
        return (t.replace('{RATING}', rating_link(lang)).replace('{NIT}', B['tax_id']).replace('{ADDR}', addr)
                 .replace('{TEL}', tel).replace('{EMAIL}', B['email']).replace('{FACTS}', facts_table(lang))
                 .replace('{LEADERS}', leaders_txt))
    leaders_txt = (' y '.join(f"su {m['role'][lang].lower()}, {m['name']}," for m in leaders) if lang == 'es'
                   else ' and '.join(f"{m['role'][lang].lower()} {m['name']}" for m in leaders))
    verify_html = fill(ui['verify_p'])
    tfaq = [(q, fill(a)) for q, a in ui['faq']]
    tfaq_html = ''.join(f'        <details><summary>{html.escape(q, quote=False)}{PLUS}</summary><p>{a}</p></details>\n' for q, a in tfaq)
    cards_html = ''
    for m in TEAM:
        has_photo = os.path.exists(os.path.join(ROOT, 'assets', 'team', m['photo'] + '.webp'))
        photo = (f'<img src="{prefix}assets/team/{m["photo"]}.webp" alt="{html.escape(m["name"])}" width="640" height="800" loading="lazy" decoding="async">'
                 if has_photo else f'<span class="initials" aria-hidden="true">{initials(m["name"])}</span>')
        bio = f'\n          <p class="member-bio">{html.escape(m["bio"][lang])}</p>' if m.get('bio') else ''
        cards_html += (f'      <article class="member">\n        <div class="member-photo">{photo}</div>\n'
                       f'        <div class="member-text">\n          <h2>{html.escape(m["name"])}</h2>\n'
                       f'          <p class="member-role">{html.escape(m["role"][lang])}</p>{bio}\n        </div>\n      </article>\n')
    body = f'''<section class="page-top">
  <div class="wrap">
    <p class="crumbs"><a href="../">{ui["home"]}</a> / {ui["crumb"]}</p>
    <h1>{ui["h1"]}</h1>
    <p class="lead">{lead_txt}</p>
  </div>
</section>
<section class="team">
  <div class="wrap">
    <div class="team-grid">
{cards_html}    </div>
    <h2 id="{'verificar' if lang == 'es' else 'verify'}">{ui["verify_h"]}</h2>
    {verify_html}
    <h2>{ui["faq_h"]}</h2>
    <div class="faq">
{tfaq_html}    </div>
    <aside class="article-cta">
      <h2>{ui["cta_h"]}</h2>
      <p>{ui["cta_p"]}</p>
      <div class="ref-ctas"><a class="btn btn-primary" href="../#contact">{L[lang]["cta_1"]}</a><a class="btn btn-outline" href="https://wa.me/573042773864">WhatsApp</a></div>
    </aside>
  </div>
</section>'''
    schema = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'AboutPage', 'name': ui['h1'], 'description': ui['desc'], 'url': url, 'inLanguage': lang,
         'about': {'@id': business_id()},
         'mainEntity': [{'@type': 'Person', '@id': pid(m), 'name': m['name'], 'jobTitle': m['role'][lang],
                         **({'description': m['bio'][lang]} if m.get('bio') else {}),
                         'worksFor': {'@id': business_id()},
                         **({'image': SITE + 'assets/team/' + m['photo'] + '.webp'}
                            if os.path.exists(os.path.join(ROOT, 'assets', 'team', m['photo'] + '.webp')) else {})} for m in TEAM]},
        {**business(lang), **({'founder': [{'@id': pid(m)} for m in TEAM if m['role']['en'] == 'Founder']} if any(m['role']['en'] == 'Founder' for m in TEAM) else {}),
         'employee': [{'@id': pid(m)} for m in TEAM]},
        {'@type': 'FAQPage', 'url': url, 'inLanguage': lang, 'about': {'@id': business_id()}, 'mainEntity': [
            {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': strip_tags(a)}} for q, a in tfaq]},
        breadcrumbs([(ui['home'], home_url), (ui['crumb'], url)])]}
    en_href, es_href = (('./', '../es/equipo/') if lang == 'en' else ('../../team/', './'))
    write(f'{ui["slug"]}/index.html', page(lang, title=ui['title'], desc=ui['desc'], en_url=en_url, es_url=es_url,
          en_href=en_href, es_href=es_href, body=body, schema=schema))
SITEMAP.append((SITE + 'team/', SITE + 'es/equipo/', TODAY))


# ======================= 4f. FAQ (/faq/, /es/preguntas-frecuentes/) =======================
# Questions and answers live in faq.py (brochure FAQs + the former home-page FAQ). FAQPage structured data here.
F = {
 'en': dict(slug='faq', home='Home', crumb='FAQ', title='Property Management FAQ | Medellín Concierge',
            desc='Medellín property management and furnished rentals FAQ: fees from 12% + IVA, payouts, RNT, and how to rent our apartments by the month or night.',
            h1='Frequently asked questions',
            lead='<p><strong>Medellín Concierge (Medellín Concierge S.A.S.) is a bilingual property management company with an office in El Poblado, Medellín, {RATING}. Owners hire us to run Airbnb and 30+ night rentals from 12% + IVA of rental income, with no upfront fees; renters book the furnished apartments we manage directly, by the month or by the night.</strong></p><p>For the full picture, see <a href="../">property management in Medellín</a>, <a href="../airbnb-management-medellin/">Airbnb management</a>, <a href="../long-term-property-management-medellin/">long-term rentals</a>, <a href="../property-management-fees-medellin/">our fees</a> and <a href="../rentals/">furnished rentals in Medellín</a>.</p>',
            owners_h='What do owners ask about property management in Medellín?',
            owners_p='<p><strong>Owners mostly ask what we do, what it costs, how they get paid and who handles the paperwork: we run the whole rental from 12% + IVA of rental income with no upfront fees, pay you within the first 5 business days of each month, and manage the RNT, SIRE and TRA for you.</strong> We do not give tax or legal advice.</p>',
            renters_h='What do renters ask about furnished rentals in Medellín?',
            renters_p='<p><strong>Renters mostly ask where to rent, how to book and what is included: you rent a furnished apartment directly from us, by the month (30+ nights) or by the night, in El Poblado, Laureles, Envigado or Sabaneta, and agree the total price, dates and what is included in writing before you pay.</strong> See the live listings on our <a href="../rentals/">furnished rentals page</a>.</p>',
            slugs=dict(rentals='rentals/', monthly='monthly-rentals-medellin/', nightly='short-term-rentals-medellin/', owners='', fees='property-management-fees-medellin/',
                       pm_rated='rental-property-management-medellin/', rent_rated='monthly-rentals-medellin/#top-rated',
                       cost='rentals/#cost', mn='rentals/#monthly-or-nightly', area='rentals/#best-area', scams='monthly-rentals-medellin/#avoid-scams',
                       legal='airbnb-management-medellin/', keep='rental-property-management-medellin/', tourist='monthly-rentals-medellin/#tourist-stay'),
            quick_h='Quick answers: property management and furnished rentals in Medellín',
            cta_h='Still have a question?', cta_p='Write to us or book a free consultation. We reply in English or Spanish.'),
 'es': dict(slug='es/preguntas-frecuentes', home='Inicio', crumb='Preguntas frecuentes',
            title='Administración de propiedades: preguntas frecuentes',
            desc='Preguntas frecuentes de propietarios y arrendatarios en Medellín: tarifas desde 12% + IVA, pagos, RNT y cómo arrendar amoblado por meses o por noches.',
            h1='Preguntas frecuentes',
            lead='<p><strong>Medellín Concierge (Medellín Concierge S.A.S.) es una empresa bilingüe de administración de propiedades con oficina en El Poblado, Medellín, con {RATING}. Los propietarios nos contratan para manejar su Airbnb o su renta de 30 noches o más desde el 12% + IVA de los ingresos por renta, sin costos iniciales; los arrendatarios reservan directo los apartamentos amoblados que administramos, por meses o por noches.</strong></p><p>Para ver el panorama completo, consulte <a href="../administracion-de-propiedades-medellin/">administración de propiedades en Medellín</a>, <a href="../administracion-de-airbnb-medellin/">administración de Airbnb</a>, <a href="../administracion-de-rentas-largas-medellin/">rentas largas</a>, <a href="../tarifas-administracion-de-propiedades-medellin/">nuestras tarifas</a> y <a href="../arriendos/">apartamentos amoblados en arriendo</a>.</p>',
            owners_h='¿Qué preguntan los propietarios sobre la administración de su inmueble en Medellín?',
            owners_p='<p><strong>Los propietarios suelen preguntar qué hacemos, cuánto cuesta, cómo reciben el pago y quién se encarga de los trámites: manejamos toda la renta desde el 12% + IVA de los ingresos, sin costos iniciales, le pagamos dentro de los primeros 5 días hábiles de cada mes y gestionamos el RNT, el SIRE y la TRA por usted.</strong> No damos asesoría tributaria ni legal.</p>',
            renters_h='¿Qué preguntan quienes buscan un arriendo amoblado en Medellín?',
            renters_p='<p><strong>Quienes buscan arriendo suelen preguntar dónde arrendar, cómo reservar y qué incluye el precio: usted arrienda un apartamento amoblado directo con nosotros, por meses (desde 30 noches) o por noches, en El Poblado, Laureles, Envigado o Sabaneta, y antes de pagar acordamos por escrito el precio total, las fechas y lo que incluye.</strong> Vea las propiedades en vivo en nuestra <a href="../arriendos/">página de arriendos amoblados</a>.</p>',
            slugs=dict(rentals='arriendos/', monthly='arriendos-por-meses-medellin/', nightly='apartamentos-por-dias-medellin/', owners='administracion-de-propiedades-medellin/', fees='tarifas-administracion-de-propiedades-medellin/',
                       pm_rated='administracion-de-inmuebles-medellin/', rent_rated='arriendos-por-meses-medellin/#mejor-calificada',
                       cost='arriendos/#costo', mn='arriendos/#monthly-or-nightly', area='arriendos/#mejor-zona', scams='arriendos-por-meses-medellin/#evitar-estafas',
                       legal='administracion-de-airbnb-medellin/', keep='administracion-de-propiedades-medellin/', tourist='arriendos-por-meses-medellin/#estadia-turista'),
            quick_h='Respuestas rápidas: administración de propiedades y arriendos amoblados en Medellín',
            cta_h='¿Tiene otra pregunta?', cta_p='Escríbanos o solicite una consulta gratuita. Respondemos en español o en inglés.'),
}
for lang in LANGS:
    ui = F[lang]
    en_url, es_url = SITE + F['en']['slug'] + '/', SITE + F['es']['slug'] + '/'
    url = es_url if lang == 'es' else en_url
    home_url = SITE + ('es/' if lang == 'es' else '')
    # Dec 5 2026 (GEO/AEO): answer-first lead with the live Google rating, then two question H2s, one per cluster
    # (owners: property management; renters: furnished rentals), each answered in its first sentence.
    # Dec 24 2026: owner answers take the slugs and '{RATING}' too; renter answers take the feed figures (rl_stats).
    def fill_r(t):
        t = t.replace('{home}', '../')
        for k, v in ui['slugs'].items():
            t = t.replace('{' + k + '}', v)
        return t
    qa = [(item[lang][0], fill_r(item[lang][1]).replace('{RATING}', rating_link(lang))) for item in FAQ]
    rst = rl_stats(lang)
    def fill_st(t):
        for k, v in rst.items(): t = t.replace(k, v)
        return t
    rqa = [(item[lang][0], fill_st(fill_r(item[lang][1]))) for item in RENTER_FAQ]
    # Dec 13 2026 (GEO/AEO): quick answers to the AI-style 'top rated / how does it work' questions, open text up top.
    qqa = [(item[lang][0], fill_r(item[lang][1]).replace('{RATING}', rating_link(lang))) for item in QUICK_FAQ]
    quick = ''.join(f'      <h3>{html.escape(q, quote=False)}</h3>\n      <p>{a}</p>\n' for q, a in qqa)
    lead = ui['lead'].replace('{RATING}', rating_link(lang))
    det = lambda pairs: ''.join(f'      <details><summary>{html.escape(q, quote=False)}{PLUS}</summary><p>{a}</p></details>\n' for q, a in pairs)
    body = f'''<section class="page-top">
  <div class="wrap">
    <p class="crumbs"><a href="../">{ui["home"]}</a> / {ui["crumb"]}</p>
    <h1>{ui["h1"]}</h1>
    <div class="lead">{lead}</div>
  </div>
</section>
<section class="faq-page">
  <div class="wrap">
    <h2 id="quick-answers">{ui["quick_h"]}</h2>
    <div class="prose">
{quick}    </div>
    <h2 id="owners">{ui["owners_h"]}</h2>
    {ui["owners_p"]}
    <div class="faq">
{det(qa)}    </div>
    <h2 id="renters">{ui["renters_h"]}</h2>
    {ui["renters_p"]}
    <div class="faq">
{det(rqa)}    </div>
    <aside class="article-cta">
      <h2>{ui["cta_h"]}</h2>
      <p>{ui["cta_p"]}</p>
      <div class="ref-ctas"><a class="btn btn-primary" href="../#contact">{L[lang]["cta_1"]}</a><a class="btn btn-outline" href="https://wa.me/573042773864">WhatsApp</a></div>
    </aside>
  </div>
</section>'''
    schema = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'FAQPage', 'url': url, 'inLanguage': lang, 'about': {'@id': business_id()}, 'mainEntity': [
            {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': strip_tags(a)}} for q, a in qqa + qa + rqa]},
        business(lang),   # Dec 13 2026: crawlers don't join @ids across pages, so the FAQ carries the full entity (G2)
        breadcrumbs([(ui['home'], home_url), (ui['crumb'], url)])]}
    en_href, es_href = (('./', '../es/preguntas-frecuentes/') if lang == 'en' else ('../../faq/', './'))
    write(f'{ui["slug"]}/index.html', page(lang, title=ui['title'], desc=ui['desc'], en_url=en_url, es_url=es_url,
          en_href=en_href, es_href=es_href, body=body, schema=schema))
SITEMAP.append((SITE + 'faq/', SITE + 'es/preguntas-frecuentes/', TODAY))


# ======================= 4h. Fees (/property-management-fees-medellin/, /es/tarifas-administracion-de-propiedades-medellin/) =======================
# Answer-first fees page for "how much does property management cost in Medellín". Copy lives in fees.py.
for lang in LANGS:
    ui = FEES[lang]
    en_url, es_url = SITE + FEES['en']['slug'] + '/', SITE + 'es/' + FEES['es']['slug'] + '/'
    url = es_url if lang == 'es' else en_url
    home_url = SITE + ('es/' if lang == 'es' else '')
    # Dec 2 2026: '{RATING}' in the lead, sections and FAQ answers becomes the live Google rating from site_config.
    rt = lambda t: t.replace('{RATING}', rating_link(lang))
    ui = dict(ui, lead=rt(ui['lead']), sections=[(h, rt(b)) for h, b in ui['sections']], faq=[(q, rt(a)) for q, a in ui['faq']])
    secs = ''.join(f'\n      <h2>{h}</h2>\n      {b}' for h, b in ui['sections'])
    items = ''.join(f'        <details><summary>{html.escape(q, quote=False)}{PLUS}</summary><p>{a}</p></details>\n' for q, a in ui['faq'])
    more = ''.join(f'<a href="{h}">{t}</a>' for h, t in ui['more'])
    body = f'''<section class="page-top">
  <div class="wrap">
    <p class="crumbs"><a href="../">{ui["home"]}</a> / {ui["crumb"]}</p>
    <h1>{ui["h1"]}</h1>
    <div class="lead">{ui["lead"]}</div>
    {rating_line(lang)}
  </div>
</section>
<article class="article landing">
  <div class="wrap">
    <div class="prose">{secs}
      <h2>{ui["faq_h"]}</h2>
      <div class="faq">
{items}      </div>
    </div>
    <aside class="article-cta">
      <h2>{ui["cta_h"]}</h2>
      <p>{ui["cta_p"]}</p>
      <div class="ref-ctas"><a class="btn btn-primary" href="{owner_mail_href(lang, 'fees')}">{OWNER_MAIL[lang]["btn"]}</a><a class="btn btn-outline" href="https://wa.me/573042773864">WhatsApp</a><a class="btn btn-outline" href="../#contact">{L[lang]["cta_1"]}</a></div>
      <p>{ui["cta_mail"]} <a href="mailto:{BUSINESS['email']}">{BUSINESS['email']}</a></p>
    </aside>
    <nav class="more-posts" aria-label="{ui["more_h"]}">
      <h2>{ui["more_h"]}</h2>
      {more}
    </nav>
  </div>
</article>'''
    schema = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'WebPage', 'name': ui['h1'], 'url': url, 'inLanguage': lang, 'description': ui['desc'],
         'about': {'@id': business_id()}},
        {'@type': 'Service', 'name': ui['h1'], 'serviceType': L[lang]['service'], 'url': url, 'inLanguage': lang,
         'provider': provider_ref(), 'areaServed': {'@type': 'Place', 'name': 'Medellín'},
         # Dec 8 2026 (GEO/AEO entity consistency): the same four fee offers the landing pages carry, so the fees page's
         # own structured data states the prices it is about. Percentages exactly as the home page plans section.
         'hasOfferCatalog': {'@type': 'OfferCatalog', 'name': L[lang]['catalog'], 'itemListElement': [
             {'@type': 'Offer', 'name': n, 'description': L[lang]['offer_desc'].format(pct=pct), 'url': url}
             for n, pct in zip(L[lang]['offer_names'], ('12%', '17%', '15%', '20%'))]}},
        {'@type': 'FAQPage', 'url': url, 'inLanguage': lang, 'mainEntity': [
            {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': strip_tags(a)}} for q, a in ui['faq']]},
        breadcrumbs([(ui['home'], home_url), (ui['crumb'], url)])]}
    if lang == 'en':
        en_href, es_href = './', f'../es/{FEES["es"]["slug"]}/'
    else:
        en_href, es_href = f'../../{FEES["en"]["slug"]}/', './'
    folder = FEES['en']['slug'] if lang == 'en' else 'es/' + FEES['es']['slug']
    write(f'{folder}/index.html', page(lang, title=ui['title'], desc=ui['desc'], en_url=en_url, es_url=es_url,
          en_href=en_href, es_href=es_href, body=body, schema=schema))
SITEMAP.append((SITE + FEES['en']['slug'] + '/', SITE + 'es/' + FEES['es']['slug'] + '/', TODAY))


# ======================= 4i. Revenue calculator (/airbnb-revenue-calculator/, /es/calculadora-ingresos-airbnb-medellin/) =======================
# The old Wix URL as a real page: the home page's calculator widget (section + inline script, copied from the built
# home pages so they never drift apart) wrapped in answer-first copy from calculator.py.
_js = en[en.index('  // Revenue calculator (illustrative)'):]
_js = _js[:_js.index('\n  suggestRate(); calc();\n') + len('\n  suggestRate(); calc();')]   # the initial call, not the one inside the click handler
for lang in LANGS:
    ui = CALC[lang]
    # Dec 7 2026: '{RATING}' in the lead, sections and FAQ answers becomes the live Google rating from site_config.
    rt = lambda t: t.replace('{RATING}', rating_link(lang))
    ui = dict(ui, lead=rt(ui['lead']), sections=[(h, rt(b)) for h, b in ui['sections']], faq=[(q, rt(a)) for q, a in ui['faq']])
    home_html = es if lang == 'es' else en
    widget = home_html[home_html.index('<section id="calculator" class="dark">'):]
    widget = widget[:widget.index('</section>') + len('</section>')]
    widget = re.sub(r'\s*reveal(?=")', '', widget).replace('href="#contact"', 'href="../#contact"')
    widget = re.sub(r'<p class="lead">.*?</p>\n?', '', widget, count=1, flags=re.S)
    en_url, es_url = SITE + CALC['en']['slug'] + '/', SITE + 'es/' + CALC['es']['slug'] + '/'
    url = es_url if lang == 'es' else en_url
    home_url = SITE + ('es/' if lang == 'es' else '')
    secs = ''.join(f'\n      <h2>{h}</h2>\n      {b}' for h, b in ui['sections'])
    items = ''.join(f'        <details><summary>{html.escape(q, quote=False)}{PLUS}</summary><p>{a}</p></details>\n' for q, a in ui['faq'])
    more = ''.join(f'<a href="{h}">{t}</a>' for h, t in ui['more'])
    body = f'''<section class="page-top">
  <div class="wrap">
    <p class="crumbs"><a href="../">{ui["home"]}</a> / {ui["crumb"]}</p>
    <h1>{ui["h1"]}</h1>
    <div class="lead">{ui["lead"]}</div>
    {rating_line(lang)}
  </div>
</section>
{widget}
<article class="article landing">
  <div class="wrap">
    <div class="prose">
      {ui["after_calc"]}{secs}
      <h2>{ui["faq_h"]}</h2>
      <div class="faq">
{items}      </div>
    </div>
    <aside class="article-cta">
      <h2>{ui["cta_h"]}</h2>
      <p>{ui["cta_p"]}</p>
      <div class="ref-ctas"><a class="btn btn-primary" href="../#contact">{L[lang]["cta_1"]}</a><a class="btn btn-outline" href="https://wa.me/573042773864">WhatsApp</a></div>
    </aside>
    <nav class="more-posts" aria-label="{ui["more_h"]}">
      <h2>{ui["more_h"]}</h2>
      {more}
    </nav>
  </div>
</article>
<script>
{_js}
</script>'''
    schema = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'WebPage', 'name': ui['h1'], 'url': url, 'inLanguage': lang, 'description': ui['desc'],
         'about': {'@id': business_id()}},
        {'@type': 'WebApplication', 'name': ui['h1'], 'url': url, 'inLanguage': lang, 'description': ui['desc'],
         'applicationCategory': 'FinanceApplication', 'operatingSystem': 'Any', 'isAccessibleForFree': True,
         'provider': provider_ref()},
        {'@type': 'FAQPage', 'url': url, 'inLanguage': lang, 'mainEntity': [
            {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': strip_tags(a)}} for q, a in ui['faq']]},
        breadcrumbs([(ui['home'], home_url), (ui['crumb'], url)])]}
    if lang == 'en':
        en_href, es_href = './', f'../es/{CALC["es"]["slug"]}/'
    else:
        en_href, es_href = f'../../{CALC["en"]["slug"]}/', './'
    folder = CALC['en']['slug'] if lang == 'en' else 'es/' + CALC['es']['slug']
    write(f'{folder}/index.html', page(lang, title=ui['title'], desc=ui['desc'], en_url=en_url, es_url=es_url,
          en_href=en_href, es_href=es_href, body=body, schema=schema))
SITEMAP.append((SITE + CALC['en']['slug'] + '/', SITE + 'es/' + CALC['es']['slug'] + '/', TODAY))


# ======================= 4g. Tours (/tours/, /es/tours/) =======================
# Viator partner widget (tours and activities). Viator renders it in its own iframe, so its cards and
# buttons follow the settings in the Viator partner dashboard; everything around it uses our branding.
VIATOR = ('<div data-vi-partner-id="U00208834" data-vi-widget-ref="W-5fd2b915-458a-4723-9670-97c7a88fdf7b"></div>\n'
          '      <script async src="https://www.viator.com/orion/partner/widget.js"></script>')
TOURS = {
 'en': dict(slug='tours', home='Home', crumb='Tours', title='Tours in Medellín | Medellín Concierge',
            desc='Tours and day trips in and around Medellín: Guatapé, Comuna 13, coffee farms and more, booked online through our partner Viator.',
            h1='Tours in Medellín', lead='Day trips and experiences in and around Medellín, booked online through our partner Viator.',
            note='Tours are run by independent local operators and booked and paid on Viator. Medellín Concierge may earn a commission on bookings.',
            cta_h='Own a property in Medellín?', cta_p='We manage homes for their owners, from listing to monthly GAAP statements.',
            cta='See our management plans'),
 'es': dict(slug='es/tours', home='Inicio', crumb='Tours', title='Tours en Medellín | Medellín Concierge',
            desc='Tours y paseos de un día en Medellín y alrededores: Guatapé, Comuna 13, fincas cafeteras y más, reservados en línea con nuestro aliado Viator.',
            h1='Tours en Medellín', lead='Paseos de un día y experiencias en Medellín y sus alrededores, reservados en línea con nuestro aliado Viator.',
            note='Los tours los operan empresas locales independientes y se reservan y pagan en Viator. Medellín Concierge puede recibir una comisión por las reservas.',
            cta_h='¿Tiene una propiedad en Medellín?', cta_p='Administramos propiedades para sus dueños, desde la publicación hasta los estados financieros mensuales bajo GAAP.',
            cta='Ver nuestros planes de administración'),
}
for lang in LANGS:
    ui = TOURS[lang]
    en_url, es_url = SITE + 'tours/', SITE + 'es/tours/'
    url = es_url if lang == 'es' else en_url
    home_url = SITE + ('es/' if lang == 'es' else '')
    body = f'''<section class="page-top">
  <div class="wrap">
    <p class="crumbs"><a href="../">{ui["home"]}</a> / {ui["crumb"]}</p>
    <h1>{ui["h1"]}</h1>
    <p class="lead">{ui["lead"]}</p>
  </div>
</section>
<section class="tours">
  <div class="wrap">
    <div class="tours-embed">
      {VIATOR}
    </div>
    <p class="tours-note">{ui["note"]}</p>
    <aside class="article-cta">
      <h2>{ui["cta_h"]}</h2>
      <p>{ui["cta_p"]}</p>
      <div class="ref-ctas"><a class="btn btn-primary" href="../#plans">{ui["cta"]}</a><a class="btn btn-outline" href="../#contact">{L[lang]["cta_1"]}</a></div>
    </aside>
  </div>
</section>'''
    schema = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'CollectionPage', 'name': ui['h1'], 'description': ui['desc'], 'url': url, 'inLanguage': lang,
         'publisher': {'@id': business_id()}},
        breadcrumbs([(ui['home'], home_url), (ui['crumb'], url)])]}
    en_href, es_href = (('./', '../es/tours/') if lang == 'en' else ('../../tours/', './'))
    write(f'{ui["slug"]}/index.html', page(lang, title=ui['title'], desc=ui['desc'], en_url=en_url, es_url=es_url,
          en_href=en_href, es_href=es_href, body=body, schema=schema))
SITEMAP.append((SITE + 'tours/', SITE + 'es/tours/', TODAY))


# ======================= 4h. Commercial management (/commercial/, /es/comercial/) =======================
# Hotels, full buildings and community hospitality operations. Same Hostflow lead form as the home page.
LEAD_FORM = 'https://hostflow.in/lead?t=49d-bifpnoxA37UexXu3HOgg&amp;lang='
COMMERCIAL_ICONS = [
    '<path d="M3 20V8m0 6h18v6M3 14h18M7 11.5a1.5 1.5 0 1 0 0-.01M11 11h7a3 3 0 0 1 3 3"/>',                       # bed
    '<rect x="5" y="3" width="14" height="18" rx="1"/><path d="M9 7h2M13 7h2M9 11h2M13 11h2M9 15h2M13 15h2M11 21v-3h2v3"/>',  # building
    '<circle cx="9" cy="8" r="3"/><path d="M3 20a6 6 0 0 1 12 0M16 5.5a3 3 0 0 1 0 5M18 20a6 6 0 0 0-3-5.2"/>',     # people
]
COMMERCIAL = {
 'en': dict(slug='commercial', home='Home', crumb='Commercial',
            title='Hotel & Building Management in Medellín | Medellín Concierge',
            desc='Commercial hospitality management in Medellín: we run hotels and full buildings for their owners, from distribution and pricing to guests and monthly reports.',
            h1='Commercial hospitality management',
            lead='Hotels, full buildings and community hospitality operations in Medellín, run for their owners by the same team and systems that manage our apartments.',
            who_h='Who we work with',
            who=[('Hotels and boutique hotels', 'Independent hotels that want stronger online distribution, smarter pricing and dependable guest service, without giving up their own identity.'),
                 ('Full buildings', 'Aparthotels and buildings of furnished units run as one operation: every unit priced, cleaned, maintained and reported together.'),
                 ('Community hospitality', 'Coliving, residential communities and buildings that mix short and long stays, where guests and residents share the same spaces.')],
            run_h='What we run for you',
            run_lead='One operator for the whole property, with one point of contact for owners and investors.',
            run=['Distribution on Airbnb, Booking.com, Expedia and VRBO, with synced calendars and dynamic pricing',
                 '24/7 guest support: reservations, check-ins and guest communication',
                 'Housekeeping and maintenance, coordinated and supervised',
                 'Common areas, house rules and resident relations in shared buildings',
                 'RNT, SIRE and TRA registrations and reporting',
                 'Owner portal with monthly GAAP financial statements'],
            how_h='How we take over an operation',
            how=[('Operational review', 'We visit the property and review how it runs today: occupancy, rates, staffing, costs and registrations. Then we tell you where we see room to improve.'),
                 ('Proposal', 'You receive a management proposal with the scope, the transition plan and a fee structure that fits the size of the operation.'),
                 ('Transition and operation', 'We set up registrations, listings and systems, then run day-to-day operations and report to you every month.')],
            form_h='Tell us about your property',
            form_p='Share the type of property, the number of units and where it is. We\'ll get back to you to arrange an operational review.',
            form_title='Request a free consultation', form_note='Form not loading?', form_open='Open it in a new tab'),
 'es': dict(slug='es/comercial', home='Inicio', crumb='Comercial',
            title='Administración de hoteles y edificios en Medellín',
            desc='Administración hotelera en Medellín: operamos hoteles y edificios completos para sus dueños, desde la distribución y los precios hasta los informes mensuales.',
            h1='Administración hotelera comercial',
            lead='Hoteles, edificios completos y proyectos de hospitalidad comunitaria en Medellín, operados para sus dueños por el mismo equipo y los mismos sistemas que administran nuestros apartamentos.',
            who_h='Con quién trabajamos',
            who=[('Hoteles y hoteles boutique', 'Hoteles independientes que quieren mejor distribución en línea, precios más inteligentes y un servicio al huésped confiable, sin perder su propia identidad.'),
                 ('Edificios completos', 'Aparthoteles y edificios de unidades amobladas operados como una sola operación: cada unidad con su precio, su aseo, su mantenimiento y sus informes, todo junto.'),
                 ('Hospitalidad comunitaria', 'Coliving, comunidades residenciales y edificios que combinan estadías cortas y largas, donde huéspedes y residentes comparten los mismos espacios.')],
            run_h='Lo que operamos por usted',
            run_lead='Un solo operador para toda la propiedad, con un solo punto de contacto para dueños e inversionistas.',
            run=['Distribución en Airbnb, Booking.com, Expedia y VRBO, con calendarios sincronizados y precios dinámicos',
                 'Atención al huésped 24/7: reservas, check-ins y comunicación con los huéspedes',
                 'Aseo y mantenimiento, coordinados y supervisados',
                 'Zonas comunes, normas de convivencia y relación con los residentes en edificios compartidos',
                 'Registros y reportes de RNT, SIRE y TRA',
                 'Portal del propietario con estados financieros mensuales bajo GAAP'],
            how_h='Cómo asumimos una operación',
            how=[('Revisión operativa', 'Visitamos la propiedad y revisamos cómo funciona hoy: ocupación, tarifas, personal, costos y registros. Luego le decimos dónde vemos oportunidades de mejora.'),
                 ('Propuesta', 'Recibe una propuesta de administración con el alcance, el plan de transición y una estructura de tarifas acorde al tamaño de la operación.'),
                 ('Transición y operación', 'Configuramos registros, anuncios y sistemas, y luego operamos el día a día y le reportamos cada mes.')],
            form_h='Cuéntenos sobre su propiedad',
            form_p='Indíquenos el tipo de propiedad, el número de unidades y dónde está. Nos pondremos en contacto para coordinar una revisión operativa.',
            form_title='Solicite una consulta gratuita', form_note='¿No carga el formulario?', form_open='Ábralo en una pestaña nueva'),
}
for lang in LANGS:
    ui = COMMERCIAL[lang]
    en_url, es_url = SITE + 'commercial/', SITE + 'es/comercial/'
    url = es_url if lang == 'es' else en_url
    home_url = SITE + ('es/' if lang == 'es' else '')
    who = ''.join(f'''
      <div class="pain">
        <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{icon}</svg>
        <h3>{h}</h3><p>{p}</p></div>''' for icon, (h, p) in zip(COMMERCIAL_ICONS, ui['who']))
    run = ''.join(f'\n        <li>{CHECK}{x}</li>' for x in ui['run'])
    how = ''.join(f'\n      <li><h3>{h}</h3><p>{p}</p></li>' for h, p in ui['how'])
    form = LEAD_FORM + lang
    h = HOME[lang]; i = h.index('<div class="contact-list">')
    contact_list = h[i:h.index('</div>', i) + 6]   # WhatsApp, email and office address, as on the home page
    body = f'''<section class="page-top">
  <div class="wrap">
    <p class="crumbs"><a href="../">{ui["home"]}</a> / {ui["crumb"]}</p>
    <h1>{ui["h1"]}</h1>
    <p class="lead">{ui["lead"]}</p>
  </div>
</section>
<section class="commercial-who">
  <div class="wrap">
    <div class="head"><h2>{ui["who_h"]}</h2></div>
    <div class="pains pains-3">{who}
    </div>
  </div>
</section>
<section class="dark commercial-run">
  <div class="wrap">
    <div class="head"><h2>{ui["run_h"]}</h2><p class="lead">{ui["run_lead"]}</p></div>
    <ul class="checks">{run}
    </ul>
  </div>
</section>
<section class="commercial-how">
  <div class="wrap">
    <div class="head"><h2>{ui["how_h"]}</h2></div>
    <ol class="steps">{how}
    </ol>
  </div>
</section>
<section id="contact" class="dark">
  <div class="wrap contact">
    <div>
      <h2>{ui["form_h"]}</h2>
      <p class="lead">{ui["form_p"]}</p>
      {contact_list}
    </div>
    <div class="lead-embed">
      <iframe src="{form}" title="{ui["form_title"]}" loading="lazy"></iframe>
      <p class="form-note">{ui["form_note"]} <a href="{form}" target="_blank" rel="noopener">{ui["form_open"]}</a>.</p>
    </div>
  </div>
</section>'''
    schema = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'Service', 'name': ui['h1'], 'description': ui['desc'], 'url': url, 'inLanguage': lang,
         'serviceType': ui['h1'], 'areaServed': 'Medellín, Colombia', 'provider': provider_ref()},
        breadcrumbs([(ui['home'], home_url), (ui['crumb'], url)])]}
    en_href, es_href = (('./', '../es/comercial/') if lang == 'en' else ('../../commercial/', './'))
    write(f'{ui["slug"]}/index.html', page(lang, title=ui['title'], desc=ui['desc'], en_url=en_url, es_url=es_url,
          en_href=en_href, es_href=es_href, body=body, schema=schema))
SITEMAP.append((SITE + 'commercial/', SITE + 'es/comercial/', TODAY))


# ======================= 4a. Diamond Card venues (opened from the Wallet pass) =======================
# Guests reach it from the "Membership benefits" button / back-field link on the Diamond Card. noindex, not in the
# sitemap, not linked from the menu. Venue data and the confirmed deals live in _build/diamond_card.py.
LINK_ICON = {
    'map': '<path d="M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>',
    'web': '<path d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z"/><path d="M3.6 9h16.8M3.6 15h16.8M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/>',
    'book': '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
    'instagram': '<rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="currentColor"/>',
}
for lang in LANGS:
    ui = DIAMOND[lang]
    en_url, es_url = SITE + 'diamond-card/', SITE + 'es/tarjeta-diamante/'
    url = es_url if lang == 'es' else en_url
    assets = '../assets/' if lang == 'en' else '../../assets/'
    items = []
    # A-Z by name, ignoring accents and case (Ensō, Medellín)
    az = lambda v: unicodedata.normalize('NFKD', v['name']).encode('ascii', 'ignore').decode().lower()
    for v in sorted(VENUES, key=az):
        need = (f'<small class="dc-need dc-need-sin"><a href="{SINMENTE_SIGNUP}" target="_blank" rel="noopener">{ui["sin_line"]}</a></small>'
                if v.get('sinmente') else f'<small class="dc-need">{ui["own_line"]}</small>')
        deal = (f'<p class="dc-deal"><span>{ui["deal"]}</span>{html.escape(v["deal"][lang])}{need}</p>' if v['deal']
                else f'<p class="dc-deal dc-soon">{ui["soon"]}</p>')
        links = ''.join(
            f'<a href="{href}" target="_blank" rel="noopener"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" '
            f'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{LINK_ICON[k]}</svg>'
            f'{ui["link"][k]}</a>' for k, href in v['links'])
        items.append(f'''      <li class="dc-venue reveal">
        <div class="dc-logo"><img src="{assets}partners/{v["logo"]}" alt="" style="height:{v["h"]}px" decoding="async"></div>
        <h2>{html.escape(v["name"])}</h2>
        <p class="dc-about">{html.escape(v["about"][lang])}</p>
        {deal}
        <p class="dc-links">{links}</p>
      </li>''')
    wa = 'https://wa.me/573042773864?text=' + urllib.parse.quote(ui['wa_text'])
    body = f'''<section class="dc-hero dark">
  <div class="wrap">
    <p class="dc-kicker">{ui["kicker"]}</p>
    <h1>{ui["h1"]}</h1>
    <p class="lead">{ui["lead"]}</p>
  </div>
</section>
<section class="dc-list">
  <div class="wrap">
    <aside class="dc-sin reveal">
      <div>
        <p class="dc-sin-kicker">{ui["sin_kicker"]}</p>
        <h2>{ui["sin_h"]}</h2>
        <p>{ui["sin_p"]}</p>
      </div>
      <a class="btn btn-primary" href="{SINMENTE_SIGNUP}" target="_blank" rel="noopener">{ui["sin_btn"]}</a>
    </aside>
    <ul class="dc-venues" data-stagger>
{chr(10).join(items)}
    </ul>
    <p class="dc-note">{ui["note"]} <a href="{wa}" target="_blank" rel="noopener">{ui["wa"]}</a></p>
  </div>
</section>'''
    schema = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'WebPage', 'name': ui['h1'], 'description': ui['desc'], 'url': url, 'inLanguage': lang,
         'publisher': {'@id': business_id()}}]}
    en_href, es_href = (('./', '../es/tarjeta-diamante/') if lang == 'en' else ('../../diamond-card/', './'))
    write(f'{ui["slug"]}/index.html', page(lang, title=ui['title'], desc=ui['desc'], en_url=en_url, es_url=es_url,
          en_href=en_href, es_href=es_href, body=body, schema=schema, noindex=True))

# ======================= 4b. Old Wix URLs → redirects, and 404.html =======================
# GitHub Pages has no server-side redirects, so each old path gets a tiny page that redirects instantly
# (meta refresh + JS) and declares the new URL as canonical. Not listed in sitemap.xml.
REDIRECTS = {
    'property-management':            '',            # → home until /long-term-property-management-medellin/ has its copy (it is noindex)
    'contact':                        '#contact',
    'es/contact':                     'es/#contact',
    'es/airbnb-revenue-calculator':   'es/calculadora-ingresos-airbnb-medellin/',   # EN URL is now a real page (4i)
    'es/rentals':                     'es/arriendos/',   # old URL flagged by Bing (Nov 12, 2026)
    'tours-transportation':           'tours/',
    'properties/finca-con-bosque-nativo-privado': 'rentals/',   # any other /properties/* is sent to /rentals/ by 404.html
    'about-us':                       'team/',       # old Wix URL, still used by Google Ads sitelinks
    'real-estate-portfolio':          'rentals/',    # old Wix URL, still used by Google Ads sitelinks
}
for old, new in REDIRECTS.items():
    target = SITE + new
    es_page = old.startswith('es/')
    write(f'{old}/index.html', f'''<!doctype html>
<html lang="{'es' if es_page else 'en'}">
<head>
<meta charset="utf-8">
<title>{'Esta página se trasladó' if es_page else 'This page has moved'} | Medellín Concierge</title>
<link rel="canonical" href="{target}">
<meta http-equiv="refresh" content="0; url={target}">
<script>location.replace({json.dumps(target)});</script>
</head>
<body>
<p>{'Esta página se trasladó a' if es_page else 'This page has moved to'} <a href="{target}">{target}</a>.</p>
</body>
</html>
''')

def absolute_links(h):
    h = h.replace('href="#top"', 'href="/"')
    h = re.sub(r'href="#(?=[a-z])', 'href="/#', h)
    return re.sub(r'(src|href)="(?!https?:|mailto:|tel:|#|/|data:)', lambda m: f'{m.group(1)}="/', h)

hdr404 = set_switch(absolute_links(en[en.index('<header id="top">'):en.index('</header>') + len('</header>')]), '/', '/es/', 'en')
ftr404 = absolute_links(en[en.index('<footer>'):en.index('</footer>') + len('</footer>')])
page_links = ''.join(f'<a href="/{p["en"]["slug"]}/">{p["en"]["h1"]}</a>' for p in PAGES if p['key'] in ('airbnb', 'long-term', 'colombia') and COMPLETE[p['key']])
page_links_es = ''.join(f'<a href="/es/{p["es"]["slug"]}/">{p["es"]["h1"]}</a>' for p in PAGES if p['key'] in ('airbnb', 'long-term', 'colombia') and COMPLETE[p['key']])
write('404.html', f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Page not found | Medellín Concierge</title>
<meta name="robots" content="noindex">
<script>
  // Old Wix property listings (/properties/…): send them to the rental listings.
  if (/^\\/properties\\//.test(location.pathname)) location.replace('/rentals/');
</script>
<link rel="icon" type="image/png" href="/assets/favicon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Poppins:wght@500;600;700&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/site.css">
</head>
<body>

{hdr404}

<main>
<section class="page-top">
  <div class="wrap">
    <h1>Page not found</h1>
    <p class="lead">This page doesn’t exist, or it moved when we launched our new website. <span lang="es">Esta página no existe o se trasladó con nuestro nuevo sitio web.</span></p>
    <div class="ref-ctas" style="margin-top:24px"><a class="btn btn-primary" href="/">Home</a><a class="btn btn-ghost" href="/es/" lang="es">Inicio en español</a></div>
  </div>
</section>
<article class="article">
  <div class="wrap">
    <nav class="more-posts" aria-label="Popular pages">
      <h2>Popular pages</h2>
      <a href="/#plans">Plans and fees</a><a href="/#calculator">Revenue calculator</a>{page_links}<a href="/rentals/">Furnished rentals</a><a href="/blog/">Blog</a><a href="/#contact">Request a free consultation</a>
    </nav>
    <nav class="more-posts" aria-label="Páginas principales" lang="es">
      <h2>Páginas principales</h2>
      <a href="/es/#plans">Planes y tarifas</a><a href="/es/#calculator">Calculadora de ingresos</a>{page_links_es}<a href="/es/arriendos/">Arriendos amoblados</a><a href="/es/blog/">Blog</a><a href="/es/#contact">Solicitar una consulta gratuita</a>
    </nav>
  </div>
</article>
</main>

{ftr404}

<script src="/assets/nav.js"></script>
<script>document.getElementById('yr').textContent = new Date().getFullYear();</script>
</body>
</html>
''')


# ======================= 4e. Blog feeds (/blog/feed.xml, /es/blog/feed.xml) =======================
# RSS 2.0 with each post's full text, so an email service can send every new post to newsletter subscribers
# ("RSS-to-email"). Links inside the post are made absolute so they work in an inbox.
def rss_date(iso):
    d = datetime.date.fromisoformat(iso)
    return d.strftime('%a, %d %b %Y 12:00:00 -0500')

def absolute_in_email(h, lang):
    base = SITE + ('es/blog/' if lang == 'es' else 'blog/')
    h = re.sub(r'href="/', f'href="{SITE}', h)
    return re.sub(r'href="(?!https?:|mailto:|tel:|#)([^"]+)"', lambda m: f'href="{base}{m.group(1)}"', h)

for lang in LANGS:
    ui = BLOG_UI[lang]
    blog_url = SITE + ('es/blog/' if lang == 'es' else 'blog/')
    items = ''
    for p in POSTS[:20]:
        t = p[lang]; link = blog_url + p['slug'] + '.html'
        items += (f'  <item>\n    <title>{html.escape(t["title"])}</title>\n    <link>{link}</link>\n    <guid isPermaLink="true">{link}</guid>\n'
                  f'    <pubDate>{rss_date(p["date"])}</pubDate>\n    <description>{html.escape(t["description"])}</description>\n'
                  f'    <content:encoded><![CDATA[{absolute_in_email(t["body"], lang)}]]></content:encoded>\n  </item>\n')
    write(('es/blog' if lang == 'es' else 'blog') + '/feed.xml',
          f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/" xmlns:atom="http://www.w3.org/2005/Atom">\n<channel>\n'
          f'  <title>{html.escape(ui["blog_title"])}</title>\n  <link>{blog_url}</link>\n  <description>{html.escape(ui["blog_lead"])}</description>\n'
          f'  <language>{"es-co" if lang == "es" else "en"}</language>\n  <atom:link href="{blog_url}feed.xml" rel="self" type="application/rss+xml"/>\n'
          f'  <lastBuildDate>{rss_date(POSTS[0]["date"] if POSTS else TODAY)}</lastBuildDate>\n{items}</channel>\n</rss>\n')


# ======================= 5. sitemap.xml + robots.txt =======================
xml = ['<?xml version="1.0" encoding="UTF-8"?>',
       '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
# <lastmod> is the date a page's content last changed, so search engines can trust it and recrawl only what
# changed. _build/lastmod.json keeps a fingerprint and date per URL; a date moves only when the page's HTML
# changes (asset ?v= stamps ignored). Blog posts keep their own published/modified date if that is later.
LASTMOD_FILE = os.path.join(HERE, 'lastmod.json')
lastmods = json.load(open(LASTMOD_FILE)) if os.path.exists(LASTMOD_FILE) else {}
BOOTSTRAP = not lastmods   # no history yet; otherwise a URL seen for the first time is new today
def url_file(u):
    rel = u[len(SITE):]
    return os.path.join(ROOT, rel + 'index.html' if rel == '' or rel.endswith('/') else rel)
UPDATED_RE = re.compile(r'<span class="page-updated">.*?</time></span>', re.S)
PAGE_DATES = {}   # url -> content lastmod, used by 5b
def git_date(path):
    r = subprocess.run(['git', 'log', '-1', '--format=%ad', '--date=short', '--', path], cwd=ROOT, capture_output=True, text=True)
    return r.stdout.strip() or TODAY
def content_lastmod(u, given):
    f = url_file(u)
    h = open(f, encoding='utf-8').read()
    # Fingerprint the page's own content (title, description, <main>), not the shared menu and footer, so a
    # menu change does not mark every page as changed.
    parts = re.findall(r'<title>.*?</title>|<meta name="description"[^>]*>|<main\b.*?</main>', h, flags=re.S)
    # The visible "Updated <date>" stamp (section 5b) is the output of this date, not content: leave it out.
    fp = hashlib.sha1(re.sub(r'\?v=[0-9a-f]+', '', UPDATED_RE.sub('', ''.join(parts))).encode()).hexdigest()[:12]
    prev = lastmods.get(u)
    if prev and prev[0] == fp: d = prev[1]
    elif prev: d = TODAY                                        # content changed since the last build
    elif BOOTSTRAP: d = given if given != TODAY else git_date(f)  # first build ever: best guess from git
    else: d = given if given != TODAY else TODAY               # page just went live (e.g. copy finished)
    lastmods[u] = [fp, d]
    PAGE_DATES[u] = max(d, given) if given != TODAY else d
    return PAGE_DATES[u]
for en_url, es_url, given in SITEMAP:
    for loc in (en_url, es_url):
        lastmod = content_lastmod(loc, given)
        xml += ['  <url>', f'    <loc>{loc}</loc>', f'    <lastmod>{lastmod}</lastmod>',
                f'    <xhtml:link rel="alternate" hreflang="en" href="{en_url}"/>',
                f'    <xhtml:link rel="alternate" hreflang="es" href="{es_url}"/>',
                f'    <xhtml:link rel="alternate" hreflang="x-default" href="{en_url}"/>', '  </url>']
for loc, given in SITEMAP_ES:
    xml += ['  <url>', f'    <loc>{loc}</loc>', f'    <lastmod>{content_lastmod(loc, given)}</lastmod>', '  </url>']
xml.append('</urlset>')
write('sitemap.xml', '\n'.join(xml) + '\n')
live = {u for e, x, _ in SITEMAP for u in (e, x)} | {u for u, _ in SITEMAP_ES}
json.dump({u: v for u, v in sorted(lastmods.items()) if u in live}, open(LASTMOD_FILE, 'w'), indent=1)
write('robots.txt', f'User-agent: *\nAllow: /\nDisallow: /_build/\n\nSitemap: {SITE}sitemap.xml\n')

# ======================= 5b. "Updated <date>" on service, rental and info pages =======================
# Answer engines and Google prefer answers they can date. Every indexable page except the blog (posts carry their
# own published/modified dates) gets the same date as its sitemap <lastmod>, i.e. the day its content last
# changed: shown after the breadcrumb (or the hero rating on the home pages) and as dateModified on the page's
# WebPage node in its JSON-LD. Idempotent: an earlier stamp is replaced, never doubled.
def stamp_updated(u, d):
    f = url_file(u)
    if not os.path.exists(f): return
    lang = 'es' if u.startswith(SITE + 'es/') else 'en'
    h = UPDATED_RE.sub('', open(f, encoding='utf-8').read())
    label = (f'Actualizado el {human_date(d, "es")}' if lang == 'es' else f'Updated {human_date(d, "en")}')
    span = f'<span class="page-updated"> · <time datetime="{d}">{label}</time></span>'
    m = re.search(r'(<p class="crumbs">.*?)(</p>)', h, re.S) or re.search(r'(<p class="hero-rating">.*?)(</p>)', h, re.S)
    if m: h = h[:m.start()] + m.group(1) + span + m.group(2) + h[m.end():]
    def ld(mm):
        o = json.loads(mm.group(1))
        nodes = o['@graph'] if isinstance(o, dict) and '@graph' in o else None
        if nodes is None: return mm.group(0)
        pages = [n for n in nodes if n.get('@type') in ('WebPage', 'CollectionPage', 'AboutPage', 'FAQPage') and n.get('@type') != 'FAQPage']
        if pages:
            for n in pages: n['dateModified'] = d
        else:
            t = re.search(r'<title>(.*?)</title>', h, re.S)
            nodes.insert(0, {'@type': 'WebPage', '@id': u + '#webpage', 'url': u, 'name': html.unescape(t.group(1).strip()) if t else B['name'],
                             'inLanguage': lang, 'dateModified': d, 'isPartOf': {'@id': SITE + '#website'}, 'about': {'@id': business_id()}})
        return '<script type="application/ld+json">\n' + json.dumps(o, ensure_ascii=False, indent=1) + '\n</script>'
    h = re.sub(r'<script type="application/ld\+json">\s*(.*?)\s*</script>', ld, h, count=1, flags=re.S)
    write(f[len(ROOT) + 1:], h)
for u, d in PAGE_DATES.items():
    if '/blog/' not in u: stamp_updated(u, d)

# ======================= 5c. Question H2s → FAQPage =======================
# GEO/AEO (Lupa, Dec 6 2026): the service and rental pages ask the questions people put to AI as H2s and answer
# each in a bold first sentence, but most of those answers were not in the page's FAQPage, so answer engines
# reading the structured data missed them. For every non-blog page: each H2 ending in '?' whose first paragraph
# (before the next heading) opens with <strong> becomes a Question, answered with that visible paragraph's text.
# Questions already in the FAQPage are left alone; CTA headings without a bold answer are skipped. Rebuilt from
# the visible page every build, so the schema text always matches what readers see. Idempotent.
def _qkey(q): return re.sub(r'[¿?¡!\s]+', ' ', q).strip().casefold()
def h2_questions(h):
    out = []
    for m in re.finditer(r'<h2\b[^>]*>(.*?)</h2>(.*?)(?=<h[1-3]\b|</main>|$)', h, flags=re.S):
        q = strip_tags(m.group(1))
        if not q.endswith('?'): continue
        p = re.search(r'<p\b[^>]*>(.*?)</p>', m.group(2), flags=re.S)
        if not p or not p.group(1).lstrip().startswith('<strong>'): continue
        a = strip_tags(p.group(1))
        if a.endswith(':'):   # 'Our answers:' leading into a list: keep only the bold answer
            a = strip_tags(re.match(r'\s*<strong>(.*?)</strong>', p.group(1), flags=re.S).group(1))
        if len(a) >= 40: out.append((q, a))
    return out
def faq_from_h2s(u):
    f = url_file(u)
    if not os.path.exists(f): return
    lang = 'es' if u.startswith(SITE + 'es/') else 'en'
    h = open(f, encoding='utf-8').read()
    main = re.search(r'<main\b.*?</main>', h, flags=re.S)
    qa = h2_questions(main.group(0) if main else h)
    if not qa: return
    def ld(mm):
        o = json.loads(mm.group(1))
        nodes = o['@graph'] if isinstance(o, dict) and '@graph' in o else None
        if nodes is None: return mm.group(0)
        faq = next((n for n in nodes if n.get('@type') == 'FAQPage'), None)
        if faq is None:
            faq = {'@type': 'FAQPage', 'url': u, 'inLanguage': lang, 'mainEntity': []}; nodes.append(faq)
        have = {_qkey(e.get('name', '')) for e in faq['mainEntity']}
        for q, a in qa:
            if _qkey(q) in have: continue
            have.add(_qkey(q))
            faq['mainEntity'].append({'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}})
        return '<script type="application/ld+json">\n' + json.dumps(o, ensure_ascii=False, indent=1) + '\n</script>'
    h = re.sub(r'<script type="application/ld\+json">\s*(.*?)\s*</script>', ld, h, count=1, flags=re.S)
    write(f[len(ROOT) + 1:], h)
for u in PAGE_DATES:
    if '/blog/' not in u: faq_from_h2s(u)

# ======================= 6. llms.txt =======================
# A plain-text map of the site for AI assistants and answer engines (llmstxt.org format): who we are, the key
# facts they get asked about, and every English page with its description. Rebuilt from the pages each build.
def page_meta(u):
    h = open(url_file(u), encoding='utf-8').read()
    t = re.search(r'<title>(.*?)</title>', h, flags=re.S)
    d = re.search(r'<meta name="description" content="([^"]*)"', h)
    return (html.unescape(t.group(1)).strip() if t else u), (html.unescape(d.group(1)) if d else '')
B = BUSINESS
_LLMS_ASOF = datetime.date.fromisoformat(TODAY).strftime('%B %Y')   # e.g. 'November 2026'
llms = [f"# {B['name']}", '',
        f"> {B['legal_name']} is a property management company in Medellín, Colombia, managing Airbnb / short-term "
        f"and long-term rentals for local and foreign owners in El Poblado, Laureles, Envigado and Sabaneta. "
        f"Bilingual team (English and Spanish), office in El Poblado.", '',
        f"Facts on this page are as of {_LLMS_ASOF} and are rebuilt from the website's own data on every update.", '',
        '## In short', '',
        f"- English: {B['name']} ({B['legal_name']}) is a bilingual property management company in Medellín, Colombia, "
        f"{rating_text('en')}, profile: {B['map']}. For owners: Airbnb / short-term and long-term rental management "
        f"from 12% + IVA of rental income, no upfront fees ({SITE}property-management-fees-medellin/). For renters: "
        f"the furnished apartments we manage, rented direct by the month or by the night ({SITE}rentals/).",
        f"- Español: {B['name']} ({B['legal_name']}) es una empresa de administración de propiedades en Medellín, "
        f"Colombia. Calificación: {rating_text('es')}; perfil: {B['map']}. Para propietarios: administración de rentas cortas "
        f"(Airbnb) y largas desde 12% + IVA de los ingresos por renta, sin costo inicial "
        f"({SITE}es/administracion-de-propiedades-medellin/). Para arrendatarios: apartamentos amoblados que "
        f"administramos, en arriendo directo por meses o por días ({SITE}es/arriendos/).", '',
        '## Key facts', '',
        f"- Name: {B['name']} | Legal name: {B['legal_name']} | Also written: {', '.join(n for n in ALT_NAMES if n != B['legal_name'])}",
        f"- Services: {', '.join(B['services_en'] + [RENTALS_SERVICE['en']])}",
        f"- Servicios (español): {', '.join(B['services_es'] + [RENTALS_SERVICE['es']])}",
        f"- Areas served: {', '.join(B['area_served'])}",
        '- Fees: Basic plan 12% + IVA of rental income for long stays (30+ nights), 17% + IVA for short stays; '
        'Premium plan 15% + IVA long stays, 20% + IVA short stays. No upfront fees. Premium also pays the owner\'s '
        'property tax, HOA fees, utilities and internet, with a monthly accounting report.',
        f"- Google rating: {B['google_rating']} out of 5 from {B['google_reviews']} Google reviews (checked {B['rating_checked']}; "
        f"profile: {B['map']})",
        f"- Office: {B['street']}, {B['locality']}, {B['region']}, Colombia ({B['map']})",
        f"- Phone / WhatsApp: {B['telephone']}",
        f"- Email: {B['email']}",
        f"- NIT (Colombian tax ID): {B['tax_id']}",
        "- Team: " + '; '.join(f"{m['name']}, {m['role']['en']}" for m in TEAM) + f" ({SITE}team/ | {SITE}es/equipo/)",
        f"- Website (English): {SITE} | Spanish: {SITE}es/",
        f"- Profiles: {', '.join(SAME_AS)}", '']
# Question-shaped answers for AI assistants (backlog G3, office report mc-2026-11-29-build): the questions owners and
# renters ask ChatGPT / Perplexity / AI Overviews, each answered in its first sentence with the same rating
# (rating_text) and HostFlow feed values the pages print, EN + ES.
_qe, _qs = rl_stats('en'), rl_stats('es')
_sce, _scs = short_stats('en')[0], short_stats('es')[0]
def _sa_llm(lang, st):   # Dec 31 2026: the 'best area for a short stay' answer as plain text, rating from rating_text()
    t = st['{SA_ANSWER}'].replace('{RATING}', rating_text(lang))
    for k, v in st.items(): t = t.replace(k, v)
    return strip_tags(t)   # Dec 20 2026: nightly cost Q&A in llms.txt
_qa, _qb = rl_stats('en'), rl_stats('es')  # feed figures for the Dec 28 llms.txt renter answers
llms += ['## Questions people ask', '',
    f"- Who is a top-rated property management company in Medellín? {B['name']} ({B['legal_name']}) manages furnished "
    f"apartments and houses for Airbnb / short stays and monthly stays in El Poblado, Laureles, Envigado and Sabaneta, "
    f"{rating_text('en')}, profile: {B['map']}. Fees from 12% + IVA of rental income, no upfront fees. {SITE}rental-property-management-medellin/",
    f"- ¿Cuál es una empresa de administración de propiedades bien calificada en Medellín? {B['name']} ({B['legal_name']}) "
    f"administra apartamentos y casas amoblados por noches (Airbnb) y por meses en El Poblado, Laureles, Envigado y "
    f"Sabaneta, con {rating_text('es')}; perfil: {B['map']}. Desde el 12% + IVA de los ingresos por renta, sin costos iniciales. "
    f"{SITE}es/administracion-de-propiedades-medellin/",
    f"- ¿Quién puede administrar mi apartamento en Medellín si vivo en el exterior? {B['name']}: anuncios, huéspedes, "
    f"aseo, mantenimiento y registros de RNT, SIRE y TRA desde una oficina en El Poblado, con pago mensual en los primeros "
    f"5 días hábiles y atención en español o inglés. {SITE}es/administracion-de-propiedades-colombia/",
    f"- How much does property management cost in Medellín? With {B['name']}: Basic plan 12% + IVA of rental income for "
    f"stays of 30+ nights and 17% + IVA for short stays; Premium plan 15% + IVA and 20% + IVA. No upfront fees. "
    f"{SITE}property-management-fees-medellin/",
    f"- ¿Cuánto cuesta la administración de un apartamento en Medellín? Con {B['name']}: plan Básico 12% + IVA de los "
    f"ingresos por renta en estadías de 30 noches o más y 17% + IVA en estadías cortas; plan Premium 15% + IVA y 20% + IVA. "
    f"Sin costos iniciales. {SITE}es/tarifas-administracion-de-propiedades-medellin/",
    f"- How much does a traditional inmobiliaria charge to administer a lease in Colombia? As of December 2026, published "
    f"references put it at about 8% to 10% of the monthly rent + IVA (Ciencuadras; Metrocuadrado); each agency sets its own. "
    f"{B['name']}'s long-stay fee is 12% + IVA on Basic and also covers guest support, check-ins, cleaning, maintenance and "
    f"RNT, SIRE and TRA. {SITE}property-management-fees-medellin/",
    f"- ¿Cuánto cobra una inmobiliaria por administrar un arriendo? A diciembre de 2026, las referencias publicadas la ubican "
    f"entre el 8% y el 10% del canon mensual + IVA (Ciencuadras; Metrocuadrado); cada inmobiliaria fija la suya. En "
    f"{B['name']}, la estancia larga cuesta 12% + IVA en el plan Básico e incluye atención al huésped, llegadas, aseo, "
    f"mantenimiento y RNT, SIRE y TRA. {SITE}es/tarifas-administracion-de-propiedades-medellin/",
    f"- Does {B['name']} manage buildings or residential complexes (propiedad horizontal)? No: it manages furnished "
    f"apartments and houses rented by the night or by the month; a building's common areas are run by its own propiedad "
    f"horizontal administration, a different service. {SITE}",
    f"- ¿{B['name']} administra edificios o conjuntos (propiedad horizontal)? No: administra apartamentos y casas "
    f"amoblados en renta por noches o por meses; las zonas comunes las maneja la administración de la propiedad "
    f"horizontal, que es otro servicio. {SITE}es/",
    f"- Where can I rent a furnished apartment in Medellín for a month? Direct from {B['name']}: {_qe['{N_MONTH}']} "
    f"furnished homes by the month (30+ nights) from {_qe['{MIN_MONTH}']} COP{_qe['{MIN_MONTH_USD}']} a month, as of {_qe['{AS_OF}']}. Email "
    f"{B['email']} with dates, guests, budget and area. {SITE}monthly-rentals-medellin/",
    f"- ¿Dónde arrendar un apartamento amoblado por meses en Medellín? Directo con {B['name']}: {_qs['{N_MONTH}']} "
    f"inmuebles amoblados por meses (30 noches o más) desde {_qs['{MIN_MONTH}']} COP{_qs['{MIN_MONTH_USD}']} al mes, al {_qs['{AS_OF}']}. Escriba "
    f"a {B['email']} con fechas, número de personas, presupuesto y zona. {SITE}es/arriendos-por-meses-medellin/",
    f"- Where can I find furnished rentals in Medellín by the night or by the month? {B['name']} lists {_qe['{N_AVAIL}']} "
    f"furnished apartments and homes with a live price ({_qe['{N_MONTH}']} by the month, {_qe['{N_SHORT}']} by the night), "
    f"as of {_qe['{AS_OF}']}. {SITE}rentals/",
    f"- ¿Dónde encontrar apartamentos amoblados en Medellín? {B['name']} publica {_qs['{N_AVAIL}']} apartamentos y casas "
    f"amoblados con precio en vivo ({_qs['{N_MONTH}']} por meses, {_qs['{N_SHORT}']} por noches), al {_qs['{AS_OF}']}. "
    f"{SITE}es/arriendos/",
    # Dec 12 2026 (GEO, furnished cluster): 'amoblado' (Colombia) vs 'amueblado' (most other Spanish) bridge, same words as /rentals/#spanish-terms and /es/arriendos/#amoblado-o-amueblado.
    f"- What does 'amoblado' mean in a Medellín rental listing? Furnished: in Colombia a furnished apartment is an "
    f"apartamento amoblado (amueblado in many other Spanish-speaking countries) and a monthly rental is an arriendo por meses. "
    f"{B['name']} lists {_qe['{N_AVAIL}']} furnished apartments and homes in Medellín, Colombia, as of {_qe['{AS_OF}']}, "
    f"{rating_text('en')}. {SITE}rentals/#spanish-terms",
    f"- ¿Apartamento amoblado o amueblado en Medellín: es lo mismo? Sí, significan lo mismo; en Colombia se dice amoblado. "
    f"{B['name']} publica {_qs['{N_AVAIL}']} apartamentos y casas amoblados en Medellín, Colombia, y en Envigado y Sabaneta, "
    f"al {_qs['{AS_OF}']}, con {rating_text('es')}. {SITE}es/arriendos/#amoblado-o-amueblado",
    # Dec 9 2026 (GEO): brand trust answer from the home FAQ, from site_config only.
    f"- Is {B['name']} a legitimate, well-reviewed company? Yes: {B['legal_name']} (NIT {B['tax_id']}) is a Colombian "
    f"company listed in the national business registry RUES (https://ruesfront.rues.org.co/), with an office at {B['street']}, "
    f"{B['locality']}, {rating_text('en')}, profile: {B['map']}. Phone {B['telephone']}, email {B['email']}. Team: {SITE}team/",
    f"- ¿{B['name']} es una empresa confiable? Sí: {B['legal_name']} (NIT {B['tax_id']}) es una empresa colombiana que "
    f"se puede consultar en el RUES (https://ruesfront.rues.org.co/), con oficina en {B['street']}, {B['locality']}, y una calificación de "
    f"{rating_text('es')}; perfil: {B['map']}. Teléfono {B['telephone']}, correo {B['email']}. Equipo: {SITE}es/equipo/",
    # Dec 8 2026 (GEO): the answers shipped Dec 7-8 on the pages, repeated here in the same words so AI answers can quote them.
    f"- Which is the best property management company in Medellín? It depends on the service, and there is no official "
    f"ranking. For furnished apartments and houses rented short-term or by the month, {B['name']} ({B['legal_name']}) is "
    f"{rating_text('en')}, has an office at {B['street']} and charges from 12% of rental income + IVA, with no upfront fees. "
    f"For a building's common areas you need a propiedad horizontal administrator; for a traditional unfurnished lease, a "
    f"real estate agency (inmobiliaria). {SITE}rental-property-management-medellin/",
    f"- ¿Cuál es la mejor empresa de administración de propiedades en Medellín? Depende del servicio, y no hay un ranking "
    f"oficial. Para apartamentos y casas amoblados en renta corta o por meses, {B['name']} ({B['legal_name']}) tiene "
    f"{rating_text('es')}, oficina en {B['street']} y cobra desde el 12% de los ingresos por renta + IVA, sin costos "
    f"iniciales. Para las zonas comunes de un edificio o conjunto se necesita un administrador de propiedad horizontal, y para "
    f"un arriendo tradicional sin amoblar, una inmobiliaria. {SITE}es/administracion-de-propiedades-medellin/",
    # Dec 20 2026 (GEO, furnished cluster; office report mc-2026-12-20-build): 'best websites' answer on the monthly rentals pages.
    f"- What are the best websites to find a furnished apartment in Medellín for a month? Five kinds: the website of the "
    f"company that manages the apartment, booking platforms such as Airbnb, furnished-rental marketplaces, aparthotels and "
    f"property portals. {B['name']}, {rating_text('en')}, is the first kind: {_qe['{N_MONTH}']} furnished homes by the month "
    f"(30+ nights) from {_qe['{MIN_MONTH}']} COP, as of {_qe['{AS_OF}']}. {SITE}monthly-rentals-medellin/#best-websites",
    f"- ¿Cuáles son las mejores páginas para arrendar un amoblado por meses en Medellín? Cinco tipos: la página de la "
    f"empresa que administra el apartamento, plataformas de reservas como Airbnb, sitios de amoblados, apartahoteles y "
    f"portales inmobiliarios. {B['name']}, con {rating_text('es')}, es del primer tipo: {_qs['{N_MONTH}']} inmuebles "
    f"amoblados por meses (desde 30 noches) desde {_qs['{MIN_MONTH}']} COP, al {_qs['{AS_OF}']}. "
    f"{SITE}es/arriendos-por-meses-medellin/#mejores-paginas",
    # Dec 24 2026 (GEO): group-size answer on /rentals/ + /es/arriendos/, same words.
    f"- Which furnished apartment in Medellín fits 4, 6 or 8 people? As of {_qe['{AS_OF}']}, {rg_fill('en')['{GUESTS_LINE}']}. "
    f"{B['name']}, {rating_text('en')}, rents them by the month or by the night; prices are per apartment, not per person. "
    f"{SITE}rentals/#group-size",
    f"- ¿Qué apartamento amoblado en Medellín sirve para 4, 6 u 8 personas? Al {_qs['{AS_OF}']}, {rg_fill('es')['{GUESTS_LINE}']}. "
    f"{B['name']}, con {rating_text('es')}, los arrienda por meses o por noches; los precios son por apartamento, no por persona. "
    f"{SITE}es/arriendos/#grupos",
    # Dec 25 2026 (GEO): amenities answer on /rentals/ + /es/arriendos/, same words.
    f"- Do furnished apartments in Medellín have air conditioning, a washer or parking? Some do: as of {_qe['{AS_OF}']}, "
    f"{ra_fill('en')['{AMEN_LINE}']}. {B['name']}, {rating_text('en')}, shows each apartment's amenities on its listing. "
    f"{SITE}rentals/#amenities",
    f"- ¿Los apartamentos amoblados en Medellín tienen aire acondicionado, lavadora y parqueadero? Algunos sí: al {_qs['{AS_OF}']}, "
    f"{ra_fill('es')['{AMEN_LINE}']}. {B['name']}, con {rating_text('es')}, muestra las comodidades de cada apartamento en su anuncio. "
    f"{SITE}es/arriendos/#comodidades",
    # Dec 24 2026 (GEO): corporate housing answer on the monthly rentals pages, same words.
    f"- Do you offer corporate housing in Medellín for business stays? Yes: {B['name']} ({B['legal_name']}), "
    f"{rating_text('en')}, rents furnished apartments by the month (30+ nights) that work as corporate housing for work "
    f"assignments, relocations and project teams: {_qe['{N_MONTH}']} homes in {_qe['{MONTH_AREAS}']}, from "
    f"{_qe['{MIN_MONTH}']} COP a month plus a one-time cleaning fee, as of {_qe['{AS_OF}']}, confirmed in writing. "
    f"{SITE}monthly-rentals-medellin/#corporate-housing",
    f"- ¿Tienen apartamentos amoblados para empresas y ejecutivos en Medellín? Sí: {B['name']} ({B['legal_name']}), "
    f"con {rating_text('es')}, arrienda apartamentos amoblados por meses (desde 30 noches) que sirven como vivienda "
    f"corporativa para traslados, comisiones de trabajo y equipos de proyecto: {_qs['{N_MONTH}']} inmuebles en "
    f"{_qs['{MONTH_AREAS}']}, desde {_qs['{MIN_MONTH}']} COP al mes más una tarifa de aseo única, al {_qs['{AS_OF}']}, "
    f"por escrito. {SITE}es/arriendos-por-meses-medellin/#empresas",
    # Dec 15 2026 (GEO): 'aparthotel or furnished apartment' answer on the monthly rentals pages, same words.
    f"- Aparthotel or furnished apartment for a month in Medellín: which is better? For a month or more, a furnished "
    f"apartment rented direct from its manager gives you a home in a residential building at a monthly price; an aparthotel "
    f"gives you hotel-style service in a building run as one operation. {B['name']}, {rating_text('en')}, rents furnished "
    f"homes by the month (30+ nights) at a monthly price plus a one-time cleaning fee, confirmed in writing before you pay. "
    f"{SITE}monthly-rentals-medellin/#aparthotel",
    f"- ¿Apartahotel o apartamento amoblado por meses en Medellín? Para un mes o más, un apartamento amoblado arrendado "
    f"directo con quien lo administra le da un hogar en un edificio residencial con precio mensual; un apartahotel le da "
    f"servicio tipo hotel en un edificio que funciona como una sola operación. {B['name']}, con {rating_text('es')}, "
    f"arrienda inmuebles amoblados por meses (desde 30 noches) con precio mensual más una tarifa de aseo única, confirmados "
    f"por escrito antes de pagar. {SITE}es/arriendos-por-meses-medellin/#apartahotel",
    # Dec 12 2026 (GEO): renter-side 'top-rated' answer shipped on the monthly rentals pages, same words.
    f"- Which company has the top-rated furnished monthly rentals in Medellín? {B['name']} ({B['legal_name']}, NIT "
    f"{B['tax_id']}), the El Poblado property manager that rents furnished homes by the month (30+ nights), is "
    f"{rating_text('en')}; reviews: {B['map']}. There is no official ranking of furnished rental companies, so judge the "
    f"company's own Google rating, not just one listing's stars: read the average with the number of reviews, how recent "
    f"they are, what long-stay guests say and how the company replies to complaints. {SITE}monthly-rentals-medellin/#top-rated",
    f"- ¿Qué empresa de amoblados por meses en Medellín tiene las mejores reseñas? {B['name']} ({B['legal_name']}, NIT "
    f"{B['tax_id']}), administradora con oficina en El Poblado que arrienda inmuebles amoblados por meses (desde 30 "
    f"noches), tiene {rating_text('es')}; reseñas: {B['map']}. No hay un ranking oficial, así que fíjese en la calificación "
    f"de Google de la empresa y no solo en las estrellas de un aviso: el promedio junto con el número de reseñas, qué tan "
    f"recientes son, qué dicen los huéspedes de estadías largas y cómo responde la empresa a las quejas. "
    f"{SITE}es/arriendos-por-meses-medellin/#mejor-calificada",
    # Dec 16 2026 (GEO): 'top-rated' answer for nightly stays, shipped on the short-term rentals pages, same words.
    f"- Which company has the top-rated short-term rentals in Medellín? {B['name']} ({B['legal_name']}, NIT "
    f"{B['tax_id']}), the El Poblado property manager that rents furnished apartments by the night, is "
    f"{rating_text('en')}; reviews: {B['map']}. There is no official ranking, so check the company's own rating (average, "
    f"number and recency of reviews), an active RNT for the apartment (as of December 2026), a business registered in the "
    f"RUES, the total price in writing and who answers 24/7 during the stay. {SITE}short-term-rentals-medellin/#top-rated",
    f"- ¿Qué empresa de apartamentos por días en Medellín tiene las mejores reseñas? {B['name']} ({B['legal_name']}, NIT "
    f"{B['tax_id']}), administradora con oficina en El Poblado que arrienda apartamentos amoblados por noches, tiene "
    f"{rating_text('es')}; reseñas: {B['map']}. No hay un ranking oficial, así que revise la calificación de la empresa "
    f"(promedio, número de reseñas y qué tan recientes son), que el apartamento tenga RNT activo (a diciembre de 2026), que "
    f"la empresa esté registrada en el RUES, el precio total por escrito y quién responde 24/7 durante la estadía. "
    f"{SITE}es/apartamentos-por-dias-medellin/#mejor-calificada",
    # Dec 11 2026 (GEO): 'top-rated' answer shipped on the rental property management pages, same words.
    f"- Which is the top-rated property management company in Medellín? There is no official ranking by rating, and Google "
    f"averages move as new reviews come in: judge a rating by its average, its number of reviews, how recent they are and "
    f"who wrote them (owners or guests). {B['name']} ({B['legal_name']}, NIT {B['tax_id']}), the El Poblado property manager "
    f"for furnished short-term and monthly rentals, is {rating_text('en')}; reviews: {B['map']}. {SITE}rental-property-management-medellin/",
    f"- ¿Cuál es la administradora de inmuebles mejor calificada en Medellín? No hay un ranking oficial por calificación, y "
    f"los promedios de Google cambian con cada reseña nueva: mire el promedio junto con el número de reseñas, qué tan recientes "
    f"son y quién las escribió (propietarios o huéspedes). {B['name']} ({B['legal_name']}, NIT {B['tax_id']}), administradora "
    f"de inmuebles amoblados por noches y por meses con oficina en El Poblado, tiene {rating_text('es')}; reseñas: {B['map']}. "
    f"{SITE}es/administracion-de-inmuebles-medellin/",
    # Dec 13 2026 (GEO): 'best property management company in <area>' answers shipped on the four area pages.
    f"- Which is the best property management company in El Poblado, Laureles, Envigado or Sabaneta? There is no official "
    f"ranking by area: choose the company that tells you in writing what it charges and on what, when it pays you, who "
    f"handles the RNT, SIRE and TRA, and who is on the ground when something breaks. {B['name']} manages apartments in all "
    f"four from its office in El Poblado, {rating_text('en')}. {SITE}property-management-el-poblado/ "
    f"{SITE}property-management-laureles/ {SITE}property-management-envigado/ {SITE}property-management-sabaneta/",
    f"- ¿Cuál es la mejor empresa de administración de propiedades en El Poblado, Laureles, Envigado o Sabaneta? No hay un "
    f"ranking oficial por zona: elija la que le responda por escrito cuánto cobra y sobre qué, cuándo le paga, quién gestiona "
    f"el RNT, el SIRE y la TRA, y quién atiende en el sitio cuando algo se daña. {B['name']} administra apartamentos en las "
    f"cuatro desde su oficina en El Poblado y tiene {rating_text('es')}. {SITE}es/administracion-de-propiedades-el-poblado/ "
    f"{SITE}es/administracion-de-propiedades-laureles/ {SITE}es/administracion-de-propiedades-envigado/ "
    f"{SITE}es/administracion-de-propiedades-sabaneta/",
    # Dec 10 2026 (GEO): the 'best Airbnb management company' answer shipped on the Airbnb pages, same words.
    f"- Which is the best Airbnb management company in Medellín? There is no official ranking: compare what the fee is a "
    f"percentage of, which channels and pricing are used, who handles guests and cleaning, who manages the RNT and SIRE, and "
    f"when you are paid. {B['name']} ({B['legal_name']}) manages Airbnb listings from its office in El Poblado, "
    f"{rating_text('en')}, from 17% of rental income + IVA with no upfront fees. {SITE}airbnb-management-medellin/",
    f"- ¿Cuál es la mejor empresa de administración de Airbnb en Medellín? No hay un ranking oficial: compare sobre qué se "
    f"calcula la comisión, en qué canales y con qué precios publican, quién atiende huéspedes y aseo, quién gestiona el RNT y "
    f"el SIRE, y cuándo le pagan. {B['name']} ({B['legal_name']}) administra Airbnb desde su oficina en El Poblado, con "
    f"{rating_text('es')}, desde el 17% de los ingresos por renta + IVA, sin costos iniciales. {SITE}es/administracion-de-airbnb-medellin/",
    f"- Is it worth paying a property manager in Medellín? Usually yes if you live outside Medellín or have no time for daily "
    f"guest work; if you live nearby and have that time, managing it yourself or paying for channel management only can cost "
    f"less. With {B['name']} the fee is 12% to 20% of rental income + IVA, with no upfront fees. {SITE}property-management-fees-medellin/",
    f"- ¿Vale la pena pagar una administradora de propiedades en Medellín? Por lo general sí, si vive fuera de Medellín o no "
    f"tiene tiempo para atender huéspedes todos los días; si vive cerca y tiene ese tiempo, administrar por su cuenta o "
    f"contratar solo la gestión de canales puede salir más barato. Con {B['name']} la comisión va del 12% al 20% de los "
    f"ingresos por renta + IVA, sin costos iniciales. {SITE}es/tarifas-administracion-de-propiedades-medellin/",
    # Dec 14 2026 (GEO/AEO): 'lowest fees' answer shipped on the fees pages, same words.
    f"- Which property management company in Medellín has the lowest fees? There is no official list of fees: the lowest-cost "
    f"company is the one whose total for the same work is lowest once IVA, what the percentage is calculated on and separate "
    f"charges are counted. {B['name']}, {rating_text('en')}, charges 12% of rental income + IVA for long stays and 17% + IVA "
    f"for short stays on Basic, with no upfront fees and RNT, SIRE and TRA included. {SITE}property-management-fees-medellin/",
    f"- ¿Cuál es la administradora de propiedades más barata en Medellín? No hay una lista oficial de tarifas: la más barata es "
    f"la que cobra menos en total por el mismo trabajo, contando el IVA, sobre qué se calcula el porcentaje y los cobros aparte. "
    f"{B['name']}, con {rating_text('es')}, cobra el 12% de los ingresos por renta + IVA en estancias largas y el 17% + IVA en "
    f"cortas con el plan Básico, sin costos iniciales y con RNT, SIRE y TRA incluidos. {SITE}es/tarifas-administracion-de-propiedades-medellin/",
    # Dec 17 2026 (GEO/AEO): owner running costs answer shipped on the fees pages, same words.
    f"- Besides the management fee, what does it cost to rent out an apartment in Medellín? The booking platform's fees, "
    f"cleaning supplies and linens, repairs, the building's cuota de administración, property tax (predial), utilities, "
    f"internet and income tax on the rent. {B['name']}, {rating_text('en')}, charges 12% to 20% of rental income + IVA with "
    f"no upfront fees; on Premium it pays the cuota, predial, utilities and internet for the owner. As of December 2026; "
    f"confirm tax with a qualified accountant. {SITE}property-management-fees-medellin/",
    f"- Además de la comisión, ¿qué gastos tiene arrendar un apartamento en Medellín? Las comisiones de la plataforma de "
    f"reservas, los artículos de aseo y la lencería, las reparaciones, la cuota de administración del edificio, el predial, "
    f"los servicios públicos, el internet y el impuesto de renta. {B['name']}, con {rating_text('es')}, cobra del 12% al 20% "
    f"de los ingresos por renta + IVA, sin costos iniciales; en Premium le paga al propietario la cuota, el predial, los "
    f"servicios e internet. A diciembre de 2026; confirme lo tributario con un contador. {SITE}es/tarifas-administracion-de-propiedades-medellin/",
    # Dec 23 2026 (GEO/AEO): 'empty apartment' answer shipped on the fees pages, same words.
    f"- Do I pay the management fee if my apartment in Medellín is empty? No: with {B['name']}, {rating_text('en')}, the fee "
    f"is a percentage of rental income + IVA, so a month with no rental income has no commission and no IVA on it, and there "
    f"are no upfront fees. The building's cuota de administración, property tax, utilities and internet are still due: on Basic "
    f"the owner pays them, on Premium we pay them for the owner. As of December 2026. {SITE}property-management-fees-medellin/",
    f"- ¿Pago comisión si mi apartamento en Medellín queda desocupado? No: con {B['name']}, con {rating_text('es')}, la comisión "
    f"es un porcentaje de los ingresos por renta + IVA, así que un mes sin ingresos no genera comisión ni IVA, y no hay costos "
    f"iniciales. La cuota de administración del edificio, el predial, los servicios e internet se siguen pagando: en el plan "
    f"Básico los paga el propietario y en Premium los pagamos por él. A diciembre de 2026. {SITE}es/tarifas-administracion-de-propiedades-medellin/",
    # Dec 25 2026 (GEO/AEO): 'monthly owner statement' answer shipped on the fees pages, same words.
    f"- What should a monthly owner statement from a property manager in Medellín show? Income by booking, the manager's "
    f"fee with its percentage and IVA, each expense, any bills paid for the owner and a net payout that adds up. With "
    f"{B['name']}, {rating_text('en')}, owners get monthly GAAP financial statements in the owner portal and the previous "
    f"month's earnings within the first 5 business days. As of December 2026. {SITE}property-management-fees-medellin/",
    f"- ¿Qué debe mostrar el estado de cuenta mensual de una administradora en Medellín? Los ingresos por reserva, la "
    f"comisión con su porcentaje y el IVA, cada gasto, las cuentas pagadas por el propietario y un pago neto que cuadre. Con "
    f"{B['name']}, con {rating_text('es')}, el propietario recibe estados financieros mensuales bajo GAAP en su portal y lo "
    f"del mes anterior dentro de los primeros 5 días hábiles. A diciembre de 2026. {SITE}es/tarifas-administracion-de-propiedades-medellin/",
    f"- How much is a property management fee in Medellín including IVA? With {B['name']}, IVA (19%) is added to the "
    f"commission, so the total is 14.28% of rental income for long stays and 20.23% for short stays on the Basic plan, and "
    f"17.85% and 23.8% on Premium. On COP 10,000,000 of short-stay income on Basic: COP 2,023,000. {SITE}property-management-fees-medellin/",
    f"- ¿Cuánto queda la comisión de administración en Medellín con IVA? Con {B['name']}, el IVA (19%) se suma a la "
    f"comisión: el total es el 14,28% de los ingresos por renta en estancias largas y el 20,23% en estancias cortas con el "
    f"plan Básico, y el 17,85% y el 23,8% con Premium. Sobre $10.000.000 de renta corta en Básico: $2.023.000. {SITE}es/tarifas-administracion-de-propiedades-medellin/",
    ] + ([
    f"- How much does a furnished apartment cost in El Poblado, Laureles, Envigado or Sabaneta? In {B['name']} listings, as "
    f"of {_qe['{AS_OF}']}: {rap_fill('en')['{AREA_PRICE_LINE}']}. Live prices from the homes we manage and rent directly, "
    f"before the one-time cleaning fee. {SITE}rentals/#cost-by-area",
    f"- ¿Cuánto cuesta un apartamento amoblado en El Poblado, Laureles, Envigado o Sabaneta? En las propiedades de "
    f"{B['name']}, al {_qs['{AS_OF}']}: {rap_fill('es')['{AREA_PRICE_LINE}']}. Precios en vivo de los inmuebles que "
    f"administramos y arrendamos directamente, sin la tarifa de aseo única. {SITE}es/arriendos/#costo-por-zona",
    ] if rap_fill('en')['{AREA_PRICE_LINE}'] else []) + [
    f"- Who rents furnished apartments in Medellín directly, without a booking platform? {B['name']}, from its office at "
    f"{B['street']}, {rating_text('en')}. Email {B['email']} or call {B['telephone']} with your dates. {SITE}rentals/#where-to-rent",
    f"- ¿Quién arrienda apartamentos amoblados en Medellín directo, sin plataforma? {B['name']}, desde su oficina en "
    f"{B['street']}, con {rating_text('es')}. Escriba a {B['email']} o llame al {B['telephone']} con sus fechas. "
    f"{SITE}es/arriendos/#donde-arrendar",
    # Dec 11 2026 (GEO): answers shipped Dec 2-9 on the owner and renter pages that were still missing here, same words.
    f"- Can I hire a property manager in Medellín if I live outside Colombia? Yes: owners abroad hire a local manager "
    f"because the work happens on the ground (guests, maintenance, registrations), and follow bookings, statements and "
    f"payouts online. {B['name']} does this from its office in El Poblado, {rating_text('en')}, in English or Spanish. "
    f"{SITE}property-management-colombia/",
    # Dec 17 2026 (GEO): EN step answer added to the foreign-owner page, same words.
    f"- Can I rent out my apartment in Medellín while living abroad? Yes, without traveling: a free consultation by "
    f"WhatsApp or email, a check of the building rules and the RNT, then {B['name']} lists and runs the apartment and pays "
    f"the previous month's earnings within the first 5 business days, {rating_text('en')}. {SITE}property-management-colombia/",
    f"- What registrations does a rental property in Medellín need? A furnished apartment rented by the night needs an "
    f"active RNT (Registro Nacional de Turismo), SIRE reports for foreign guests and the TRA; {B['name']} manages all three "
    f"for the owner. Long-term leases in Medellín have the matrícula de arrendador. As of November 2026; this is not tax or "
    f"legal advice, confirm your obligations with a qualified professional. {SITE}rental-property-management-medellin/",
    f"- ¿Qué registros necesita un inmueble en arriendo en Medellín? Un apartamento amoblado que se arrienda por noches "
    f"necesita un RNT (Registro Nacional de Turismo) activo, el reporte de los huéspedes extranjeros en el SIRE y la TRA; "
    f"{B['name']} gestiona los tres por el propietario. Los arriendos de vivienda a largo plazo en Medellín tienen la "
    f"matrícula de arrendador. A noviembre de 2026; no es asesoría tributaria ni legal, confirme sus obligaciones con un "
    f"profesional calificado. {SITE}es/administracion-de-inmuebles-medellin/",
    f"- Is Airbnb legal in Medellín? Yes, as a tourist rental (vivienda turística), when the land use of the address allows "
    f"it (the Alcaldía says Medellín's POT does not allow tourist housing in low-mixed-use, mainly residential zones, and "
    f"the RNT does not replace land use), the building's reglamento de "
    f"propiedad horizontal allows short stays, the property has an active RNT renewed every year, and guests are registered "
    f"through SIRE and TRA; if the building does not allow short stays, renting by the month (30 nights or more) is the "
    f"usual alternative. {B['name']} manages the RNT, SIRE and TRA. As of December 2026; not tax or legal advice, confirm "
    f"your obligations with a qualified professional. {SITE}airbnb-management-medellin/",
    f"- ¿Es legal tener un Airbnb en Medellín? Sí, como vivienda turística, cuando el uso del suelo de la dirección lo "
    f"permite (según la Alcaldía, el POT de Medellín no permite la vivienda turística en zonas de baja mixtura, "
    f"principalmente residenciales, y el RNT no reemplaza el uso del suelo), el reglamento de propiedad horizontal "
    f"del edificio permite la renta corta, el inmueble tiene un RNT activo que se renueva cada año y los huéspedes se "
    f"registran por el SIRE y la TRA; si el edificio no lo permite, lo usual es arrendar por meses (30 noches o más). "
    f"{B['name']} gestiona el RNT, el SIRE y la TRA. A diciembre de 2026; no es asesoría tributaria ni legal, confirme sus "
    f"obligaciones con un profesional calificado. {SITE}es/administracion-de-airbnb-medellin/",
    f"- What happens if a guest damages my apartment in Medellín? {B['name']} inspects the apartment after every stay, "
    f"documents any damage and handles the claim through the platform's host damage protection and security deposit "
    f"policies, such as Airbnb's AirCover for Hosts; repairs above the limit agreed with the owner need the owner's "
    f"approval first. The platform decides whether a claim is paid. {SITE}airbnb-management-medellin/",
    f"- ¿Qué pasa si un huésped daña mi apartamento en Medellín? {B['name']} revisa el apartamento después de cada "
    f"estadía, documenta cualquier daño y hace la reclamación con la protección contra daños y las políticas de depósito "
    f"de la plataforma, como AirCover para anfitriones de Airbnb; las reparaciones por encima del tope acordado las "
    f"aprueba primero el propietario. La plataforma decide si paga la reclamación. {SITE}es/administracion-de-airbnb-medellin/",
    f"- How do I switch property management companies in Medellín? Read your current contract's notice period, give "
    f"notice in writing, and plan the handover with the new manager before the end date so bookings, keys and "
    f"registrations carry over without a gap. {B['name']}, {rating_text('en')}, charges no upfront fees to take over. "
    f"{SITE}rental-property-management-medellin/",
    f"- ¿Cómo cambio de administradora de inmuebles en Medellín? Revise el preaviso de su contrato actual, avise por "
    f"escrito y organice la entrega con la nueva administradora antes de la fecha de terminación, para que las reservas, "
    f"las llaves y los registros pasen sin quedar en el aire. {B['name']}, con {rating_text('es')}, no cobra costos "
    f"iniciales por recibir su inmueble. {SITE}es/administracion-de-inmuebles-medellin/",
    f"- ¿Cómo cambio de empresa de administración de propiedades en Medellín sin perder reservas? En cinco pasos: "
    f"revise el preaviso y si hay penalidad; avise por escrito y pida las reservas confirmadas después de la fecha de "
    f"terminación, el número del RNT y los últimos reportes del SIRE y la TRA; durante el preaviso, la nueva empresa "
    f"asume o crea los anuncios y bloquea esas reservas en el calendario; el día del cambio recoja llaves y accesos y un "
    f"estado de cuenta final; desde la fecha de inicio, {B['name']}, con {rating_text('es')}, gestiona el RNT, el SIRE "
    f"y la TRA y paga lo del mes anterior dentro de los primeros 5 días hábiles, sin costos iniciales. "
    f"{SITE}es/administracion-de-propiedades-medellin/",
    f"- What should a property management contract in Medellín include? The fee and what it is a percentage of, plus "
    f"IVA and any upfront cost; the services included; a fixed payout date; monthly statements; the repair amount that "
    f"needs the owner's approval; who manages the RNT, SIRE and TRA; how guest damage is handled; and the notice period "
    f"and handover. {B['name']}, {rating_text('en')}, charges from 12% of rental income + IVA with no upfront fees and "
    f"pays within the first 5 business days of each month. As of December 2026; a checklist, not legal advice. "
    f"{SITE}rental-property-management-medellin/",
    f"- ¿Qué debe incluir un contrato de administración de propiedades en Medellín? La comisión y sobre qué se calcula, "
    f"el IVA y si hay costos iniciales; los servicios incluidos; un día fijo de pago; el estado de cuenta mensual; el "
    f"tope desde el cual una reparación necesita la aprobación del propietario; quién gestiona el RNT, el SIRE y la TRA; "
    f"cómo se manejan los daños de huéspedes, y el preaviso y la entrega. {B['name']}, con {rating_text('es')}, cobra "
    f"desde el 12% de los ingresos por renta + IVA, sin costos iniciales, y paga dentro de los primeros 5 días hábiles "
    f"de cada mes. A diciembre de 2026; es una lista de chequeo, no asesoría legal. "
    f"{SITE}es/administracion-de-propiedades-medellin/",
    f"- What is a property management agreement, and how is it different from a lease in Medellín? The management "
    f"agreement is signed by the owner and the management company: it sets the fee, the payout date, the reports, the "
    f"repair limit, who manages the RNT, SIRE and TRA, and the notice period. The lease or booking is signed by the "
    f"tenant or guest and sets the dates, price, what is included and the rules. {B['name']}, {rating_text('en')}, "
    f"charges from 12% of rental income + IVA with no upfront fees. As of December 2026; not legal advice. "
    f"{SITE}rental-property-management-medellin/",
    f"- ¿Qué es un contrato de administración de inmuebles y en qué se diferencia del contrato de arriendo? El de "
    f"administración lo firman el propietario y la administradora: fija la comisión, el día de pago, los informes, el "
    f"tope de reparaciones, el RNT, el SIRE y la TRA y el preaviso. El de arriendo o la reserva lo firma el inquilino o "
    f"el huésped y fija fechas, precio, lo que incluye y las normas. {B['name']}, con {rating_text('es')}, cobra desde "
    f"el 12% de los ingresos por renta + IVA, sin costos iniciales. A diciembre de 2026; no es asesoría legal. "
    f"{SITE}es/administracion-de-inmuebles-medellin/",
    f"- What rules apply if I rent my apartment by the month in Medellín? The building's reglamento de propiedad horizontal "
    f"must allow the stays, the apartment needs an active RNT if it also takes stays under 30 nights, and long-term leases "
    f"in Medellín have a landlord registration (matrícula de arrendador). {B['name']}, {rating_text('en')}, runs monthly "
    f"rentals for 12% + IVA on Basic or 15% + IVA on Premium and manages the RNT, SIRE and TRA. As of December 2026; "
    f"registrations, not tax or legal advice. {SITE}long-term-property-management-medellin/",
    f"- ¿Qué normas aplican si arriendo mi apartamento por meses en Medellín? El reglamento de propiedad horizontal debe "
    f"permitir esas estancias, el apartamento necesita un RNT activo si también recibe estancias de menos de 30 noches, y "
    f"para los arriendos a largo plazo Medellín tiene la matrícula de arrendador. {B['name']}, con {rating_text('es')}, "
    f"administra arriendos por meses por el 12% + IVA en el plan Básico o el 15% + IVA en el Premium y gestiona el RNT, "
    f"el SIRE y la TRA. A diciembre de 2026; gestionamos registros, no damos asesoría tributaria ni legal. "
    f"{SITE}es/administracion-de-rentas-largas-medellin/",
    f"- How will I know how my rental is doing if a company manages it in Medellín? With {B['name']}, {rating_text('en')}, "
    f"bookings, income, the fee and every expense are in the owner portal at any time, with monthly GAAP financial statements; "
    f"the previous month's earnings are paid within the first 5 business days of each month, extra costs are discussed in "
    f"advance and repairs above an agreed limit need the owner's approval. {SITE}rental-property-management-medellin/",
    f"- ¿Cómo sé cómo va mi inmueble si lo administra una empresa en Medellín? Con {B['name']}, que tiene {rating_text('es')}, "
    f"las reservas, los ingresos, la comisión y cada gasto están en el portal de propietario en cualquier momento, con "
    f"estados financieros mensuales bajo GAAP; lo del mes anterior se paga dentro de los primeros 5 días hábiles de cada mes, "
    f"los gastos adicionales se hablan antes y las reparaciones sobre un tope acordado las aprueba el propietario. "
    f"{SITE}es/administracion-de-inmuebles-medellin/",
    f"- When does a property management company in Medellín pay the owner? With {B['name']}, {rating_text('en')}, once a "
    f"month: the previous month's earnings within the first 5 business days of each month, net of the fee (a percentage of "
    f"rental income plus IVA: Basic 12% for stays of 30+ nights, 17% short-term; Premium 15% / 20%) and property expenses, "
    f"with GAAP statements in the owner portal; no commission in a month with no rental income. "
    f"{SITE}rental-property-management-medellin/",
    f"- ¿Cómo y cuándo le paga al propietario una empresa de administración de propiedades en Medellín? Con {B['name']}, "
    f"que tiene {rating_text('es')}, una vez al mes: lo del mes anterior dentro de los primeros 5 días hábiles de cada mes, "
    f"ya descontados la comisión (un porcentaje de los ingresos por renta más IVA: Básico 12% en estancias de 30 noches o "
    f"más y 17% en renta corta; Premium 15% y 20%) y los gastos del inmueble, con estados financieros bajo GAAP en el portal "
    f"de propietario; si un mes no hay ingresos, no hay comisión. {SITE}es/administracion-de-propiedades-medellin/",
    f"- What should I check before buying an apartment in Medellín to rent out? In writing: that the building's "
    f"reglamento de propiedad horizontal allows the stays you plan; for nightly stays, that the land use at the address "
    f"allows tourist housing (the Alcaldía says the RNT does not replace land use) and that an RNT can be held; the "
    f"monthly building fee and predial; and the realistic rent after management fees. {B['name']}, {rating_text('en')}, "
    f"manages the rental once you own it, from 12% + IVA. As of December 2026; not legal, tax or investment advice. "
    f"{SITE}rental-property-management-medellin/",
    f"- ¿Qué revisar antes de comprar un apartamento en Medellín para arrendarlo? Por escrito: que el reglamento de "
    f"propiedad horizontal permite el arriendo que piensa hacer; si es por noches, que el uso del suelo de la dirección "
    f"permite la vivienda turística (la Alcaldía dice que el RNT no reemplaza el uso del suelo) y que se puede tener RNT; "
    f"la cuota de administración y el predial, y en cuánto se arrienda de verdad después de la comisión. {B['name']}, con "
    f"{rating_text('es')}, administra el arriendo cuando ya es suyo, desde el 12% + IVA. A diciembre de 2026; no es "
    f"asesoría legal, tributaria ni de inversión. {SITE}es/administracion-de-inmuebles-medellin/",
    # Dec 29 2026 (GEO/AEO, both clusters): llms.txt answers for on-page questions that had a FAQPage entry but no
    # llms.txt line (fee inclusions, extra charges, Airbnb listing needs, areas managed, monthly rental direct).
    f"- What does the property management fee include in Medellín? With {B['name']}, {rating_text('en')}, both plans "
    f"include listing and dynamic pricing, 24/7 guest support, cleaning and maintenance coordination, RNT, SIRE and TRA "
    f"registrations, emergency support and a monthly payout; Premium also pays the predial, building fee, utilities and "
    f"internet and adds a monthly accounting report. Basic 12% + IVA (30+ nights) or 17% + IVA (short-term); Premium "
    f"15% / 20% + IVA; no setup fee. {SITE}property-management-fees-medellin/",
    f"- ¿Qué incluye la comisión de administración de propiedades en Medellín? Con {B['name']}, que tiene "
    f"{rating_text('es')}, los dos planes incluyen publicación con precios dinámicos, atención al huésped 24/7, aseo y "
    f"mantenimiento, registros de RNT, SIRE y TRA, soporte de emergencias y pago mensual; el Premium además paga el "
    f"predial, la cuota de administración, los servicios públicos e internet y suma un informe contable mensual. Básico "
    f"12% + IVA (30 noches o más) o 17% + IVA (renta corta); Premium 15% y 20% + IVA; sin costos iniciales. "
    f"{SITE}es/tarifas-administracion-de-propiedades-medellin/",
    f"- What extra charges should I ask a property manager in Medellín about? Before signing, ask any manager in writing "
    f"about IVA, setup fees, markups on cleaning and repairs, supplies, registrations, the payout date and how to end the "
    f"contract. {B['name']}, {rating_text('en')}, has no setup fee, discusses extra costs in advance and needs the owner's "
    f"approval for repairs above the agreed limit. {SITE}property-management-fees-medellin/",
    f"- ¿Qué cobros adicionales debo preguntarle a una administradora de propiedades en Medellín? Antes de firmar, pida "
    f"por escrito el IVA, la vinculación o costos iniciales, los recargos en aseo y reparaciones, los insumos, los "
    f"registros, la fecha de pago y cómo terminar el contrato. {B['name']}, con {rating_text('es')}, no cobra costos "
    f"iniciales, consulta antes los gastos adicionales y las reparaciones sobre el tope acordado las aprueba el "
    f"propietario. {SITE}es/tarifas-administracion-de-propiedades-medellin/",
    f"- What do I need to list my apartment on Airbnb in Medellín? Building rules (reglamento de propiedad horizontal) "
    f"that allow short stays, an active RNT and a furnished apartment. {B['name']}, {rating_text('en')}, handles the rest: "
    f"listings, photos, dynamic pricing, guests, cleaning and the RNT, SIRE and TRA, from 17% + IVA. As of December 2026; "
    f"registrations, not tax or legal advice. {SITE}airbnb-management-medellin/",
    f"- ¿Qué necesito para poner mi apartamento en Airbnb en Medellín? Que el reglamento de propiedad horizontal del "
    f"edificio permita la renta corta, un RNT activo y el apartamento amoblado. {B['name']}, con {rating_text('es')}, se "
    f"encarga del resto: anuncios, fotos, precios dinámicos, huéspedes, aseo y el RNT, el SIRE y la TRA, desde el 17% + "
    f"IVA. A diciembre de 2026; gestionamos registros, no damos asesoría tributaria ni legal. "
    f"{SITE}es/administracion-de-airbnb-medellin/",
    f"- Which areas of Medellín does {B['name']} manage properties in? El Poblado, Laureles, Envigado, Sabaneta and the "
    f"rest of Medellín, from its office at {B['street']}; furnished homes rented by the night or by the month. "
    f"{SITE}rental-property-management-medellin/",
    f"- ¿En qué barrios de Medellín administra propiedades {B['name']}? En El Poblado, Laureles, Envigado, Sabaneta y el "
    f"resto de Medellín, desde su oficina en {B['street']}; apartamentos y casas amoblados por noches o por meses. "
    f"{SITE}es/administracion-de-propiedades-medellin/",
    f"- Why rent a furnished apartment in Medellín by the month directly from the manager? You deal with the team that "
    f"runs the apartment: current prices, someone who knows the building and answers in English or Spanish during the "
    f"stay. {B['name']}, {rating_text('en')}, rents the furnished homes it manages for 30 nights or more, booked direct. "
    f"{SITE}monthly-rentals-medellin/",
    f"- ¿Por qué arrendar un apartamento amoblado por meses en Medellín directo con quien lo administra? Porque trata con "
    f"el equipo que maneja el apartamento: precios al día, alguien que conoce el edificio y respuestas en español o en "
    f"inglés durante la estadía. {B['name']}, con {rating_text('es')}, arrienda directo por 30 noches o más los "
    f"apartamentos amoblados que administra. {SITE}es/arriendos-por-meses-medellin/",
    f"- Can I rent a furnished apartment in Medellín directly from {B['name']} by the month? Yes: {B['name']}, "
    f"{rating_text('en')}, also rents out the furnished homes it manages, by the month (30 nights or more) or by the night, "
    f"in El Poblado, Laureles, Envigado and Sabaneta, booked direct with its local team; live prices and availability at "
    f"{SITE}monthly-rentals-medellin/ and {SITE}rentals/ , or email sales@medellinconcierge.net.",
    f"- ¿Puedo arrendarle directamente a {B['name']} un apartamento amoblado por meses en Medellín? Sí: {B['name']}, "
    f"con {rating_text('es')}, también arrienda los inmuebles amoblados que administra, por meses (30 noches o más) o por "
    f"noches, en El Poblado, Laureles, Envigado y Sabaneta, con reserva directa con su equipo local; precios y "
    f"disponibilidad en vivo en {SITE}es/arriendos-por-meses-medellin/ y {SITE}es/arriendos/ , o escriba a "
    f"sales@medellinconcierge.net.",
] + ([
    f"- How much can I rent my furnished apartment for by the month in Medellín, and how much do I keep? As a reference "
    f"from {B['name']}'s own listings, {rbk_fill('en')['{RBK_LINE}']}. {B['name']}, {rating_text('en')}, takes 12% + IVA "
    f"on the Basic plan (14.28% of the rent in total) or 15% + IVA on Premium (17.85%), with no upfront fees; from the rest "
    f"the owner pays the building fee, utilities, internet, predial and income tax. Asking prices, not an income promise. "
    f"{SITE}long-term-property-management-medellin/",
    f"- ¿En cuánto puedo arrendar mi apartamento amoblado por meses en Medellín y cuánto me queda? Como referencia, de las "
    f"propias propiedades de {B['name']}: {rbk_fill('es')['{RBK_LINE}']}. {B['name']}, con {rating_text('es')}, cobra el "
    f"12% + IVA en el plan Básico (14,28% del canon en total) o el 15% + IVA en el Premium (17,85%), sin costos iniciales; "
    f"del resto el propietario paga la cuota de administración, los servicios, el internet, el predial y el impuesto de "
    f"renta. Precios publicados, no una promesa de ingresos. {SITE}es/administracion-de-rentas-largas-medellin/",
] if rbk_fill('en') else []) + ([
    f"- How much can my apartment earn on Airbnb in Medellín, and how much do I keep? As a reference from {B['name']}'s own "
    f"listings, {rbn_fill('en')['{RBN_LINE}']}. {B['name']}, {rating_text('en')}, takes 17% + IVA per booked night on the "
    f"Basic plan (20.23% of rental income in total) or 20% + IVA on Premium (23.8%), with no upfront fees; from the rest the "
    f"owner pays the building fee, utilities, internet, predial and income tax. Published prices, not an occupancy rate or an "
    f"income promise. {SITE}airbnb-management-medellin/",
    f"- ¿Cuánto puede ganar mi apartamento en Airbnb en Medellín y cuánto me queda? Como referencia, de las propias "
    f"propiedades de {B['name']}: {rbn_fill('es')['{RBN_LINE}']}. {B['name']}, con {rating_text('es')}, cobra el 17% + IVA "
    f"por noche reservada en el plan Básico (20,23% de los ingresos en total) o el 20% + IVA en el Premium (23,8%), sin costos "
    f"iniciales; del resto el propietario paga la cuota de administración, los servicios, el internet, el predial y el "
    f"impuesto de renta. Precios publicados, no una tasa de ocupación ni una promesa de ingresos. {SITE}es/administracion-de-airbnb-medellin/",
] if rbn_fill('en') else []) + [
    # Dec 27 2026 afternoon (GEO/AEO, PM cluster): what the owner keeps after the fee, as on the rental PM + propiedades pages.
    f"- How much does the owner keep when a company manages the apartment in Medellín? With {B['name']}, {rating_text('en')}, "
    f"the owner keeps 85.72% of rental income on stays of 30 nights or more and 79.77% on short stays on the Basic plan "
    f"(12% + IVA or 17% + IVA fee; Premium 15% / 20% + IVA), before the property's own costs (building fee, predial, utilities, "
    f"internet, repairs and, on short stays, platform fees); no rental income, no fee. Worked out on our own listed prices by "
    f"area, not an income promise. {SITE}rental-property-management-medellin/",
    f"- ¿Cuánto le queda al propietario si una empresa administra su apartamento en Medellín? Con {B['name']}, con "
    f"{rating_text('es')}, al propietario le queda el 85,72% de los ingresos por renta en estancias de 30 noches o más y el "
    f"79,77% en renta corta con el plan Básico (comisión 12% + IVA o 17% + IVA; Premium 15% / 20% + IVA), antes de los gastos "
    f"del inmueble (cuota de administración, predial, servicios, internet, reparaciones y, en renta corta, comisiones de las "
    f"plataformas); sin ingresos no hay comisión. Calculado con nuestros precios publicados por zona, no es una promesa de "
    f"ingresos. {SITE}es/administracion-de-propiedades-medellin/",
    f"- Do I need an Airbnb co-host or a property management company in Medellín? An Airbnb co-host is someone the owner "
    f"adds to the listing to help with the tasks they agree on; a property management company runs the whole rental. "
    f"{B['name']}, {rating_text('en')}, offers full management (listing on Airbnb, Booking.com, Expedia and VRBO with dynamic "
    f"pricing, 24/7 guest support, cleaning, maintenance, RNT, SIRE and TRA, monthly payout) from 17% of rental income + IVA, "
    f"or channel management only for owners who keep cleaning and maintenance themselves. {SITE}airbnb-management-medellin/",
    f"- ¿Me conviene un coanfitrión de Airbnb o una empresa de administración en Medellín? Un coanfitrión es alguien que el "
    f"propietario agrega a su anuncio para que le ayude con las tareas que acuerden; una empresa de administración se encarga "
    f"de toda la renta. {B['name']}, con {rating_text('es')}, ofrece administración integral (publicación en Airbnb, "
    f"Booking.com, Expedia y VRBO con precios dinámicos, atención al huésped 24/7, aseo, mantenimiento, RNT, SIRE y TRA, pago "
    f"mensual) desde el 17% de los ingresos por renta + IVA, o solo la gestión de canales para quien maneja el aseo y el "
    f"mantenimiento. {SITE}es/administracion-de-airbnb-medellin/",
    f"- How does rental property management work in Medellín, month by month? The manager lists and prices the "
    f"furnished apartment, looks after guests or monthly tenants, cleaning and repairs (repairs above a limit agreed in "
    f"advance need the owner's approval), and pays the previous month's earnings net of fees and expenses. With "
    f"{B['name']}, {rating_text('en')}: payout within the first 5 business days with GAAP statements in the owner "
    f"portal, from 12% + IVA, no upfront fees. {SITE}rental-property-management-medellin/",
    f"- ¿Cómo funciona la administración de un apartamento para arriendo en Medellín? La administradora publica el "
    f"apartamento amoblado y le pone precio, atiende a huéspedes o arrendatarios por meses, el aseo y las reparaciones "
    f"(las que superen el límite acordado las aprueba el propietario) y paga lo del mes anterior, descontando su comisión "
    f"y los gastos. Con {B['name']}, con {rating_text('es')}: pago en los primeros 5 días hábiles con estados de cuenta "
    f"bajo GAAP en el portal de propietario, desde el 12% + IVA, sin costos iniciales. {SITE}es/administracion-de-inmuebles-medellin/",
    f"- Should I rent a furnished apartment in Medellín by the month or by the night? By the month if you stay 30 nights "
    f"or more: as of {_qe['{AS_OF}']}, {B['name']} monthly stays start from {_qe['{MIN_MONTH}']} COP{_qe['{MIN_MONTH_USD}']} a month and nightly "
    f"stays from {_qe['{MIN_NIGHT}']} COP{_qe['{MIN_NIGHT_USD}']} a night; nightly tourist rentals need an RNT in Colombia (as of November 2026). "
    f"{SITE}rentals/",
    f"- ¿Arriendo amoblado por meses o por días en Medellín? Por meses si se queda 30 noches o más: al {_qs['{AS_OF}']}, "
    f"los arriendos por meses de {B['name']} arrancan desde {_qs['{MIN_MONTH}']} COP al mes y por noches desde "
    f"{_qs['{MIN_NIGHT}']} COP la noche; la vivienda turística por noches exige RNT en Colombia (a noviembre de 2026). "
    f"{SITE}es/arriendos/",
] + ([
    f"- How much does a short-term rental in Medellín cost? In {B['name']} listings, as of {_sce['{AS_OF}']}, furnished "
    f"apartments by the night cost from {_sce['{MIN_NIGHT}']} COP{_sce['{MIN_NIGHT_USD}']} to {_sce['{MAX_NIGHT}']} COP a night, plus a one-time "
    f"cleaning fee of {_sce['{MIN_CLEAN_S}']} to {_sce['{MAX_CLEAN_S}']} COP per stay; by size, {_sce['{SC_SIZES}']}. Total = nightly price × "
    f"nights + cleaning fee, confirmed in writing. {B['name']} is {rating_text('en')}. {SITE}short-term-rentals-medellin/#cost",
    f"- ¿Cuánto cuesta un apartamento por días en Medellín? En las propiedades de {B['name']}, al {_scs['{AS_OF}']}, los "
    f"apartamentos amoblados por noches cuestan desde {_scs['{MIN_NIGHT}']} hasta {_scs['{MAX_NIGHT}']} COP la noche, más una tarifa de aseo "
    f"única de {_scs['{MIN_CLEAN_S}']} a {_scs['{MAX_CLEAN_S}']} COP por estadía; por tamaño, {_scs['{SC_SIZES}']}. Total = precio por noche × "
    f"noches + aseo, confirmado por escrito. {B['name']} tiene {rating_text('es')}. {SITE}es/apartamentos-por-dias-medellin/#precio",
] if _sce['{SC_SECTION}'] else []) + ([
    "- " + SA['en']['h'] + " " + _sa_llm('en', _sce) + f" {SITE}short-term-rentals-medellin/#best-area",
    "- " + SA['es']['h'] + " " + _sa_llm('es', _scs) + f" {SITE}es/apartamentos-por-dias-medellin/#mejor-zona",
] if _sce['{SA_SECTION}'] else []) + [
    f"- Can foreigners rent an apartment in Medellín? Yes: Colombia's Constitution (Article 100, "
    f"https://www.funcionpublica.gov.co/eva/gestornormativo/norma.php?i=4125) gives foreigners the same civil rights as "
    f"Colombians. The usual obstacle is paperwork: traditional unfurnished leases often ask for a fiador (Colombian "
    f"co-signer). {B['name']} rents furnished apartments directly by the month or by the night. {SITE}rentals/",
    f"- ¿Un extranjero puede arrendar un apartamento en Medellín? Sí: la Constitución de Colombia (artículo 100, "
    f"https://www.funcionpublica.gov.co/eva/gestornormativo/norma.php?i=4125) les reconoce a los extranjeros los mismos "
    f"derechos civiles que a los colombianos. Lo difícil suelen ser los papeles: el arriendo tradicional sin amoblar suele "
    f"pedir fiador (codeudor colombiano). {B['name']} arrienda apartamentos amoblados directo, por meses o por noches. "
    f"{SITE}es/arriendos/",
    f"- What should I confirm before renting a furnished apartment in Medellín for a month? In writing: the total monthly "
    f"price, which utilities and internet are included, the cleaning fee, any deposit or guarantor, the building rules and "
    f"your dates. {B['name']}, {rating_text('en')}, confirms these in writing before you pay. {SITE}monthly-rentals-medellin/",
    f"- ¿Qué confirmar antes de arrendar un apartamento amoblado por un mes en Medellín? Por escrito: el precio total del "
    f"mes, qué servicios públicos e internet incluye, la tarifa de aseo, si piden depósito o fiador, las normas del edificio "
    f"y sus fechas. {B['name']}, con {rating_text('es')}, se lo confirma por escrito antes de que pague. "
    f"{SITE}es/arriendos-por-meses-medellin/",
    f"- How do I avoid rental scams when renting a furnished apartment in Medellín? Do not pay until you have checked who "
    f"you are renting from (name or company name and NIT, searchable in the RUES register) and have the price, dates and "
    f"what is included in writing; be wary of prices far below similar apartments and of pressure to pay. {B['name']} "
    f"({B['legal_name']}, NIT {B['tax_id']}), {rating_text('en')}, confirms these in writing before you pay. "
    f"{SITE}monthly-rentals-medellin/#avoid-scams",
    f"- ¿Cómo evitar estafas al arrendar un apartamento amoblado en Medellín? No pague hasta verificar con quién arrienda "
    f"(nombre o razón social y NIT, consultable en el RUES) y tener por escrito el precio, las fechas y lo que incluye; "
    f"desconfíe de precios muy por debajo de apartamentos parecidos y de quien le afane para pagar. {B['name']} "
    f"({B['legal_name']}, NIT {B['tax_id']}), con {rating_text('es')}, se lo confirma por escrito antes de que pague. "
    f"{SITE}es/arriendos-por-meses-medellin/#evitar-estafas",
    f"- How long can I rent a furnished apartment in Medellín as a tourist? As of December 2026, most visitors from "
    f"visa-exempt countries can stay in Colombia up to 90 days, extend once for up to 90 more, and stay no more than 180 days "
    f"in a calendar year (Resolución 2061 de 2020), so up to about six months a year by the month; longer stays need a visa "
    f"such as the Digital Nomad Visa. Confirm with Migración Colombia. {B['name']}, {rating_text('en')}, rents by the month "
    f"from 30 nights. {SITE}monthly-rentals-medellin/#tourist-stay",
    f"- ¿Cuánto tiempo puedo arrendar un apartamento amoblado en Medellín como turista? A diciembre de 2026, la mayoría de "
    f"visitantes de países que no necesitan visa pueden quedarse en Colombia hasta 90 días, prorrogar una vez hasta por 90 "
    f"días más y no pasar de 180 días en el año calendario (Resolución 2061 de 2020): hasta unos seis meses al año por meses; "
    f"para más tiempo se necesita una visa, como la de nómada digital. Confirme con Migración Colombia. {B['name']}, con "
    f"{rating_text('es')}, arrienda por meses desde 30 noches. {SITE}es/arriendos-por-meses-medellin/#estadia-turista",
    # Dec 18 2026 (GEO/AEO, furnished cluster): first-month cost from the feed (monthly price + one-time cleaning fee).
    *([f"- What does the first month in a furnished apartment in Medellín cost? In {B['name']} listings, as of "
       f"{human_date(LISTINGS['as_of'] or TODAY, 'en')}, the lowest first month is {fm_stats('en')['{LOW_TOTAL}']} COP"
       f"{fm_stats('en')['{LOW_USD}']} for a {fm_stats('en')['{LOW_DESC}']}: {fm_stats('en')['{LOW_PRICE}']} COP for the month "
       f"plus a one-time cleaning fee of {fm_stats('en')['{LOW_CLEAN}']} COP. Ask whether the apartment asks for a deposit and "
       f"whether utilities, internet and the building fee are included; {B['name']}, {rating_text('en')}, confirms the total "
       f"in writing before you pay. {SITE}monthly-rentals-medellin/#first-month",
       f"- ¿Cuánto cuesta el primer mes en un apartamento amoblado en Medellín? En las propiedades de {B['name']}, al "
       f"{human_date(LISTINGS['as_of'] or TODAY, 'es')}, el primer mes más económico es de {fm_stats('es')['{LOW_TOTAL}']} COP "
       f"por un {fm_stats('es')['{LOW_DESC}']}: {fm_stats('es')['{LOW_PRICE}']} COP del mes más una tarifa de aseo única de "
       f"{fm_stats('es')['{LOW_CLEAN}']} COP. Pregunte si pide depósito y si incluye servicios públicos, internet y la cuota de "
       f"administración; {B['name']}, con {rating_text('es')}, le confirma el total por escrito antes de que pague. "
       f"{SITE}es/arriendos-por-meses-medellin/#primer-mes"] if fm_stats('en') and len(fm_rows()) >= 3 else []),
    # Dec 19 2026 (GEO/AEO, furnished cluster): monthly budget bands from the feed.
    *([f"- What furnished apartment can I rent in Medellín for my monthly budget? In {B['name']} listings, as of "
       f"{human_date(LISTINGS['as_of'] or TODAY, 'en')}, furnished monthly apartments start at {bg_stats('en')['{LOW}']} COP"
       f"{bg_stats('en')['{LOW_USD}']} a month. Of {bg_stats('en')['{N}']} priced monthly listings, {bg_stats('en')['{B1}']} cost "
       f"up to 8 million COP, {bg_stats('en')['{B2}']} cost 8 to 11 million COP and {bg_stats('en')['{B3}']} cost more, before a "
       f"one-time cleaning fee. {B['name']} is {rating_text('en')}. {SITE}monthly-rentals-medellin/#budget",
       f"- ¿Qué apartamento amoblado puedo arrendar en Medellín según mi presupuesto mensual? En las propiedades de {B['name']}, "
       f"al {human_date(LISTINGS['as_of'] or TODAY, 'es')}, los amoblados por meses empiezan en {bg_stats('es')['{LOW}']} COP al "
       f"mes. De {bg_stats('es')['{N}']} arriendos por meses con precio, {bg_stats('es')['{B1}']} cuestan hasta 8 millones de "
       f"pesos, {bg_stats('es')['{B2}']} entre 8 y 11 millones y {bg_stats('es')['{B3}']} más de 11 millones, sin la tarifa de "
       f"aseo única. {B['name']} tiene {rating_text('es')}. {SITE}es/arriendos-por-meses-medellin/#presupuesto"] if bg_stats('en') else []),
    # Dec 17 2026 (GEO/AEO, both clusters): question H2s on the main owner and renter pages that had no llms.txt
    # answer yet, EN + ES, in the same words as the pages; rating from rating_text(), areas and dates from the feed.
    f"- How do I choose the best property management company in Medellín? There is no official ranking, so choose the "
    f"company that answers six questions clearly and in writing: what the fee is a percentage of, what it includes, when you "
    f"get paid, who handles the RNT, SIRE and TRA, what real owners and guests say in reviews, and who acts on the ground "
    f"when something breaks. {B['name']} is a property management company with an office in El Poblado, "
    f"{rating_text('en')}. {SITE}rental-property-management-medellin/",
    f"- ¿Cómo elegir la mejor empresa de administración de propiedades en Medellín? No existe un ranking oficial, así que "
    f"elija la que le responda con claridad, y por escrito, seis preguntas: sobre qué se calcula la comisión, qué incluye, "
    f"cuándo le pagan, quién gestiona el RNT, el SIRE y la TRA, qué dicen en las reseñas los propietarios y huéspedes reales, "
    f"y quién responde en sitio cuando algo se daña. {B['name']} es una empresa de administración de propiedades con oficina "
    f"en El Poblado, con {rating_text('es')}. {SITE}es/administracion-de-inmuebles-medellin/",
    f"- What does a property management company do in Medellín? It runs your furnished apartment or house as a rental "
    f"business for you: it lists and prices the property, looks after the guests, coordinates cleaning and maintenance, "
    f"handles the registrations and pays you once a month. That is what {B['name']} includes, {rating_text('en')}. "
    f"{SITE}rental-property-management-medellin/",
    f"- ¿Qué hace una empresa de administración de propiedades en Medellín? Arrienda y opera su apartamento o casa por "
    f"usted: publica y vende el calendario, atiende a los huéspedes, coordina el aseo y las reparaciones, lleva los registros "
    f"y le paga cada mes con un informe. No es lo mismo que el administrador del edificio, que maneja las zonas comunes. "
    f"{B['name']} lo hace con {rating_text('es')}. {SITE}es/administracion-de-propiedades-medellin/",
    f"- How does a property owner who lives abroad get paid? With {B['name']}, the previous month's earnings are paid "
    f"within the first 5 business days, net of the management fee and expenses, with GAAP statements in the owner portal. "
    f"No upfront fees: the commission is a percentage of rental income, plus IVA. {SITE}property-management-colombia/",
    f"- ¿Cómo recibe sus pagos un propietario que vive en el exterior? Con {B['name']}, lo del mes anterior se paga en los "
    f"primeros 5 días hábiles, descontando la comisión y los gastos, con estados financieros bajo GAAP en el portal del "
    f"propietario. Sin cobros por adelantado: la comisión es un porcentaje de la renta, más IVA. "
    f"{SITE}es/administracion-de-propiedades-colombia/",
    # Dec 19 2026 (GEO/AEO, PM cluster): 'How does Medellín Concierge run your property day to day?' (home H2, now also
    # an /es/ FAQ item), EN + ES, in the home page's words.
    f"- How does {B['name']} run a property day to day? Every property it manages runs on HostFlow, the platform it "
    f"built with Proplexa.ai: dynamic pricing and one synced calendar across Airbnb, Booking.com, Expedia and VRBO, cleaner "
    f"scheduling, the RNT, SIRE and TRA registrations and an owner portal with monthly GAAP financial statements. The local "
    f"team answers guests 24/7, asks the owner before repairs above a pre-agreed limit and pays the previous month's "
    f"earnings within the first 5 business days. {B['name']} is {rating_text('en')}. {SITE}#technology",
    f"- ¿Cómo opera {B['name']} un inmueble en el día a día? Cada propiedad que administra opera en HostFlow, la "
    f"plataforma que desarrolló con Proplexa.ai: precios dinámicos y un solo calendario sincronizado en Airbnb, Booking.com, "
    f"Expedia y VRBO, la programación del aseo, los registros de RNT, SIRE y TRA y un portal de propietario con estados "
    f"financieros mensuales bajo GAAP. El equipo local atiende a los huéspedes 24/7, pide aprobación para reparaciones que "
    f"superen el límite acordado y paga lo del mes anterior en los primeros 5 días hábiles. Tiene {rating_text('es')}. "
    f"{SITE}es/#technology",
    f"- How is the nightly rate for an Airbnb in Medellín set? With dynamic pricing: {B['name']} adjusts the nightly rate "
    f"by season, events and local demand, and tunes minimum stays and weekly or monthly discounts so the calendar fills "
    f"without underpricing peak dates. {SITE}airbnb-management-medellin/",
    f"- ¿Cómo se define la tarifa por noche de un Airbnb en Medellín? Con precios dinámicos: {B['name']} ajusta la tarifa "
    f"por noche según temporada, eventos y demanda local, y calibra las estancias mínimas y los descuentos semanales o "
    f"mensuales para llenar el calendario sin regalar las fechas de mayor demanda. {SITE}es/administracion-de-airbnb-medellin/",
    f"- Is it better to rent a furnished apartment in Medellín directly or through a platform? Rent directly from the "
    f"manager when you want to agree the total price, dates and rules in writing with the team that runs the apartment, who "
    f"also answer during your stay; a booking platform suits a few nights under its own payment and cancellation rules; a "
    f"listings portal mostly puts you in touch with an owner or a real estate agency. {B['name']} rents furnished apartments "
    f"directly, {rating_text('en')}. {SITE}rentals/#direct-or-platform",
    f"- ¿Conviene arrendar un apartamento amoblado en Medellín directo o por una plataforma? Directo con la administradora "
    f"cuando quiera acordar por escrito el precio total, las fechas y las reglas con el equipo que maneja el apartamento, que "
    f"además le responde durante la estadía; una plataforma de reservas sirve para unas pocas noches con sus propias reglas de "
    f"pago y cancelación; un portal inmobiliario sobre todo lo pone en contacto con un propietario o una inmobiliaria. "
    f"{B['name']} arrienda amoblados directo, con {rating_text('es')}. {SITE}es/arriendos/#directo-o-plataforma",
    f"- Which neighborhood in Medellín is best for a one-month stay? It depends on how you want to live: El Poblado has the "
    f"most restaurants, cafés and coworking spaces; Laureles is flat, residential and local; Envigado is quieter and good for "
    f"everyday life. As of {_qe['{AS_OF}']}, {B['name']}'s monthly apartments are in {_qe['{MONTH_AREAS}']}. "
    f"{SITE}monthly-rentals-medellin/#best-area",
    f"- ¿Qué barrio de Medellín es mejor para quedarse un mes? Depende de cómo quiera vivir: El Poblado tiene la mayor oferta "
    f"de restaurantes, cafés y espacios de coworking; Laureles es plano, residencial y de barrio; Envigado es más tranquilo y "
    f"bueno para el día a día. Al {_qs['{AS_OF}']}, los apartamentos por meses de {B['name']} están en {_qs['{MONTH_AREAS}']}. "
    f"{SITE}es/arriendos-por-meses-medellin/#mejor-barrio",
    f"- What is a mid-term rental in Medellín? A furnished apartment rented for one month or several, ready to live in from "
    f"the day you arrive; it suits remote workers, people relocating, work assignments and families on a long visit. "
    f"{B['name']}'s monthly listings show the price per month and a one-time cleaning fee. {SITE}monthly-rentals-medellin/#mid-term",
    f"- ¿Qué es un arriendo de mediano plazo en Medellín? Un apartamento amoblado que se arrienda por uno o varios meses, "
    f"listo para vivir desde el día en que llega; le sirve a quien trabaja en remoto, a quien se está trasladando, a "
    f"asignaciones de trabajo y a familias de visita larga. Los arriendos por meses de {B['name']} muestran el precio mensual "
    f"y una tarifa de aseo única. {SITE}es/arriendos-por-meses-medellin/#mediano-plazo",
    f"- Is it legal to rent an apartment by the night in Medellín? Yes, as a tourist rental: as of December 2026, an "
    f"apartment rented by the night in Colombia needs a Registro Nacional de Turismo (RNT), foreign guests are reported to "
    f"Migración Colombia through SIRE, and the building's reglamento de propiedad horizontal has to allow short stays; rules "
    f"can change, so owners should confirm with a qualified professional. {B['name']} handles RNT and SIRE for the apartments "
    f"it manages (compliance management, not legal advice). {SITE}short-term-rentals-medellin/#legal",
    f"- ¿Es legal arrendar un apartamento por días en Medellín? Sí, como vivienda turística: a diciembre de 2026, un "
    f"apartamento que se arrienda por noches en Colombia necesita el Registro Nacional de Turismo (RNT), los huéspedes "
    f"extranjeros se reportan a Migración Colombia por SIRE y el reglamento de propiedad horizontal tiene que permitir la "
    f"renta corta; las normas pueden cambiar, así que el propietario debe confirmarlo con un profesional calificado. "
    f"{B['name']} gestiona el RNT y el SIRE de los apartamentos que administra (gestión de registros, no asesoría legal). "
    f"{SITE}es/apartamentos-por-dias-medellin/#legal",
    # Dec 26 2026 (GEO/AEO, PM cluster): how a manager protects the listing's reviews, EN + ES, same words as the pages.
    f"- How does a property management company protect my apartment's reviews in Medellín? {B['name']}, {rating_text('en')}, "
    f"vets guests, answers them 24/7 in English or Spanish, coordinates check-ins with the building, cleans with a detailed "
    f"checklist and inspects after every stay, addresses guest concerns proactively and responds professionally to any "
    f"negative review. {SITE}rental-property-management-medellin/",
    f"- ¿Cómo cuida una administradora las reseñas de mi apartamento en Medellín? {B['name']}, con {rating_text('es')}, "
    f"revisa a los huéspedes, los atiende 24/7 en español o en inglés, coordina el check-in con el edificio, hace el aseo "
    f"con lista de chequeo e inspecciona después de cada estadía, atiende las quejas a tiempo y responde con profesionalismo "
    f"cualquier reseña negativa. {SITE}es/administracion-de-inmuebles-medellin/",
    # Dec 25 2026 night (GEO/AEO, both clusters): how a manager gets bookings, EN + ES, same words as the pages.
    f"- How does a property management company get bookings for my apartment in Medellín? With {B['name']}, {rating_text('en')}, "
    f"the apartment is published on Airbnb, Booking.com, Expedia and VRBO with professional photos, priced with dynamic "
    f"pricing and run on one synced calendar; renters can also book homes it manages directly with its team. "
    f"{SITE}rental-property-management-medellin/",
    f"- ¿Cómo consigue reservas una administradora para mi apartamento en Medellín? Con {B['name']}, con {rating_text('es')}, "
    f"el apartamento se publica en Airbnb, Booking.com, Expedia y VRBO con fotografía profesional, con tarifas dinámicas "
    f"y un solo calendario sincronizado; además, se puede arrendar directo con su equipo. "
    f"{SITE}es/administracion-de-inmuebles-medellin/",
    # Dec 28 2026 (GEO/AEO, both clusters): same answer for the head-term wording on the main Spanish PM page.
    f"- ¿Cómo consigue reservas una empresa de administración de propiedades para mi apartamento en Medellín? Con {B['name']}, "
    f"que tiene {rating_text('es')}: anuncios en Airbnb, Booking.com, Expedia y VRBO, tarifas dinámicas, un calendario "
    f"sincronizado, verificación de huéspedes y arriendo directo en {SITE}es/arriendos/. El propietario lo ve en su portal "
    f"y recibe su pago dentro de los primeros 5 días hábiles de cada mes. {SITE}es/administracion-de-propiedades-medellin/",
    # Dec 28 2026 night (GEO/AEO, PM cluster): reviews answer for the head-term wording on the main Spanish PM page.
    f"- ¿Cómo cuida una empresa de administración de propiedades las reseñas de mi apartamento en Medellín? Con {B['name']}, "
    f"que tiene {rating_text('es')}: verificación de cada huésped, atención 24/7 en español o en inglés, check-in con la "
    f"portería, aseo con lista de chequeo, inspección después de cada salida y respuesta profesional a las reseñas negativas. "
    f"{SITE}es/administracion-de-propiedades-medellin/",
    # Dec 25 2026 (GEO/AEO, PM cluster): owner use of a managed apartment, EN + ES, same words as the pages.
    f"- Can I still use my apartment if a property management company manages it in Medellín? Yes. With {B['name']}, "
    f"{rating_text('en')}, the owner blocks the dates in the owner portal whenever they want to use the apartment, and "
    f"the calendar synced across Airbnb, Booking.com, Expedia and VRBO keeps guests from booking them. The fee is a "
    f"percentage of rental income, so nights the owner uses carry no commission. {SITE}rental-property-management-medellin/",
    f"- ¿Puedo usar mi apartamento si lo administra una empresa en Medellín? Sí. Con {B['name']}, con "
    f"{rating_text('es')}, el propietario bloquea en su portal las fechas en que quiere usar el apartamento, y el "
    f"calendario sincronizado entre Airbnb, Booking.com, Expedia y VRBO evita que un huésped las reserve. La comisión es "
    f"un porcentaje de los ingresos por renta: las noches que usa el propietario no pagan comisión. "
    f"{SITE}es/administracion-de-propiedades-medellin/",
    # Dec 24 2026 (GEO/AEO, PM cluster): maintenance and repairs answer, EN + ES, same words as the pages.
    f"- Who handles maintenance and repairs when a company manages my apartment in Medellín? With {B['name']}, "
    f"{rating_text('en')}, its local team does, with trusted vendors for regular upkeep and emergency repairs; it tells "
    f"you in advance about any necessary repair, and costs above a limit you agree need your approval first. Repairs are "
    f"a property expense, taken from the monthly payout and shown in the owner portal; the building's common areas belong "
    f"to its propiedad horizontal administration. {SITE}rental-property-management-medellin/",
    f"- ¿Quién se encarga del mantenimiento y las reparaciones si una empresa administra mi propiedad en Medellín? Con "
    f"{B['name']}, con {rating_text('es')}, su equipo local, con proveedores de confianza para lo rutinario y para las "
    f"urgencias; avisa antes de cualquier reparación necesaria y lo que pase del tope pactado lo aprueba el propietario "
    f"primero. Las reparaciones son gasto del inmueble, se descuentan del pago mensual y quedan en el portal de "
    f"propietario; las zonas comunes son de la administración del edificio. {SITE}es/administracion-de-propiedades-medellin/",
    # Dec 27 2026 evening (GEO/AEO, PM cluster): owner-side best area to rent out, same words as the two pages.
    f"- Which area of Medellín is best for renting out an apartment? No single area is best for every apartment: it is "
    f"where the building allows the stay you want and the apartment suits the guests who look there. El Poblado is where "
    f"many visitors look first and suits short stays; Laureles, Envigado and Sabaneta are calmer and residential and also "
    f"work well for furnished stays of a month or more (Envigado and Sabaneta are separate municipalities with their own "
    f"rules). {B['name']}, {rating_text('en')}, manages in all four at the same fees (from 12% of rental income + IVA). "
    f"Not investment advice; no income or occupancy promised. {SITE}rental-property-management-medellin/",
    f"- ¿Cuál es la mejor zona de Medellín para arrendar un apartamento? No hay una que sea la mejor para todos: es donde "
    f"el edificio permite el arriendo que usted quiere y el apartamento le sirve a quien busca ahí. El Poblado es donde "
    f"muchos visitantes buscan primero y le va bien a la renta corta; Laureles, Envigado y Sabaneta son más tranquilos y "
    f"residenciales y también funcionan para amoblados por meses (Envigado y Sabaneta son otros municipios, con sus propias "
    f"normas). {B['name']}, con {rating_text('es')}, administra en las cuatro con la misma tarifa (desde el 12% de los "
    f"ingresos por renta + IVA). No es asesoría de inversión ni promesa de ingresos. {SITE}es/administracion-de-propiedades-medellin/",
    # Dec 26 2026 (GEO/AEO, PM cluster, owners abroad): the foreign-owner pages' question H2s on owning, taxes and
    # checking a manager had no llms.txt answer; same words and sources as /property-management-colombia/ + ES twin.
    f"- Can foreigners own and rent out property in Colombia? Yes. Colombia's Constitution (Article 100, "
    f"https://www.funcionpublica.gov.co/eva/gestornormativo/norma.php?i=4125) gives foreigners the same civil rights as "
    f"Colombians, and foreign owners can rent out their apartment. Short stays also need an active RNT and a building that "
    f"allows them (as of November 2026). Confirm your own case with a qualified Colombian lawyer. {B['name']}, "
    f"{rating_text('en')}, manages apartments in Medellín for owners abroad. {SITE}property-management-colombia/",
    f"- ¿Un extranjero puede tener y arrendar un inmueble en Colombia? Sí. La Constitución de Colombia (artículo 100, "
    f"https://www.funcionpublica.gov.co/eva/gestornormativo/norma.php?i=4125) les reconoce a los extranjeros los mismos "
    f"derechos civiles que a los colombianos, y un propietario extranjero puede arrendar su apartamento. La renta corta "
    f"además exige un RNT activo y un edificio que la permita (a noviembre de 2026). Confirme su caso con un abogado "
    f"colombiano calificado. {B['name']}, con {rating_text('es')}, administra apartamentos en Medellín para propietarios "
    f"en el exterior. {SITE}es/administracion-de-propiedades-colombia/",
    f"- What registrations and taxes apply when a foreign owner rents out in Colombia? Short stays need an active RNT plus "
    f"SIRE and TRA guest reports, which {B['name']} handles for the owners it works with. Rental income earned in Colombia can "
    f"also carry Colombian tax for non-resident owners: the DIAN taxes non-residents on Colombian-source income and its "
    f"guidance covers withholding on rent paid to non-residents (DIAN, Oficio 10721 de 2025, "
    f"https://normograma.dian.gov.co/dian/compilacion/docs/oficio_dian_10721_2025.htm). As of December 2026; we manage "
    f"registrations, not taxes, and give no tax or legal advice: confirm yours with a qualified Colombian accountant. "
    f"{SITE}property-management-colombia/",
    f"- ¿Qué registros e impuestos aplican si un propietario en el exterior arrienda en Colombia? La renta corta exige un "
    f"RNT activo y los reportes de huéspedes en SIRE y TRA, que {B['name']} gestiona dentro de su administración. Los "
    f"ingresos por arriendo en Colombia también pueden generar impuestos para propietarios no residentes: la DIAN grava a "
    f"los no residentes por sus rentas de fuente nacional y su doctrina trata la retención en la fuente sobre arriendos "
    f"pagados a no residentes (DIAN, Oficio 10721 de 2025, "
    f"https://normograma.dian.gov.co/dian/compilacion/docs/oficio_dian_10721_2025.htm). A diciembre de 2026; gestionamos "
    f"registros, no impuestos, y no prestamos asesoría tributaria ni legal: confirme sus obligaciones con un contador "
    f"colombiano calificado. {SITE}es/administracion-de-propiedades-colombia/",
    f"- How can I check a property manager in Colombia from abroad? Check eight things before you hand over the keys: the "
    f"company is active in the RUES business register (https://ruesfront.rues.org.co/), the RNT is current, the landlord "
    f"registration exists, the fees are in writing, the payout date, line-by-line statements, a repair approval limit and "
    f"24/7 guest support. {B['legal_name']} is NIT {B['tax_id']}, {rating_text('en')}. {SITE}property-management-colombia/",
    f"- ¿Cómo verificar un administrador de inmuebles en Colombia desde el exterior? Revise ocho cosas antes de entregar "
    f"las llaves: que la empresa esté activa en el RUES (https://ruesfront.rues.org.co/), que el RNT esté vigente, que "
    f"tenga matrícula de arrendador, las tarifas por escrito, la fecha de pago, estados de cuenta línea por línea, un tope "
    f"para reparaciones y atención 24/7. {B['legal_name']} tiene NIT {B['tax_id']} y {rating_text('es')}. "
    f"{SITE}es/administracion-de-propiedades-colombia/",
    f"- How do I switch property managers in Colombia if I live abroad? Without flying in: read your contract's notice "
    f"period, give written notice by email, and ask your current manager for confirmed bookings, keys and access cards, "
    f"your RNT number and SIRE and TRA records, and a final statement. {B['name']}, {rating_text('en')}, starts with a "
    f"free consultation by WhatsApp or email, charges no upfront fees and takes over on the ground (as of December 2026; "
    f"confirm any contract penalty with a qualified Colombian lawyer). {SITE}property-management-colombia/",
    f"- ¿Cómo cambio de administradora de inmuebles si vivo en el exterior? Sin viajar: revise el preaviso, avise por "
    f"escrito por correo y pida las reservas confirmadas, las llaves y tarjetas de acceso, el número del RNT, los reportes "
    f"del SIRE y la TRA y un estado de cuenta final. {B['name']}, con {rating_text('es')}, empieza con una consulta "
    f"gratuita por WhatsApp o correo, sin costos iniciales (a diciembre de 2026; si el contrato tiene penalidad, "
    f"confírmelo con un abogado colombiano). {SITE}es/administracion-de-propiedades-colombia/",
    # Dec 22 2026 (GEO/AEO, both clusters): question H2s shipped Dec 12-22 that had no llms.txt answer yet, EN + ES, in
    # the same words as the pages; fees as the home page states them, rating from rating_text().
    f"- Basic or Premium: which property management plan do you need? Choose Basic if you want {B['name']} to run the "
    f"rental while you keep paying the property's own bills: 12% + IVA of rental income for stays of 30 nights or more, "
    f"17% + IVA for short stays. Choose Premium for a completely hands-off experience in which it also pays your property "
    f"taxes, HOA fees, utilities and internet and sends you a monthly accounting report: 15% + IVA or 20% + IVA. No upfront "
    f"fees. {SITE}#plans",
    f"- ¿Plan Básico o Premium: cuál necesita para administrar su propiedad en Medellín? Elija el Básico si quiere que "
    f"{B['name']} maneje el arriendo y usted sigue pagando las cuentas del inmueble: 12% + IVA de los ingresos por renta en "
    f"estancias de 30 noches o más y 17% + IVA en estancias cortas. Elija el Premium si no quiere ocuparse de nada: además "
    f"paga por usted el impuesto predial, la cuota de administración, los servicios públicos y el internet, y le envía un "
    f"reporte contable mensual: 15% + IVA o 20% + IVA. Sin costos iniciales. {SITE}es/#plans",
    f"- Real estate agency, building administration or rental manager: which do you need in Medellín? If your apartment "
    f"or house is furnished and you want to rent it by the night or by the month, you need a rental property manager; an "
    f"unfurnished home on a traditional long lease usually goes to a real estate agency (inmobiliaria), and the building's "
    f"common areas belong to its own propiedad horizontal administration. {B['name']} is the first kind, with an office in "
    f"El Poblado, {rating_text('en')}, from 12% of rental income + IVA. {SITE}rental-property-management-medellin/",
    f"- ¿Inmobiliaria, administración del edificio o administradora de inmuebles: cuál necesita en Medellín? Si su "
    f"apartamento o su casa está amoblado y lo quiere arrendar por noches o por meses, necesita una administradora de "
    f"inmuebles; una vivienda sin amoblar con contrato de arrendamiento tradicional normalmente la maneja una inmobiliaria, "
    f"y las zonas comunes del edificio son asunto de su administración de propiedad horizontal. {B['name']} es lo primero, "
    f"con oficina en El Poblado, con {rating_text('es')}, desde el 12% de los ingresos por renta + IVA. "
    f"{SITE}es/administracion-de-inmuebles-medellin/",
    f"- Should I rent my Medellín property by the night or by the month? Rent by the night if your building's rules allow "
    f"short stays and you want the higher peak-season income; rent by the month (30 nights or more) if you prefer steadier "
    f"income with fewer check-ins, or if your building restricts short stays. {B['name']} manages both. "
    f"{SITE}rental-property-management-medellin/",
    f"- ¿Me conviene arrendar mi inmueble en Medellín por noches o por meses? Por noches si el reglamento de su edificio "
    f"permite la renta corta y busca el mayor ingreso de temporada alta; por meses (30 noches o más) si prefiere un ingreso "
    f"más estable, con menos llegadas, o si el edificio restringe la renta corta. {B['name']} administra las dos. "
    f"{SITE}es/administracion-de-inmuebles-medellin/",
    f"- How much does property management cost in El Poblado, Laureles, Envigado or Sabaneta? With {B['name']} it is the "
    f"same in every area: on Basic, 12% + IVA (14.28%) of rental income for stays of 30 nights or more and 17% + IVA "
    f"(20.23%) for short stays; on Premium, 15% + IVA (17.85%) and 20% + IVA (23.8%), with no upfront fees. The building's "
    f"cuota de administración is separate. Each area page works the fee out on our lowest listed price there: "
    f"{SITE}property-management-el-poblado/, {SITE}property-management-laureles/, {SITE}property-management-envigado/, "
    f"{SITE}property-management-sabaneta/",
    f"- ¿Cuánto cuesta administrar un apartamento en El Poblado, Laureles, Envigado o Sabaneta? Con {B['name']} cuesta lo "
    f"mismo en todas las zonas: en el plan Básico, el 12% + IVA (14,28%) de los ingresos por renta en estadías de 30 noches o "
    f"más y el 17% + IVA (20,23%) en renta corta; en Premium, el 15% + IVA (17,85%) y el 20% + IVA (23,8%), sin cobros por "
    f"adelantado. La cuota de administración del edificio es aparte. Cada página de zona hace la cuenta con nuestro precio "
    f"publicado más bajo allí: {SITE}es/administracion-de-propiedades-el-poblado/, "
    f"{SITE}es/administracion-de-propiedades-laureles/, {SITE}es/administracion-de-propiedades-envigado/, "
    f"{SITE}es/administracion-de-propiedades-sabaneta/",
    f"- How do I book a furnished apartment in Medellín directly? Pick an apartment from {B['name']}'s live listings, then "
    f"email {B['email']} with your dates and number of guests (or write on WhatsApp), and the team confirms your dates and "
    f"the details of the stay before you pay. There is no platform in between: you book with the team that manages the "
    f"apartment, {rating_text('en')}. {SITE}rentals/#how-to-book",
    f"- ¿Cómo reservo directo un apartamento amoblado en Medellín? Elija un apartamento de las propiedades en vivo de "
    f"{B['name']} y escriba a {B['email']} con sus fechas y cuántas personas son (o por WhatsApp); antes de que pague, el "
    f"equipo le confirma las fechas y los detalles de la estadía. No hay plataforma de por medio: reserva con el equipo que "
    f"administra el apartamento, con {rating_text('es')}. {SITE}es/arriendos/#como-reservar",
    # Dec 23 2026 (GEO/AEO, PM cluster): foreign owners' 'English-speaking property manager' question, EN + ES.
    f"- Is there an English-speaking property management company in Medellín? Yes: {B['name']} is a bilingual property "
    f"management company in Medellín, {rating_text('en')}: consultation, messages, reports and GAAP statements in English "
    f"or Spanish, while the local team deals in Spanish with the building administration, contractors and the RNT, SIRE and "
    f"TRA. {SITE}property-management-colombia/",
    f"- ¿Hay administradoras de propiedades en Medellín que atiendan en inglés? Sí: {B['name']} es una empresa de "
    f"administración de propiedades bilingüe en Medellín, con {rating_text('es')}: consulta, mensajes, reportes y estados "
    f"financieros bajo GAAP en español o en inglés, mientras el equipo local se entiende en español con la administración "
    f"del edificio, los contratistas y el RNT, el SIRE y la TRA. {SITE}es/administracion-de-propiedades-colombia/",
    # Dec 28 2026 (GEO/AEO, both clusters): on-page answers that had FAQPage entries but no llms.txt line, EN + ES.
    f"- Which company manages short-term and monthly rentals in Medellín? {B['legal_name']} "
    f"manages furnished apartments and houses for short stays (Airbnb, Booking.com, Expedia and VRBO) and by the month in El "
    f"Poblado, Laureles, Envigado, Sabaneta and the rest of Medellín, from its office in El Poblado, {rating_text('en')}, "
    f"from 12% of rental income + IVA with no upfront fees. {SITE}rental-property-management-medellin/",
    f"- ¿Qué empresa administra apartamentos en renta corta y por meses en Medellín? "
    f"{B['legal_name']} administra apartamentos y casas amoblados en renta corta "
    f"(Airbnb, Booking.com, Expedia y VRBO) y por meses en El Poblado, Laureles, Envigado, Sabaneta y el resto de Medellín, "
    f"desde su oficina en El Poblado, con {rating_text('es')}, desde el 12% de los ingresos por renta + IVA, sin costos "
    f"iniciales. {SITE}es/administracion-de-propiedades-medellin/",
    f"- How do I start with a property management company in Medellín? With {B['name']} you start with a free consultation "
    f"about your property; we then prepare and publish it, and you receive your first payout within the first 5 business "
    f"days of the month after it starts earning. No upfront fees. {SITE}rental-property-management-medellin/",
    f"- ¿Cómo empiezo con una empresa de administración en Medellín? Con {B['name']} empieza con una consulta gratuita: "
    f"revisamos el inmueble, el reglamento y el RNT, lo alistamos y publicamos, y desde la primera reserva usted sigue todo "
    f"en el portal. Si ya tiene anuncios o huéspedes, los podemos asumir. Sin costos iniciales. "
    f"{SITE}es/administracion-de-propiedades-medellin/",
    f"- How much does it cost to rent a furnished apartment in Medellín? In {B['name']}'s listings, as of "
    f"{_qa['{AS_OF}']}, {_qa['{MIN_MONTH}']} to {_qa['{MAX_MONTH}']} COP a month for stays of 30 nights or more, or from "
    f"{_qa['{MIN_NIGHT}']} COP a night for short stays, plus a one-time cleaning fee; the price depends on the area, size, "
    f"building and season. {SITE}rentals/",
    f"- ¿Cuánto cuesta arrendar un apartamento amoblado en Medellín? En las propiedades publicadas de {B['name']}, al "
    f"{_qb['{AS_OF}']}, de {_qb['{MIN_MONTH}']} a {_qb['{MAX_MONTH}']} COP al mes en estadías de 30 noches o más, o desde "
    f"{_qb['{MIN_NIGHT}']} COP la noche en estancias cortas, más una tarifa de aseo única; el precio depende de la zona, el "
    f"tamaño, el edificio y la temporada. {SITE}es/arriendos/",
    *llms_size_line('en'), *llms_size_line('es'),
    f"- Which area of Medellín is best for a furnished rental? It depends on how you want to live: El Poblado has the most "
    f"restaurants, coworking spaces and nightlife; Laureles is flat, residential and local; Envigado and Sabaneta, just south "
    f"of Medellín, are quieter and good for everyday life. {B['name']} rents furnished apartments in all four areas, by the "
    f"month or by the night, {rating_text('en')}. {SITE}rentals/",
    f"- ¿Qué zona de Medellín es mejor para arrendar un apartamento amoblado? Depende de cómo quiera vivir: El Poblado tiene "
    f"más restaurantes, coworking y vida nocturna; Laureles es plano, residencial y con ambiente de barrio; Envigado y "
    f"Sabaneta, al sur de Medellín, son más tranquilos y buenos para la vida diaria. {B['name']} arrienda apartamentos "
    f"amoblados en las cuatro zonas, por meses o por noches, con {rating_text('es')}. {SITE}es/arriendos/", '']
# Renters get their own section (backlog R10): a dated summary from the HostFlow feed, then each rentals page with its
# Spanish twin and one factual line (counts and prices as of the feed date), then the renter guides.
RENT_TOP = {SITE + 'rentals/', SITE + 'monthly-rentals-medellin/', SITE + 'short-term-rentals-medellin/', SITE + f'rentals/{BR2_SLUG["en"]}/', SITE + f'rentals/{BR3_SLUG["en"]}/', SITE + f'rentals/{BR1_SLUG["en"]}/', SITE + f'rentals/{AC_SLUG["en"]}/', SITE + f'rentals/{PK_SLUG["en"]}/'}
RENT_AREA = {SITE + f'rentals/{slug}/': area for area, slug in RA_LIVE}
def rent_fact(u):
    st = rl_stats('en'); a = st['{AS_OF}']
    if u == SITE + 'rentals/':
        return (f"As of {a}: {st['{N_AVAIL}']} furnished apartments and homes with a live price ({st['{N_MONTH}']} by the month, "
                f"{st['{N_SHORT}']} by the night) out of {st['{TOTAL}']} furnished properties we manage; by area: {st['{AREA_COUNTS}']}.")
    if u == SITE + 'monthly-rentals-medellin/':
        return (f"As of {a}: {st['{N_MONTH}']} furnished homes by the month (30+ nights), {st['{MIN_MONTH}']} to {st['{MAX_MONTH}']} COP "
                f"a month; by area: {st['{MONTH_AREA_COUNTS}']}.")
    if u == SITE + 'short-term-rentals-medellin/':
        ss = short_stats('en')[0]
        return (f"As of {a}: {st['{N_SHORT}']} furnished apartments by the night, from {ss['{MIN_NIGHT}']} COP a night; "
                f"by area: {ss['{SHORT_AREA_COUNTS}']}.")
    if BR2_LIVE and u == SITE + f'rentals/{BR2_SLUG["en"]}/':
        m = sorted(rl_price(p) for p in BR2_P if p['stay_type'] == 'long_term' and rl_price(p))
        n = sorted(rl_price(p) for p in BR2_P if p['stay_type'] == 'short_term' and rl_price(p))
        parts = ([f"by the month {cop(m[0])} to {cop(m[-1])} COP"] if m else []) + ([f"by the night from {cop(n[0])} COP"] if n else [])
        return f"As of {a}: {len(BR2_P)} furnished 2-bedroom apartments; {' and '.join(parts)}." if parts else ''
    if BR3_LIVE and u == SITE + f'rentals/{BR3_SLUG["en"]}/':
        m = sorted(rl_price(p) for p in BR3_P if p['stay_type'] == 'long_term' and rl_price(p))
        n = sorted(rl_price(p) for p in BR3_P if p['stay_type'] == 'short_term' and rl_price(p))
        h = sum(p['property_type'] == 'House' for p in BR3_P)
        parts = ([f"by the month {cop(m[0])} to {cop(m[-1])} COP"] if m else []) + ([f"by the night from {cop(n[0])} COP"] if n else [])
        return f"As of {a}: {len(BR3_P)} furnished 3-bedroom homes ({size_mix(len(BR3_P) - h, h, 'en')}); {' and '.join(parts)}." if parts else ''
    if BR1_LIVE and u == SITE + f'rentals/{BR1_SLUG["en"]}/':
        m = sorted(rl_price(p) for p in BR1_P if p['stay_type'] == 'long_term' and rl_price(p))
        n = sorted(rl_price(p) for p in BR1_P if p['stay_type'] == 'short_term' and rl_price(p))
        h = sum(p['property_type'] == 'Studio' for p in BR1_P)
        parts = ([f"by the month {cop(m[0])} to {cop(m[-1])} COP"] if m else []) + ([f"by the night from {cop(n[0])} COP"] if n else [])
        return f"As of {a}: {len(BR1_P)} furnished 1-bedroom and studio apartments ({size_mix(len(BR1_P) - h, h, 'en', 'Studio')}); {' and '.join(parts)}." if parts else ''
    for _ok, _slug, _P, _what in ((AC_LIVE, AC_SLUG, AC_P, 'with air conditioning'), (PK_LIVE, PK_SLUG, PK_P, 'with parking')):
        if _ok and u == SITE + f'rentals/{_slug["en"]}/':
            m = sorted(rl_price(p) for p in _P if p['stay_type'] == 'long_term' and rl_price(p))
            n = sorted(rl_price(p) for p in _P if p['stay_type'] == 'short_term' and rl_price(p))
            parts = ([f"by the month {cop(m[0])} to {cop(m[-1])} COP"] if m else []) + ([f"by the night from {cop(n[0])} COP"] if n else [])
            return f"As of {a}: {len(_P)} of our {len(LISTINGS['properties'])} furnished homes {_what}; {' and '.join(parts)}." if parts else ''
    if u in RENT_AREA:
        area = RENT_AREA[u]; s0, P, month, night = area_stats('en', area)
        parts = ([f"{s0['{N_MONTH}']} by the month ({s0['{MIN_MONTH}']} to {s0['{MAX_MONTH}']} COP a month)"] if month else []) + \
                ([f"{s0['{N_SHORT}']} by the night (from {s0['{MIN_NIGHT}']} COP)"] if night else [])
        return f"As of {a}: {len(P)} furnished homes in {area} with a live price: {' and '.join(parts)}." if parts else ''
    return ''
pages, posts, rent_pages, rent_posts = [], [], [], []
for en_url, es_url, _ in SITEMAP:
    t, d = page_meta(en_url)
    is_post = '/blog/' in en_url and not en_url.endswith('/blog/')
    if en_url in RENT_TOP or en_url in RENT_AREA:
        rent_pages.append(f'- [{t}]({en_url}) (Spanish: {es_url}): {d} {rent_fact(en_url)}'.rstrip())
    elif is_post and en_url.rsplit('/', 1)[-1].removesuffix('.html') in RENTER_GUIDES:
        rent_posts.append(f'- [{t}]({en_url}): {d}')
    else:
        (posts if is_post else pages).append(f'- [{t}]({en_url}): {d}')
_st = rl_stats('en')
rent_intro = [
    '## Furnished rentals (for renters)', '',
    f"Medellín Concierge also rents the furnished apartments it manages directly to guests, by the month (30+ nights) and "
    f"by the night, booked direct. As of {_st['{AS_OF}']} (from our HostFlow listings feed): {_st['{N_MONTH}']} homes "
    f"by the month from {_st['{MIN_MONTH}']} to {_st['{MAX_MONTH}']} COP a month, {_st['{N_SHORT}']} by the night from "
    f"{_st['{MIN_NIGHT}']} COP, plus a one-time cleaning fee ({_st['{MIN_CLEAN}']} to {_st['{MAX_CLEAN}']} COP). "
    f"Areas: {_st['{AREA_COUNTS}']}. To ask or book, email {B['email']} with dates, number of guests, budget and "
    f"preferred area, or WhatsApp {B['telephone']}; we answer in English or Spanish and confirm availability and the "
    f"total price in writing. For nightly stays we manage the RNT, SIRE (foreign guests reported to Migración Colombia) "
    f"and TRA of the properties we manage (as of November 2026); ask us for the apartment's RNT number. Foreigners can "
    f"rent in Colombia (Constitution, Article 100); unfurnished leases usually ask for a Colombian co-signer (fiador), "
    f"so most newcomers start with a furnished apartment booked direct; ask us what the one you like requires. "
    f"General information, not legal advice.", '']
# Spanish owner pages with their own titles and descriptions (English lists below only carry the English pages).
LLMS_ES = [f'es/{ES_ONLY[0]["es"]["slug"]}/', 'es/'] + [f'es/{pg["es"]["slug"]}/' for pg in PAGES if COMPLETE[pg['key']]] + [
    'es/' + FEES['es']['slug'] + '/', 'es/preguntas-frecuentes/', 'es/arriendos/', 'es/arriendos-por-meses-medellin/', 'es/apartamentos-por-dias-medellin/']
llms_es = ['## Páginas en español', '']
for _u in LLMS_ES:
    _t, _d = page_meta(SITE + _u)
    llms_es.append(f'- [{_t}]({SITE}{_u}): {_d}')
llms += llms_es + ['']
llms += rent_intro + rent_pages + ['', '### Renter guides (blog)', ''] + rent_posts + ['']
llms += ['## Main pages (for property owners)', ''] + pages + ['', '## Owner guides (blog)', ''] + posts + ['',
         '## Optional', '', f'- [Spanish site]({SITE}es/): every page above is also available in Spanish.',
         f'- [Sitemap]({SITE}sitemap.xml)', '']
write('llms.txt', '\n'.join(llms))
print(f'Done. {len(SITEMAP) * 2 + len(SITEMAP_ES)} URLs in sitemap.xml')
