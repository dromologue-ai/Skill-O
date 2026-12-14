# Plan: the site

Backfilled on 13 December 2026. `site/build.py` turns the repository's Markdown into static pages with the `markdown` package (pinned in CI), adds each page's description and structured data, and writes redirects for moved pages (`MOVED`). `.github/workflows/pages.yml` publishes `_site` with GitHub Pages.

The Standards page's picture (SI-06) is a hand-written SVG, `site/standards.svg`, copied into the site as an asset. It carries its own light and dark colours, since an image does not read the page's style sheet, and `STANDARDS.md` holds its alt text and the same content in words.
