# Plan: the site

Backfilled on 13 December 2026. `site/build.py` turns the repository's Markdown into static pages with the `markdown` package (pinned in CI), adds each page's description and structured data, and writes redirects for moved pages (`MOVED`). `.github/workflows/pages.yml` publishes `_site` with GitHub Pages.

The Standards page's picture (SI-06) is a hand-written SVG, `site/standards.svg`, copied into the site as an asset. It carries its own light and dark colours, since an image does not read the page's style sheet, and `STANDARDS.md` holds its alt text and the same content in words.

The current release and the list of releases (SI-07, SI-08) are read at build time, so they cannot fall behind: the version from `SPECIFICATION.md`'s front matter, the validator's version from `pyproject.toml`, and the entries of `CHANGELOG.md`, each of which opens with an `**In short:**` line. `site/index.md` marks where they go with the comments `<!-- release -->` and `<!-- releases -->`, and writes the validator's version in its install line as `{{validator}}`.
