import json
import re
import unittest
from functools import lru_cache
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
HOST = "https://pioneer-metal.github.io"
ROUTES = ("", "about.html", "products.html", "news.html", "contact.html",
          "upvc-steel-reinforcement.html")
LOCALES = ("en", "es", "pt")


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

    def test_product_page_has_product_and_breadcrumb_data(self):
        for locale in LOCALES:
            page = page_at(file_for(route_path("upvc-steel-reinforcement.html", locale)))
            types = {node["@type"] for node in page.schemas[0]["@graph"]}
            self.assertTrue({"Product", "BreadcrumbList", "Organization"} <= types)
            self.assertGreaterEqual(len(page.attrs("table")), 1)
            self.assertEqual(page.selects["language"], list(LOCALES))
            self.assertEqual(page.selects["theme-select"], ["system", "light", "dark"])

    def test_reinforcement_belongs_to_catalogue(self):
        for locale in LOCALES:
            catalogue_path = file_for(route_path("products.html", locale))
            detail_path = file_for(route_path("upvc-steel-reinforcement.html", locale))
            catalogue, detail = page_at(catalogue_path), page_at(detail_path)
            graph = catalogue.schemas[0]["@graph"]
            self.assertTrue(any(node["@type"] == "CollectionPage" for node in graph))
            items = next(node for node in graph if node["@type"] == "ItemList")["itemListElement"]
            self.assertEqual(items[0]["url"], HOST + "/" + route_path("upvc-steel-reinforcement.html", locale))
            self.assertEqual(len(items), 3)
            self.assertTrue(any((catalogue_path.parent / a.get("href", "")).resolve() == detail_path
                                for a in catalogue.attrs("a")))
            self.assertTrue(any((detail_path.parent / a.get("href", "")).resolve() == catalogue_path
                                and a.get("data-i18n") == "nav-products"
                                for a in detail.attrs("a")))
            breadcrumb = next(node for node in detail.schemas[0]["@graph"]
                              if node["@type"] == "BreadcrumbList")
            self.assertEqual(breadcrumb["itemListElement"][1]["item"],
                             HOST + "/" + route_path("products.html", locale))
            for page in (catalogue, detail):
                models = {a.get("id") for _, a in page.tags
                          if "section-model" in a.get("class", "").split()}
                self.assertEqual(models, {"section-c", "section-u", "section-tube"})
                self.assertTrue(any("data-reveal" in a for a in page.attrs("figure")))

    def test_local_links_and_fragments_resolve(self):
        paths = [file_for(route_path(route, locale)) for route in ROUTES for locale in LOCALES]
        paths.extend(ROOT.glob("event-*.html"))
        paths.extend((ROOT / "es").glob("event-*.html"))
        paths.extend((ROOT / "pt").glob("event-*.html"))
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

    def test_generated_tables_have_visible_labels(self):
        for locale in LOCALES:
            path = file_for(route_path("upvc-steel-reinforcement.html", locale))
            self.assertIsNone(re.search(r'<th[^>]*>\s*</th>', path.read_text(encoding="utf-8")))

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
