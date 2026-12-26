"""Build the static pages from shared shell and page fragments."""
from datetime import datetime
from html import escape
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape
import hashlib
import json
import re

from event_pages import story, detail, event_path
from geo_pages import (LOCALES, route_for, output_for, root_prefix, translate_markup, translate_attributes,
                       localized_event_dates, relative_links, spec_rows, comparison_table)

ROOT = Path(__file__).resolve().parent.parent
BASE_URL = 'https://pioneer-metal.github.io'
ASSETS = 'https://raw.githubusercontent.com/pioneer-metal/pioneer-metal.github.io/refs/heads/main/resources/'
PAGES = {'index': ('home', 'Steel profiles, formed at Pioneer'),
         'about': ('about', 'Manufacturing at Pioneer'),
         'products': ('products', 'Steel profiles and custom fabrication'),
         'news': ('news', 'Global exhibitions'),
         'contact': ('contact', 'Start a conversation')}
PAGES.update({'product-hub': ('products', 'Steel profiles'),
              'upvc-reinforcement': ('products', 'Galvanized steel reinforcement')})
EVENTS = json.loads((ROOT / 'site/events.json').read_text(encoding='utf-8'))
seen_event_ids = set()
for event in EVENTS:
    if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', event['id']) or event['id'] in seen_event_ids:
        raise ValueError('Event ids must be unique, lowercase URL-safe slugs')
    seen_event_ids.add(event['id'])
    start, end = datetime.fromisoformat(event['startsAt']), datetime.fromisoformat(event['endsAt'])
    if start.tzinfo is None or end.tzinfo is None or end <= start or event.get('bannerDays', 60) < 0:
        raise ValueError(f"Invalid event schedule: {event['id']}")
EVENT_PAGES = {event_path(event).removesuffix('.html'): event for event in EVENTS}
PAGES.update({name: ('news', event['name']) for name, event in EVENT_PAGES.items()})

COPY = json.loads((ROOT / 'site/strings.json').read_text(encoding='utf-8'))
GEO_COPY = json.loads((ROOT / 'site/geo-strings.json').read_text(encoding='utf-8'))
GEO_META = json.loads((ROOT / 'site/geo-meta.json').read_text(encoding='utf-8'))
GEO_ATTRIBUTES = json.loads((ROOT / 'site/geo-attributes.json').read_text(encoding='utf-8'))
SPECS = json.loads((ROOT / 'site/reinforcement.json').read_text(encoding='utf-8'))
for locale, copy in GEO_COPY.items():
    COPY[locale].update(copy)
(ROOT / 'events.js').write_text(
    '/* Generated from site/events.json. */\nconst siteEvents = '
    + json.dumps(EVENTS, ensure_ascii=False, indent=2) + ';\n',
    encoding='utf-8', newline='\n')
(ROOT / 'translations.js').write_text(
    '/* Generated from site/strings.json by scripts/build_site.py. */\nconst i18nData = '
    + json.dumps(COPY, ensure_ascii=False, indent=2) + ';\n',
    encoding='utf-8', newline='\n')
VERSION = hashlib.sha256(b''.join((ROOT / name).read_bytes() for name in ['style.css', 'main.js', 'translations.js', 'hero-emblem.js', 'resources/Favicon.svg', 'event-banner.js', 'events.js'])).hexdigest()[:10]
FAVICON_VERSION = hashlib.sha256((ROOT / 'resources/Favicon.png').read_bytes()).hexdigest()[:10]

COMPANY = {
    'name': 'Hebei Pioneer Metal Products Factory',
    'short_name': 'Pioneer Metal',
    'legal_name': "Wen'an County Zhongyuan Metal Products Co., Ltd.",
    'chinese_name': '文安县中原金属制品有限公司',
    'email': 'pioneermetal@163.com',
    'phone': '+8613656714278',
    'phone_display': '+86 136 5671 4278',
    'instagram': 'https://www.instagram.com/jackyqiu40/',
    'founded': '2006',
    'address': '106 East Street, Xinzhen Town, Hebei, China',
    'street': '106 East Street',
    'locality': 'Xinzhen Town',
    'region': 'Hebei',
    'country': 'CN',
}

PAGE_META = {
    'index': {
        'title': 'Hebei Pioneer Metal Products Factory | uPVC Window Reinforcement Steel',
        'description': (
            'Hebei Pioneer Metal Products Factory is a Chinese manufacturer of cold-rolled steel sections, '
            'including reinforcement steel for uPVC windows and doors, drywall sections and custom profiles.'
        ),
        'image': 'resources/Home_03.jpg',
    },
    'about': {
        'title': 'About | Hebei Pioneer Metal Products Factory',
        'description': (
            'Founded in 2006, Hebei Pioneer Metal Products Factory supplies cold-rolled steel sections, '
            'reinforcement steel for uPVC windows and doors, drywall sections and custom profiles.'
        ),
        'image': 'resources/AboutUs_01.jpg',
    },
    'products': {
        'title': 'uPVC Window Reinforcement Steel | Hebei Pioneer Metal Products Factory',
        'description': (
            'Reinforcement steel for uPVC windows and doors in C, U and tube sections. Thickness 0.7–2.0 mm, '
            'DX51D / Q235 / Q195, EN 10346. Drywall and custom sections also available.'
        ),
        'image': 'resources/Products_01.jpg',
    },
    'news': {
        'title': 'News & Exhibitions | Hebei Pioneer Metal Products Factory',
        'description': (
            'News, exhibitions and factory updates from Hebei Pioneer Metal Products Factory, including '
            'Eurasia Window Fair, FENSTERBAU FRONTALE and FESQUA Brazil.'
        ),
        'image': 'resources/News_01.jpg',
    },
    'contact': {
        'title': 'Contact | Hebei Pioneer Metal Products Factory',
        'description': (
            'Contact Hebei Pioneer Metal Products Factory about reinforcement steel for uPVC windows and doors. '
            f"Email {COMPANY['email']} or WhatsApp {COMPANY['phone_display']}."
        ),
        'image': 'resources/Home_03.jpg',
    },
}


def absolute_url(path):
    if path.startswith(('http://', 'https://')):
        return path
    return f'{BASE_URL}/{path.lstrip("/")}'


def organization_schema():
    return {
        '@type': 'Organization',
        '@id': f'{BASE_URL}/#organization',
        'name': COMPANY['name'],
        'legalName': COMPANY['legal_name'],
        'alternateName': [COMPANY['short_name'], 'Pioneer Metal Products Factory', COMPANY['chinese_name']],
        'url': f'{BASE_URL}/',
        'logo': f'{BASE_URL}/resources/Logo.png',
        'image': f'{BASE_URL}/resources/Home_03.jpg',
        'description': (
            'Chinese manufacturer of cold-rolled steel sections, including reinforcement steel '
            'for uPVC windows and doors, drywall and ceiling sections and custom profiles.'
        ),
        'foundingDate': COMPANY['founded'],
        'slogan': 'Precision is our promise.',
        'email': COMPANY['email'],
        'telephone': COMPANY['phone'],
        'address': {
            '@type': 'PostalAddress',
            'streetAddress': COMPANY['street'],
            'addressLocality': COMPANY['locality'],
            'addressRegion': COMPANY['region'],
            'addressCountry': COMPANY['country'],
        },
        'contactPoint': [{
            '@type': 'ContactPoint',
            'contactType': 'sales',
            'email': COMPANY['email'],
            'telephone': COMPANY['phone'],
            'url': 'https://wa.me/8613656714278',
            'availableLanguage': ['English', 'Chinese'],
            'areaServed': 'Worldwide',
        }],
        'sameAs': [COMPANY['instagram']],
        'areaServed': 'Worldwide',
        'knowsAbout': [
            'uPVC window reinforcement steel',
            'reinforcement steel for uPVC windows and doors',
            'cold-rolled steel profiles',
            'drywall and ceiling sections',
            'custom steel profiles',
        ],
    }


def website_schema():
    return {
        '@type': 'WebSite',
        '@id': f'{BASE_URL}/#website',
        'url': f'{BASE_URL}/',
        'name': COMPANY['name'],
        'alternateName': COMPANY['short_name'],
        'inLanguage': 'en',
        'publisher': {'@id': f'{BASE_URL}/#organization'},
    }


def product_schema():
    properties = [
        ('Thickness', SPECS['common']['thickness']),
        ('Material grades', SPECS['common']['grades']),
        ('Profile shapes', 'C, U, Tube'),
        ('Standard', SPECS['common']['standard']),
    ]
    properties.extend(
        (f'{shape} section {key}', value)
        for shape in ('C', 'U', 'Tube') for key, value in SPECS[shape].items()
    )
    return {
        '@type': 'Product',
        '@id': f'{BASE_URL}/products/upvc-steel-reinforcement/#product',
        'name': 'uPVC Window Reinforcement Steel',
        'alternateName': [
            'Reinforcement steel for uPVC windows and doors',
            'Steel reinforcement',
            'Galvanized steel profiles for uPVC/aluminium window and door systems',
        ],
        'description': (
            'High-strength galvanized steel profiles for uPVC/aluminium window and door systems, '
            'available in C, U and tube sections. Thickness 0.7–2.0 mm; material grades DX51D, '
            'Q235 and Q195; standard EN 10346.'
        ),
        'image': f'{BASE_URL}/resources/Products_01.jpg',
        'category': 'Steel reinforcement profile',
        'material': 'Galvanized steel',
        'brand': {'@type': 'Brand', 'name': COMPANY['name']},
        'manufacturer': {'@id': f'{BASE_URL}/#organization'},
        'url': f'{BASE_URL}/products/upvc-steel-reinforcement/',
        'additionalProperty': [
            {'@type': 'PropertyValue', 'name': name, 'value': value}
            for name, value in properties
        ],
    }


def page_schema(filename, title, description, canonical, image, locale='en'):
    page_type = 'ContactPage' if filename == 'contact' else 'AboutPage' if filename == 'about' else 'CollectionPage' if filename == 'news' else 'WebPage'
    graph = [
        organization_schema(),
        website_schema(),
        {
            '@type': page_type,
            '@id': f'{canonical}#webpage',
            'url': canonical,
            'name': title,
            'description': description,
            'inLanguage': locale,
            'isPartOf': {'@id': f'{BASE_URL}/#website'},
            'about': {'@id': f'{BASE_URL}/#organization'},
            'primaryImageOfPage': {'@type': 'ImageObject', 'url': image},
        },
    ]
    if filename != 'index':
        items = [{'@type': 'ListItem', 'position': 1, 'name': COPY[locale]['geo_breadcrumb_home'],
                  'item': f'{BASE_URL}/{route_for("index", locale)}'}]
        if filename in EVENT_PAGES:
            items.append({'@type': 'ListItem', 'position': 2, 'name': COPY[locale]['nav-news'],
                          'item': f'{BASE_URL}/{route_for("news", locale)}'})
            items.append({'@type': 'ListItem', 'position': 3, 'name': EVENT_PAGES[filename]['name'], 'item': canonical})
        elif filename == 'upvc-reinforcement':
            items.append({'@type': 'ListItem', 'position': 2, 'name': COPY[locale]['geo_hub_link'],
                          'item': f'{BASE_URL}/{route_for("product-hub", locale)}'})
            items.append({'@type': 'ListItem', 'position': 3, 'name': COPY[locale]['geo_upvc_title'],
                          'item': canonical})
        else:
            labels = {'about': 'nav-about', 'products': 'nav-products', 'news': 'nav-news',
                      'contact': 'nav-contact', 'product-hub': 'geo_hub_link'}
            label = COPY[locale][labels[filename]]
            items.append({'@type': 'ListItem', 'position': 2, 'name': label, 'item': canonical})
        graph.append({'@type': 'BreadcrumbList', '@id': f'{canonical}#breadcrumb', 'itemListElement': items})
    if filename in ('products', 'upvc-reinforcement'):
        graph.append(product_schema())
    return {'@context': 'https://schema.org', '@graph': graph}


def event_meta(filename):
    event = EVENT_PAGES[filename]
    year = datetime.fromisoformat(event['startsAt']).year
    summary = COPY['en'].get(event.get('summaryKey', ''), '')
    return {
        'title': f"{event['name']} {year} | {COMPANY['name']}",
        'description': f"{COMPANY['name']} at {event['name']}, {event['city']}. {summary}".strip(),
        'image': event.get('poster') or 'resources/Products_01.jpg',
    }


PAGE_META.update({
    'product-hub': {'title': 'Steel Profiles | Pioneer Metal',
                    'description': GEO_COPY['en']['geo_hub_intro'], 'image': 'resources/profile-study.webp'},
    'upvc-reinforcement': {'title': GEO_COPY['en']['geo_upvc_title'] + ' | Pioneer Metal',
                           'description': GEO_COPY['en']['geo_upvc_intro'], 'image': 'resources/Products_01.jpg'},
})

for filename, (page, title) in PAGES.items():
    meta = PAGE_META.get(filename) or event_meta(filename)
    title = meta['title']
    description = meta['description']
    image = absolute_url(meta['image'])
    canonical = f'{BASE_URL}/{route_for(filename)}'
    schema = page_schema(filename, title, description, canonical, image)
    schema_json = json.dumps(schema, ensure_ascii=False, separators=(',', ':'))
    header = (ROOT / 'site/header.html').read_text(encoding='utf-8')
    header = header.replace(f'data-page="{page}"', f'data-page="{page}" aria-current="page"')
    content = detail(EVENT_PAGES[filename]) if filename in EVENT_PAGES else (ROOT / f'site/pages/{filename}.html').read_text(encoding='utf-8')
    content = content.replace('{{spec_comparison}}', comparison_table(SPECS))
    for shape in ('C', 'U', 'Tube'):
        content = content.replace('{{spec_rows:' + shape + '}}', spec_rows(SPECS, shape))
    content = content.replace('{{event_news}}', '\n'.join(story(event) for event in sorted(EVENTS, key=lambda event: datetime.fromisoformat(event['startsAt']), reverse=True)))
    footer = (ROOT / 'site/footer.html').read_text(encoding='utf-8')
    hero_script = f'    <script type="module" src="hero-emblem.js?v={VERSION}"></script>' if page == 'home' else ''
    html = f'''<!doctype html>
<html lang="en" data-site-locale="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{escape(title)}</title>
    <meta name="description" content="{escape(description, quote=True)}">
    <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">
    <meta name="author" content="{escape(COMPANY['name'], quote=True)}">
    <link rel="canonical" href="{escape(canonical, quote=True)}">
    <meta property="og:type" content="website">
    <meta property="og:site_name" content="{escape(COMPANY['name'], quote=True)}">
    <meta property="og:locale" content="en_US">
    <meta property="og:title" content="{escape(title, quote=True)}">
    <meta property="og:description" content="{escape(description, quote=True)}">
    <meta property="og:url" content="{escape(canonical, quote=True)}">
    <meta property="og:image" content="{escape(image, quote=True)}">
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:title" content="{escape(title, quote=True)}">
    <meta name="twitter:description" content="{escape(description, quote=True)}">
    <meta name="twitter:image" content="{escape(image, quote=True)}">
    <meta name="theme-color" content="#f4f4f0">
    <link rel="icon" type="image/png" href="resources/Favicon.png?v={FAVICON_VERSION}">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Jost:wght@400;500;600&family=Manrope:wght@400;500&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="style.css?v={VERSION}">
    <script>try{{document.documentElement.dataset.theme=localStorage.getItem('theme')||(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light')}}catch(e){{}}</script>
    <script src="translations.js?v={VERSION}" defer></script>
    <script src="events.js?v={VERSION}" defer></script>
    <script src="main.js?v={VERSION}" defer></script>
    <script src="event-banner.js?v={VERSION}" defer></script>
{hero_script}
    <script type="application/ld+json">{schema_json}</script>
</head>
<body class="{page}" id="top">
    <a class="skip-link" data-i18n="geo_skip" href="#main">Skip to content</a>
    <aside class="event-banner" data-event-banner hidden aria-label="Exhibition announcement">
      <a href="news.html"><span class="banner-event"><strong data-banner-phase></strong><span data-banner-name></span></span><span data-banner-date></span><span class="banner-link" data-banner-link></span></a>
    </aside>
    {header}
    <main id="main">{content}</main>
    {footer}
</body>
</html>
'''
    html = re.sub(r'\{\{asset:([^}]+)\}\}', lambda m: ASSETS + m[1], html)

    # Prefer locally compressed photos, retaining the original main-branch src and fallback.
    def optimize_image(match):
        tag = match.group(0)
        local = re.search(r'data-local="resources/(?:events/)?([^"/]+\.(?:jpe?g|png))"', tag, re.I) or re.search(r'src="resources/(?:events/)?([^"/]+\.(?:jpe?g|png))"', tag, re.I)
        if not local or 'data-fallback-alt' in tag:
            return tag
        optimized = ROOT / 'resources/optimized' / (local[1] + '.webp')
        if not optimized.is_file():
            return tag
        return f'<picture class="optimized-image"><source type="image/webp" srcset="resources/optimized/{local[1]}.webp">{tag}</picture>'

    html = re.sub(r'<img\b[^>]*>', optimize_image, html)

    for key, copy in COPY['en'].items():
        pattern = r'(<[a-zA-Z][^>]*)(>\s*)' + re.escape(copy) + r'(\s*</[a-zA-Z][^>]*>)'
        def annotate(match):
            if 'data-i18n=' in match[1] or 'data-copy=' in match[1]:
                return match[0]
            return f'{match[1]} data-i18n="{key}"{match[2]}{copy}{match[3]}'
        html = re.sub(pattern, annotate, html)
        # The static, no-script page must carry the same canonical English copy.
        translated = r'(<(?P<tag>[a-z][a-z0-9]*)\b[^>]*data-i18n="' + re.escape(key) + r'"[^>]*>)[\s\S]*?(</(?P=tag)>)'
        rendered_copy = escape(copy, quote=False).replace('&lt;br&gt;', '<br>')
        if key == 'footer-company':
            rendered_copy = rendered_copy.replace('{year}', str(datetime.now().year))
        html = re.sub(translated, lambda match: match[1] + rendered_copy + match[3], html)
    for locale in LOCALES:
        localized = html
        localized_title, localized_description = title, description
        if locale != 'en':
            if filename in GEO_META[locale]:
                localized_title, localized_description = GEO_META[locale][filename]
            elif filename == 'product-hub':
                localized_title = COPY[locale]['geo_hub_title'] + ' | Pioneer Metal'
                localized_description = COPY[locale]['geo_hub_intro']
            elif filename == 'upvc-reinforcement':
                localized_title = COPY[locale]['geo_upvc_title'] + ' | Pioneer Metal'
                localized_description = COPY[locale]['geo_upvc_intro']
            else:
                event = EVENT_PAGES[filename]
                localized_title = event['name'] + ' | Pioneer Metal'
                localized_description = COPY[locale][event['summaryKey']]
            localized = translate_markup(localized, COPY[locale], datetime.now().year)
            localized = translate_attributes(localized, GEO_ATTRIBUTES, locale)
            localized = localized_event_dates(localized, EVENTS, locale)
        local_canonical = f'{BASE_URL}/{route_for(filename, locale)}'
        localized = localized.replace('<html lang="en" data-site-locale="en">',
                                      f'<html lang="{locale}" data-site-locale="{locale}"'
                                      + (' data-static-only' if filename in ('product-hub', 'upvc-reinforcement') else '') + '>')
        localized = localized.replace(f'<title>{escape(title)}</title>', f'<title>{escape(localized_title)}</title>')
        for old, new in ((description, localized_description), (title, localized_title), (canonical, local_canonical)):
            # Replace head metadata only, leaving page copy and structured data intact.
            head, rest = localized.split('</head>', 1)
            head = head.replace(f'content="{escape(old, quote=True)}"', f'content="{escape(new, quote=True)}"')
            head = head.replace(f'href="{escape(old, quote=True)}"', f'href="{escape(new, quote=True)}"')
            localized = head + '</head>' + rest
        localized = localized.replace('content="en_US"', f'content="{dict(en="en_US", es="es_ES", pt="pt_BR")[locale]}"')
        local_schema = page_schema(filename, localized_title, localized_description, local_canonical, image, locale)
        localized = re.sub(r'(<script type="application/ld\+json">).*?(</script>)',
                           lambda m: m[1] + json.dumps(local_schema, ensure_ascii=False, separators=(',', ':')) + m[2],
                           localized, count=1, flags=re.S)
        alternate_links = '\n'.join(f'    <link rel="alternate" hreflang="{lang}" href="{BASE_URL}/{route_for(filename, lang)}">'
                                    for lang in LOCALES)
        alternate_links += f'\n    <link rel="alternate" hreflang="x-default" href="{canonical}">'
        localized = localized.replace('</head>', alternate_links + '\n</head>')
        if filename in ('product-hub', 'upvc-reinforcement'):
            def static_options(match):
                return re.sub(r'<option value="(?!en"|es"|pt")[a-z]+"[^>]*>[\s\S]*?</option>', '', match[0])
            localized = re.sub(r'<select\b[^>]*id="language"[^>]*>[\s\S]*?</select>',
                               static_options, localized)
        prefix = root_prefix(filename, locale)
        locale_links = ' '.join(f'<a href="{prefix}{route_for(filename, lang) or "./"}" hreflang="{lang}" lang="{lang}"'
                                + (' aria-current="true"' if lang == locale else '') + f'>{label}</a>'
                                for lang, label in [('en', 'English'), ('es', 'Español'), ('pt', 'Português')])
        localized = relative_links(localized, filename, locale, PAGES)
        localized = localized.replace('<footer class="site-footer">',
                                      '<footer class="site-footer"><nav class="geo-languages wrap" aria-label="'
                                      + escape(COPY[locale]['geo_languages']) + '">' + locale_links + '</nav>')
        localized = re.sub(r'[ \t]+(?=\n)', '', localized)
        output = output_for(ROOT, filename, locale)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(localized, encoding='utf-8', newline='\n')
        print(f'Built {output.relative_to(ROOT)}')


def build_sitemap():
    urls = [f'{BASE_URL}/{route_for(name, locale)}' for name in PAGES for locale in LOCALES]
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for url in urls:
        lines.append(f'  <url><loc>{xml_escape(url)}</loc></url>')
    lines.append('</urlset>')
    return '\n'.join(lines) + '\n'


def build_robots():
    return f'''# Hebei Pioneer Metal Products Factory
# Allow search engines and AI answer engines to crawl and cite this site.
User-agent: *
Allow: /

# Search and citation crawlers
User-agent: OAI-SearchBot
Allow: /
User-agent: ChatGPT-User
Allow: /
User-agent: GPTBot
Allow: /
User-agent: Googlebot
Allow: /
User-agent: Google-Extended
Allow: /
User-agent: Bingbot
Allow: /
User-agent: PerplexityBot
Allow: /
User-agent: ClaudeBot
Allow: /
User-agent: CCBot
Allow: /

Sitemap: {BASE_URL}/sitemap.xml
'''


def build_llms_txt():
    return f'''# {COMPANY['name']}

> Chinese manufacturer of cold-rolled steel sections, including reinforcement steel for uPVC windows and doors (uPVC window reinforcement steel). Legal entity: {COMPANY['legal_name']} ({COMPANY['chinese_name']}).

## Company facts

- Trade name: {COMPANY['name']}
- Also known as: Pioneer Metal Products Factory; {COMPANY['short_name']}
- Legal name (English): {COMPANY['legal_name']}
- Legal name (Chinese): {COMPANY['chinese_name']}
- Location: {COMPANY['address']}
- Founded: {COMPANY['founded']}
- Website: {BASE_URL}/
- Email: {COMPANY['email']}
- Phone / WhatsApp: {COMPANY['phone_display']}
- Instagram: {COMPANY['instagram']}

## Products

- Main product: reinforcement steel for uPVC windows and doors, also called uPVC window reinforcement steel
- Profile shapes: C, U and tube
- Thickness: 0.7–2.0 mm
- Material grades: DX51D, Q235, Q195
- Standard: EN 10346
- Also supplied: drywall and ceiling sections; custom fabrication to drawing

## Key pages

- [Products]({BASE_URL}/products.html)
- [Steel reinforcement]({BASE_URL}/products.html#reinforcement)
- [About the factory]({BASE_URL}/about.html)
- [News and exhibitions]({BASE_URL}/news.html)
- [Contact]({BASE_URL}/contact.html)
'''


(ROOT / 'sitemap.xml').write_text(build_sitemap(), encoding='utf-8', newline='\n')
(ROOT / 'robots.txt').write_text(build_robots(), encoding='utf-8', newline='\n')
(ROOT / 'llms.txt').write_text(build_llms_txt(), encoding='utf-8', newline='\n')
print('Built sitemap.xml, robots.txt, llms.txt')
