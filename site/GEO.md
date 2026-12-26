# Search and AI discovery

## Published content

The static build keeps `products.html` and its existing anchors available. The catalogue is at `/products.html` and the reinforcement detail page is at `/upvc-steel-reinforcement.html`. C, U, and tube ranges share one page because the catalogue does not support separate, substantial descriptions for each shape.

Edit `site/reinforcement.json` for catalogue ranges. Both pages share `site/partials/regular-sections.html` for the section selector and diagrams. The catalogue, detail page, and product JSON-LD use these values. Check changes against page 3 of `resources/Pioneer_2025_ReinforcementSteel.pdf` and obtain factory approval before publishing new claims. Confirm combinations of dimensions, grade, and standard for each order.

## Build and languages

Run the following commands from the repository root.

```sh
python3 scripts/build_site.py
python3 -m unittest discover -s tests
```

The build generates English, Spanish (`/es/`), and Portuguese (`/pt/`) pages with self-canonicals, reciprocal language links, and sitemap entries. Edit page fragments in `site/pages/`, existing translations in `site/strings.json`, and new search copy in `site/geo-strings.json`. Search metadata and accessibility translations live in `site/geo-meta.json` and `site/geo-attributes.json`. Commit the generated HTML, JavaScript, and crawler files with their sources.

Spanish and Portuguese copy starts from the existing translations and new draft text. Ask a native speaker or sales to review technical terms and metadata before release. The other seven languages remain available through the existing JavaScript switcher on legacy pages. The reinforcement detail page offers the three static languages only.

## Inquiry events

The quotation links dispatch `site:inquiry` with `action: "click"` and a product context. The contact form dispatches `action: "email-draft"` when it opens the visitor's email app. Neither event confirms delivery. No analytics provider receives these events by default. If an approved analytics integration is added, avoid collecting names, email addresses, message text, or drawings.

## Release checks

- Review the company name, address, founding date, product ranges, and standard with sales. Existing identity and capacity claims still need confirmation.
- Review translations and test the catalogue, legacy anchors, mobile navigation, theme, and email draft handoff.
- After an approved deployment, check HTTPS status, content types, canonicals, language links, sitemap, and a nonexistent URL on the production host.
- Verify ownership in Google Search Console and Bing Webmaster Tools, submit the sitemap, and inspect the homepage and product URL. Record the date and any indexing issues.
- Keep search and AI observations separate from qualified inquiries. Indexing and recommendations are outside the site's control.

On 2026-12-26, the public homepage, `robots.txt`, `sitemap.xml`, `products.html`, `about.html`, and `contact.html` returned HTTP 200. A nonexistent path returned 404. The new routes have not been deployed. Console ownership, indexing, and analytics were not checked.

For a rollback, revert the affected commits in reverse order with `git revert <commit>`. Review the generated files and run the build and tests again before an approved deployment.

The existing `robots.txt` allows search crawlers and GPTBot. Ask the business to decide its training-crawler policy before changing it. Google describes its [generative search guidance](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide) and [language annotations](https://developers.google.com/search/docs/specialty/international/localized-versions) in Search Central.

## Measure discovery

The question bank in `site/geo/queries.csv` contains 36 unbranded discovery prompts and nine separate branded accuracy prompts in English, Spanish, and Portuguese. Sales should review the wording before a benchmark. Keep each bank version unchanged once used. Add a new version when prompts change.

Use the same prompts, location, platform, model, and search mode for each comparison. Run the prompts marked `weekly=yes` weekly and the full bank monthly. Start fresh sessions. Record the exact query ID, bank version, timestamp with UTC offset, and result in a private copy of `site/geo/runs.example.csv`. Record failed attempts with blank result fields. Keep citations and competitor names as evidence. Use spaces between citation URLs.

Mark `mentioned` when the response names Pioneer. Mark `shortlisted` only when it recommends Pioneer as an eligible supplier. Mark `cited` when it links to the official domain. Assess `accurate` against the sales-approved fact sheet, using `unknown` when evidence is insufficient. Leave accuracy blank when the response does not mention Pioneer.

Keep a separate private copy of `site/geo/inquiries.example.csv`. Use a nonpersonal reference for each distinct inquiry. Record `source=ai` only when the buyer reports AI discovery. Use `unknown` when the source is unclear. Sales decides whether an inquiry is qualified. Do not put names, addresses, messages, or drawings in these files or commit real records to this public repository.

Generate a report with your private files.

```sh
python3 scripts/geo_report.py --period week --runs /path/to/private/runs.csv --inquiries /path/to/private/inquiries.csv
```

The report groups results by UTC week or month, bank version, platform, model, search mode, location, language, and prompt kind. Use `--period month` for monthly reports, which is the default. Weeks start on Monday. Record inquiry dates in UTC. Discovery rates use valid responses as the denominator. Accuracy uses mentions and displays N/A when any mention remains unassessed. Failed attempts and unknown-source inquiries are counted separately. Branded prompts appear in a separate group. Compare repeated runs with the same settings and report sample sizes. No benchmark or inquiry results have been collected here.

## Editorial queue

Sales and factory staff should approve the evidence before any article is published. Start with these topics.

- Compare C, U, and tube reinforcement using catalogue drawings and dimensions.
- Explain what drawings and quantities buyers should provide for a quotation.
- Explain material grades and standards using approved specifications.
- Describe packing options after the factory confirms the available methods.
- Describe inspection and delivery information after sales confirms the process.

Record the source, source date, approver, approval date, and target URL for each article in the team's private publishing queue.
