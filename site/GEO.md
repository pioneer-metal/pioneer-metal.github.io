# Search and AI discovery

## Published content

The catalogue is at `/products.html`. Steel reinforcement, drywall and ceiling, and custom fabrication use the `#reinforcement`, `#drywall`, and `#custom` anchors. The reinforcement section includes C, U, and tube ranges, diagrams, and quotation guidance.

Edit `site/reinforcement.json` for catalogue ranges. The product tables and JSON-LD use these values. Check changes against page 3 of `resources/Pioneer_2025_ReinforcementSteel.pdf` and obtain factory approval before publishing new claims. Confirm combinations of dimensions, grade, and standard for each order.

## Build and languages

Run the following commands from the repository root.

```sh
python3 scripts/build_site.py
python3 -m unittest discover -s tests
```

The build generates English at the root and localized pages under `/es/`, `/pt/`, `/ru/`, `/ja/`, `/ko/`, `/ar/`, `/fr/`, `/sq/`, and `/sr/`. Each page has a self-canonical, reciprocal language links, and a sitemap entry. The header selector opens the corresponding page and preserves its query and fragment. Edit page fragments in `site/pages/` and existing translations in `site/strings.json`. Search copy and metadata live in `site/geo-strings.json`, `site/geo-meta.json`, and `site/geo-additional.json`. Accessibility translations live in `site/geo-attributes.json`. Commit generated files with their sources.

Localized copy includes existing translations and new draft text. Ask native speakers or sales to review technical terms and metadata before release. Arabic pages use right-to-left text direction. The language options in `site/header.html`, `site/strings.json`, and `scripts/geo_pages.py` must stay in sync.

## Inquiry events

The quotation links dispatch `site:inquiry` with `action: "click"` and a product context. The contact form dispatches `action: "email-draft"` when it opens the visitor's email app. Neither event confirms delivery. No analytics provider receives these events by default. If an approved analytics integration is added, avoid collecting names, email addresses, message text, or drawings.

## Release checks

- Review the company name, address, founding date, product ranges, and standard with sales. Existing identity and capacity claims still need confirmation.
- Review translations and test the catalogue, legacy anchors, mobile navigation, theme, and email draft handoff.
- After an approved deployment, check HTTPS status, content types, canonicals, language links, sitemap, and a nonexistent URL on the production host.
- Verify ownership in Google Search Console and Bing Webmaster Tools, submit the sitemap, and inspect the homepage and product URL. Record the date and any indexing issues.
- Keep search and AI observations separate from qualified inquiries. Indexing and recommendations are outside the site's control.

On 2026-12-26, the public homepage, `robots.txt`, `sitemap.xml`, `products.html`, `about.html`, and `contact.html` returned HTTP 200. A nonexistent path returned 404. These observations predate the catalogue consolidation. Console ownership, indexing, and analytics were not checked.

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
