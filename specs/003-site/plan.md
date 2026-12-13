# Plan: the site

Backfilled on 13 December 2026. `site/build.py` turns the repository's Markdown into static pages with the `markdown` package (pinned in CI), adds each page's description and structured data, and writes redirects for moved pages (`MOVED`). `.github/workflows/pages.yml` publishes `_site` with GitHub Pages.
