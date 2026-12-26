# Search and AI discovery

## Published content

The static build keeps `products.html` and its existing anchors available. The catalogue hub is at `/products/` and the main reinforcement page is at `/products/upvc-steel-reinforcement/`. C, U, and tube ranges share one page because the catalogue does not support separate, substantial descriptions for each shape.

Edit `site/reinforcement.json` for catalogue ranges. The legacy product page, comparison table, and product JSON-LD use these values. Check changes against page 3 of `resources/Pioneer_2025_ReinforcementSteel.pdf` and obtain factory approval before publishing new claims. Confirm combinations of dimensions, grade, and standard for each order.

## Build and languages

Run the following commands from the repository root.

```sh
python3 scripts/build_site.py
python3 -m unittest discover -s tests
```

The build generates English, Spanish (`/es/`), and Portuguese (`/pt/`) pages with self-canonicals, reciprocal language links, and sitemap entries. Edit page fragments in `site/pages/`, existing translations in `site/strings.json`, and new search copy in `site/geo-strings.json`. Search metadata and accessibility translations live in `site/geo-meta.json` and `site/geo-attributes.json`. Commit the generated HTML, JavaScript, and crawler files with their sources.

Spanish and Portuguese copy starts from the existing translations and new draft text. Ask a native speaker or sales to review technical terms and metadata before release. The other seven languages remain available through the existing JavaScript switcher on legacy pages. The new catalogue pages offer the three static languages only.

## Inquiry events

The quotation links dispatch `site:inquiry` with `action: "click"` and a product context. The contact form dispatches `action: "email-draft"` when it opens the visitor's email app. Neither event confirms delivery. No analytics provider receives these events by default. If an approved analytics integration is added, avoid collecting names, email addresses, message text, or drawings.

## Release checks

- Review the company name, address, founding date, product ranges, and standard with sales. Existing identity and capacity claims still need confirmation.
- Review translations and test the catalogue, legacy anchors, mobile navigation, theme, and email draft handoff.
- After an approved deployment, check HTTPS status, content types, canonicals, language links, sitemap, and a nonexistent URL on the production host.
- Verify ownership in Google Search Console and Bing Webmaster Tools, submit the sitemap, and inspect the homepage and product URL. Record the date and any indexing issues.
- Keep search and AI observations separate from qualified inquiries. Indexing and recommendations are outside the site's control.

On 2026-12-26, the public homepage, `robots.txt`, `sitemap.xml`, `products.html`, `about.html`, and `contact.html` returned HTTP 200. A nonexistent path returned 404. The new routes have not been deployed. Console ownership, indexing, and analytics were not checked.

The existing `robots.txt` allows search crawlers and GPTBot. Ask the business to decide its training-crawler policy before changing it. Google describes its [generative search guidance](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide) and [language annotations](https://developers.google.com/search/docs/specialty/international/localized-versions) in Search Central.
