import json
import re
import unittest
from functools import lru_cache
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
HOST = "https://pioneer-metal.github.io"
EVENTS = json.loads((ROOT / "site/events.json").read_text(encoding="utf-8"))
ROUTES = ("", "about.html", "products.html", "news.html", "contact.html",
          *(f"event-{event['id']}.html" for event in EVENTS))
LOCALES = tuple(json.loads((ROOT / "site/strings.json").read_text(encoding="utf-8")))


def route_path(route, locale):
    return ("" if locale == "en" else locale + "/") + route


def file_for(path):
    return ROOT / (path + "index.html" if not path or path.endswith("/") else path)


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.tags = []
        self.schemas = []
        self.in_schema = False
        self.selects = {}
        self.select = None
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append((tag, attrs))
        if tag == "select":
            self.select = attrs.get("id") or attrs.get("class")
            self.selects[self.select] = []
        if tag == "option" and self.select:
            self.selects[self.select].append(attrs.get("value"))
        if tag == "script" and attrs.get("type") == "application/ld+json":
            self.in_schema = True

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_schema = False
        if tag == "select":
            self.select = None

    def handle_data(self, data):
        if self.in_schema:
            self.schemas.append(json.loads(data))

    def attrs(self, tag):
        return [attrs for name, attrs in self.tags if name == tag]


@lru_cache(maxsize=None)
def page_at(path):
    return Page(path)


class GeoPagesTest(unittest.TestCase):
    def test_custom_inquiry_opens_local_contact_form(self):
        for locale in LOCALES:
            products = page_at(file_for(route_path("products.html", locale)))
            inquiry = next(a for a in products.attrs("a") if a.get("data-i18n") == "btn-inquiry")
            destination = urlsplit(inquiry["href"])
            self.assertTrue(destination.path.endswith("contact.html"))
            self.assertEqual(parse_qs(destination.query), {"product": ["Custom Fabrication"]})
            self.assertNotIn("target", inquiry)
            contact = page_at(file_for(route_path("contact.html", locale)))
            self.assertTrue(any(a.get("data-i18n") == "geo_whatsapp" and a.get("href", "").startswith("https://wa.me/")
                                for a in contact.attrs("a")))

    def test_contact_calls_have_context_for_inquiry_click_events(self):
        for route in ROUTES:
            for locale in LOCALES:
                page = page_at(file_for(route_path(route, locale)))
                for attrs in page.attrs("a"):
                    if "contact.html" not in attrs.get("href", "") or attrs.get("data-page") == "contact":
                        continue
                    self.assertTrue(attrs.get("data-inquiry"), (route, locale, attrs))

    def test_localization_sources_cover_every_language(self):
        def load(name):
            return json.loads((ROOT / "site" / name).read_text(encoding="utf-8"))

        strings = load("strings.json")
        extra = load("geo-additional.json")
        geo_copy = load("geo-strings.json")
        meta = {**load("geo-meta.json"), **{lang: data["meta"] for lang, data in extra.items()}}
        attributes = load("geo-attributes.json")
        required = set(strings["en"]) | set(geo_copy["en"])
        for locale in LOCALES:
            copy = {**strings[locale], **geo_copy.get(locale, {}), **extra.get(locale, {}).get("copy", {})}
            self.assertTrue(required <= set(copy), (locale, required - set(copy)))
            if locale != "en":
                self.assertTrue({"index", "about", "products", "news", "contact"} <= set(meta[locale]))
                self.assertTrue(all(locale in values for values in attributes.values()), locale)

    def test_header_languages_have_static_routes_without_footer_switcher(self):
        for route in ROUTES:
            for locale in LOCALES:
                page = page_at(file_for(route_path(route, locale)))
                self.assertEqual(page.selects["language"], list(LOCALES))
                self.assertFalse(any("geo-languages" in a.get("class", "").split() for a in page.attrs("nav")))
                self.assertEqual(page.attrs("html")[0]["dir"], "rtl" if locale == "ar" else "ltr")
                selected = [a["value"] for a in page.attrs("option") if "selected" in a and "value" in a]
                self.assertIn(locale, selected)

    def test_localized_routes_are_reciprocal_and_self_canonical(self):
        for route in ROUTES:
            for locale in LOCALES:
                with self.subTest(route=route, locale=locale):
                    path = route_path(route, locale)
                    page = page_at(file_for(path))
                    self.assertEqual(page.attrs("html")[0]["lang"], locale)
                    links = page.attrs("link")
                    canonical = [a["href"] for a in links if a.get("rel") == "canonical"]
                    self.assertEqual(canonical, [HOST + "/" + path])
                    alternates = {a["hreflang"]: a["href"] for a in links
                                  if a.get("rel") == "alternate" and "hreflang" in a}
                    self.assertEqual(alternates, {
                        **{lang: HOST + "/" + route_path(route, lang) for lang in LOCALES},
                        "x-default": HOST + "/" + route,
                    })
                    self.assertEqual(len(page.attrs("h1")), 1)
                    self.assertEqual(len(page.schemas), 1)
                    graph = page.schemas[0]["@graph"]
                    self.assertTrue(any(node.get("inLanguage") == locale and node.get("url") == canonical[0]
                                        for node in graph))

    def test_catalogue_publishes_reinforcement_information(self):
        specs = json.loads((ROOT / "site/reinforcement.json").read_text(encoding="utf-8"))
        for locale in LOCALES:
            path = file_for(route_path("products.html", locale))
            page = page_at(path)
            html = path.read_text(encoding="utf-8")
            graph = page.schemas[0]["@graph"]
            types = {node["@type"] for node in graph}
            self.assertTrue({"CollectionPage", "Product", "ItemList", "BreadcrumbList"} <= types)
            items = next(node for node in graph if node["@type"] == "ItemList")["itemListElement"]
            catalogue_url = HOST + "/" + route_path("products.html", locale)
            self.assertEqual([item["url"] for item in items],
                             [catalogue_url + "#" + anchor for anchor in ("reinforcement", "drywall", "custom")])
            for values in specs.values():
                for value in values.values():
                    self.assertIn(value, html)
            self.assertIn('data-i18n="geo_order_intro"', html)
            self.assertEqual({a.get("id") for _, a in page.tags if "section-model" in a.get("class", "").split()},
                             {"section-c", "section-u", "section-tube"})
            self.assertTrue(any(a.get("href") == "#reinforcement" for a in page.attrs("a")))
            self.assertIsNone(re.search(r'<th[^>]*>\s*</th>', html))
            home = page_at(file_for(route_path("", locale)))
            self.assertTrue(any(a.get("data-profile-destination") is not None
                                and urlsplit(a.get("href", "")).fragment == "reinforcement"
                                for a in home.attrs("a")))

    def test_retired_reinforcement_pages_are_not_published(self):
        for locale in LOCALES:
            self.assertFalse(file_for(route_path("upvc-steel-reinforcement.html", locale)).exists())
        self.assertNotIn("upvc-steel-reinforcement.html", (ROOT / "sitemap.xml").read_text(encoding="utf-8"))

    def test_local_links_and_fragments_resolve(self):
        paths = [file_for(route_path(route, locale)) for route in ROUTES for locale in LOCALES]
        for path in paths:
            page = page_at(path)
            for tag, attrs in page.tags:
                for key in ("href", "src", "srcset", "data-local"):
                    value = attrs.get(key)
                    if not value:
                        continue
                    url = urlsplit(value)
                    if url.scheme or url.netloc:
                        continue
                    target = (path.parent / unquote(url.path)).resolve() if url.path else path
                    if target.is_dir():
                        target = target / "index.html"
                    with self.subTest(path=path.relative_to(ROOT), tag=tag, value=value):
                        self.assertTrue(target.is_file(), target)
                        if url.fragment and target.suffix == ".html":
                            ids = {item.get("id") for _, item in page_at(target).tags}
                            self.assertIn(unquote(url.fragment), ids)

    def test_home_heading_names_the_product_category(self):
        for locale in LOCALES:
            html = file_for(route_path("", locale)).read_text(encoding="utf-8")
            self.assertRegex(html, r'<h1 class="monument">[\s\S]*?data-i18n="hero_category"[\s\S]*?</h1>')

    def test_sitemap_lists_every_localized_route(self):
        from xml.etree import ElementTree
        sitemap = ElementTree.parse(ROOT / "sitemap.xml")
        urls = {node.text for node in sitemap.findall(".//{*}loc")}
        for route in ROUTES:
            for locale in LOCALES:
                self.assertIn(HOST + "/" + route_path(route, locale), urls)


if __name__ == "__main__":
    unittest.main()
