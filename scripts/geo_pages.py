"""Routes, localized output, and catalogue tables for the static site."""
from html import escape, unescape
from datetime import datetime
from pathlib import PurePosixPath
import re
from urllib.parse import urlsplit, urlunsplit

LOCALES = ("en", "es", "pt")
ROUTES = {
    "index": "",
    "product-hub": "products/",
    "upvc-reinforcement": "products/upvc-steel-reinforcement/",
}


def route_for(name, locale="en"):
    route = ROUTES.get(name, name + ".html")
    return ("" if locale == "en" else locale + "/") + route


def output_for(root, name, locale):
    route = route_for(name, locale)
    return root / (route + "index.html" if not route or route.endswith("/") else route)


def translate_markup(html, copy, year):
    for key, value in copy.items():
        pattern = (r'(<(?P<tag>[a-z][a-z0-9]*)\b[^>]*data-i18n="'
                   + re.escape(key) + r'"[^>]*>)[\s\S]*?(</(?P=tag)>)')
        value = escape(value, quote=False).replace("&lt;br&gt;", "<br>")
        if key == "footer-company":
            value = value.replace("{year}", str(year))
        html = re.sub(pattern, lambda match: match[1] + value + match[3], html)
    return html


def translate_attributes(html, translations, locale):
    def replace(match):
        value = unescape(match[2])
        translated = translations.get(value, {}).get(locale, value)
        return f'{match[1]}="{escape(translated, quote=True)}"'

    return re.sub(r'(?<![\w-])(alt|aria-label|title|data-fallback-alt)="([^"]*)"', replace, html)


def localized_event_dates(html, events, locale):
    months = {
        "es": ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
               "agosto", "septiembre", "octubre", "noviembre", "diciembre"),
        "pt": ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
               "agosto", "setembro", "outubro", "novembro", "dezembro"),
    }[locale]
    by_id = {event["id"]: event for event in events}

    def replace(match):
        event = by_id[match[2]]
        start, end = (datetime.fromisoformat(event[key]) for key in ("startsAt", "endsAt"))
        first = f"{start.day} de {months[start.month - 1]}"
        last = f"{end.day} de {months[end.month - 1]} de {end.year}"
        label = f"{start.day}–{last}" if (start.month, start.year) == (end.month, end.year) else f"{first} de {start.year} – {last}"
        return match[1] + label + "</time>"

    return re.sub(r'(<time\b[^>]*data-event-dates="([^"]+)"[^>]*>)[\s\S]*?</time>', replace, html)


def root_prefix(name, locale):
    route = route_for(name, locale)
    depth = len(PurePosixPath(route).parts) if route.endswith("/") else len(PurePosixPath(route).parts) - 1
    return "../" * max(depth, 0)


def relative_links(html, name, locale, page_names):
    """Resolve source paths from the repository root in each generated directory."""
    prefix = root_prefix(name, locale)
    targets = {route_for(page): route_for(page, locale) for page in page_names}
    targets["index.html"] = route_for("index", locale)

    def rewrite(match):
        attr, value = match[1], match[2]
        parts = urlsplit(value)
        if parts.scheme or parts.netloc or not parts.path or parts.path.startswith("/"):
            return match[0]
        path = (targets.get(parts.path, parts.path) if attr == "href" else parts.path) or "./"
        return f'{attr}="{urlunsplit(("", "", prefix + path, parts.query, parts.fragment))}"'

    return re.sub(r'(?<![\w-])(href|src|srcset|data-local)="([^"]*)"', rewrite, html)


def spec_rows(specs, shape):
    values = {**specs[shape], **specs["common"]}
    return "\n".join(
        f'<tr><th scope="row" data-i18n="{key}"></th><td>{escape(value)}</td></tr>'
        for key, value in values.items()
    )


def comparison_table(specs):
    rows = []
    for key in ("width", "height", "return", "thickness", "grades", "standard"):
        cells = []
        for shape in ("C", "U", "Tube"):
            value = specs[shape].get(key, specs["common"].get(key))
            cells.append(f"<td>{escape(value)}</td>" if value else
                         '<td data-i18n="geo_not_applicable">Not listed</td>')
        rows.append(f'<tr><th scope="row" data-i18n="{key}"></th>{"".join(cells)}</tr>')
    desktop = ('<table><thead><tr><th scope="col" data-i18n="geo_shape">Section</th>'
               '<th scope="col">C</th><th scope="col">U</th>'
               '<th scope="col" data-i18n="geo_tube">Tube</th></tr></thead><tbody>'
               + "\n".join(rows) + "</tbody></table>")
    mobile = []
    for shape in ("C", "U", "Tube"):
        heading = '<h3 data-i18n="geo_tube">Tube</h3>' if shape == "Tube" else f"<h3>{shape}</h3>"
        mobile.append(f"<section>{heading}<table><tbody>{spec_rows(specs, shape)}</tbody></table></section>")
    return f'<div class="geo-desktop-specs">{desktop}</div><div class="geo-mobile-specs">{"".join(mobile)}</div>'
