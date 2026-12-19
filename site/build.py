"""Build the static site for https://skill-ontology.ai from the Markdown in this repository.

The specification has one source, SPECIFICATION.md at the top of the repository;
the site renders it and never holds a copy of its own.

    python site/build.py --out _site
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import zipfile
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
DOMAIN = "skill-ontology.ai"
BASE = f"https://{DOMAIN}"
REPO = "https://github.com/dromologue-ai/Skill-O"

KEYWORDS = ("Skill-O, Agent Skills, agent skills ontology, Claude skills, AI agent skills, AIP, "
            "Agent Instruction Protocol, ontology, OWL, SHACL, SKOS, RDF, Turtle, knowledge graph, "
            "semantic web, linked data, open standard, specification")
# Search engines read this on the home page: the specification as a creative work, with its licence and code.
STRUCTURED = """<script type="application/ld+json">
{"@context": "https://schema.org", "@type": "CreativeWork", "name": "Skill-O",
 "alternateName": "Skill Ontology",
 "description": "An open standard for carrying an ontology (OWL terms and SHACL shapes in Turtle) inside an Agent Skills skill or an AIP procedure, so that skills can share records and an app can check them.",
 "url": "https://skill-ontology.ai", "license": "https://creativecommons.org/licenses/by/4.0/",
 "keywords": "Agent Skills, Claude skills, AIP, ontology, OWL, SHACL, SKOS, RDF, Turtle, knowledge graph",
 "isBasedOn": "https://agentskills.io", "codeRepository": "https://github.com/dromologue-ai/Skill-O",
 "creator": {"@type": "Organization", "name": "Dromologue", "url": "https://dromologue.ai"}}
</script>"""

# (source, output folder, label in the menu)
PAGES = [
    (SITE / "index.md", "", "Overview"),
    (ROOT / "SPECIFICATION.md", "specification", "Specification"),
    (SITE / "worked-example.md", "worked-example", "Worked example"),
    (SITE / "examples.md", "examples", "Examples"),
    (SITE / "check.md", "check", "Check a skill"),
    (ROOT / "STANDARDS.md", "standards", "Standards"),
    (ROOT / "CONTRIBUTING.md", "contribute", "Contribute"),
]
# Skills a reader can download, each packed as /skills/NAME.zip with the specification beside it (spec 005 CS-02).
SKILLS = ROOT / "skills"
# A fixed date for every file in a zip, so the same sources always give the same bytes (spec 005 CS-03).
ZIP_DATE = (1980, 1, 1, 0, 0, 0)
# Each changelog entry opens with this line, which the overview shows as the entry's summary (spec 003 SI-07, SI-08).
SUMMARY = "**In short:**"
# Old address: new address. A page that moves is listed here, so links to the old one still work.
MOVED = {"formats": "standards", "viewer": "worked-example"}


def front_matter(text: str) -> tuple[dict, str]:
    meta: dict[str, str] = {}
    if text.startswith("---\n"):
        head, _, text = text[4:].partition("\n---\n")
        for line in head.splitlines():
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip().strip('"')
    return meta, text


def inline(text: str) -> str:
    """Markdown for one line of prose, as HTML without its paragraph."""
    body = markdown.markdown(text)
    return body.removeprefix("<p>").removesuffix("</p>")


def releases() -> list[dict]:
    """Every entry of CHANGELOG.md, newest first: its version or "Site", date, summary and anchor on GitHub.

    The build fails on an entry with no summary line, so the overview never lists a release without saying what it changed.
    """
    entries = []
    for block in re.split(r"^## ", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), flags=re.M)[1:]:
        heading, _, rest = block.partition("\n")
        name, _, date = heading.rpartition(", ")
        first = rest.strip().split("\n\n", 1)[0]
        if not name or not first.startswith(SUMMARY):
            raise SystemExit(f"CHANGELOG.md: the entry '{heading}' must open with a line that starts {SUMMARY}")
        summary = first.removeprefix(SUMMARY).strip()
        anchor = re.sub(r"[^a-z0-9 -]", "", heading.lower()).replace(" ", "-")
        entries.append({"name": name, "date": date, "summary": summary[:1].upper() + summary[1:], "anchor": anchor})
    return entries


def current() -> dict:
    """The released specification and validator: the version SPECIFICATION.md states, its changelog entry and the package version."""
    meta, _ = front_matter((ROOT / "SPECIFICATION.md").read_text(encoding="utf-8"))
    version = meta["version"]
    entry = next((e for e in releases() if e["name"] == version), None)
    if entry is None:
        raise SystemExit(f"CHANGELOG.md has no entry for version {version}, which SPECIFICATION.md states")
    validator = re.search(r'^version = "([^"]+)"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"), re.M).group(1)
    return {**entry, "version": version, "validator": validator}


def release_panel(now: dict) -> str:
    """The current release, at the top of the overview."""
    return f"""<section class="release" id="release" aria-labelledby="release-title">
<h2 id="release-title">Current release: Skill-O {html.escape(now["version"])}</h2>
<p class="when">Released {html.escape(now["date"])}. Reference validator {html.escape(now["validator"])} on <a rel="noopener" href="https://pypi.org/project/skill-o/{html.escape(now["validator"])}/">PyPI</a>.</p>
<p>{inline(now["summary"])}</p>
<pre><code>pip install skill-o=={html.escape(now["validator"])}</code></pre>
<p><a href="/specification/">Read the specification</a> · <a href="#releases">What changed in each version</a></p>
</section>"""


def label(name: str) -> str:
    """How the overview names a changelog entry: "Version 1.2" for a version, "Site update" for a change to the site."""
    return f"Version {html.escape(name)}" if name[:1].isdigit() else f"{html.escape(name)} update"


def release_list(entries: list[dict]) -> str:
    """Every release, newest first, with a summary of its changes."""
    items = "".join(
        f'<li><a rel="noopener" href="{REPO}/blob/main/CHANGELOG.md#{e["anchor"]}"><strong>'
        f'{label(e["name"])}</strong></a>, '
        f'{html.escape(e["date"])}. {inline(e["summary"])}</li>'
        for e in entries)
    return f'<ul class="releases">{items}</ul>'


def render(text: str) -> str:
    md = markdown.Markdown(extensions=["tables", "fenced_code", "toc", "sane_lists"],
                           extension_configs={"toc": {"permalink": "#", "permalink_title": "Link to this section"}})
    body = md.convert(text)
    # Links between pages are written as site paths; links to repository files go to GitHub.
    body = re.sub(r'href="(CHANGELOG\.md|LICENSE[^"]*|SPECIFICATION\.md)"', lambda m: f'href="{REPO}/blob/main/{m.group(1)}"', body)
    body = body.replace('href="STANDARDS.md"', 'href="/standards/"')
    body = body.replace('<a href="http', '<a rel="noopener" href="http')
    return body


def page(title: str, description: str, path: str, body: str, version: str) -> str:
    current = ' aria-current="page"'
    nav = "".join(
        f'<li><a href="/{folder + "/" if folder else ""}"{current if folder == path else ""}>{label}</a></li>'
        for _, folder, label in PAGES
    )
    full_title = title if title == "Skill-O" else f"{title} | Skill-O"
    url = f"{BASE}/{path + '/' if path else ''}"
    # Every page names itself, its language and the site, so a search engine reads them on each page, not only the home page.
    webpage = json.dumps({"@context": "https://schema.org", "@type": "WebPage", "@id": url + "#page", "url": url, "name": full_title,
                          "description": description, "inLanguage": "en-GB",
                          "isPartOf": {"@type": "WebSite", "@id": BASE + "/#website", "name": "Skill-O", "url": BASE + "/"}},
                         ensure_ascii=False).replace("<", "\\u003c")
    robots = '<meta name="robots" content="noindex">' if path == "404" else ""
    source = {"specification": "SPECIFICATION.md", "standards": "STANDARDS.md", "contribute": "CONTRIBUTING.md"}.get(path, f"site/{path or 'index'}.md")
    return f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(full_title)}</title>
<meta name="description" content="{html.escape(description)}">
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="en-GB" href="{url}">
<link rel="alternate" hreflang="x-default" href="{url}">
{robots}
<meta property="og:title" content="{html.escape(full_title)}">
<meta property="og:description" content="{html.escape(description)}">
<meta property="og:url" content="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Skill-O">
<meta property="og:locale" content="en_GB">
<meta property="og:image" content="{BASE}/social-preview.png">
<meta property="og:image:width" content="1280">
<meta property="og:image:height" content="640">
<meta property="og:image:alt" content="Skill-O: an ontology inside an Agent Skills skill">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{html.escape(full_title)}">
<meta name="twitter:description" content="{html.escape(description)}">
<meta name="twitter:image" content="{BASE}/social-preview.png">
<meta name="keywords" content="{KEYWORDS}">
{STRUCTURED if not path else ""}
<script type="application/ld+json">{webpage}</script>
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/style.css">
</head>
<body>
<a class="skip" href="#content">Skip to content</a>
<header class="top">
  <a class="brand" href="/"><svg class="mark" aria-hidden="true" viewBox="0 0 32 32" width="28" height="28"><rect width="32" height="32" rx="7" fill="#1f5f5b"/><circle cx="16" cy="16" r="8" fill="none" stroke="#fff" stroke-width="3.5"/><circle cx="16" cy="16" r="2.2" fill="#fff"/></svg> Skill-O</a>
  <a class="version" href="/#release">Version {html.escape(version)}</a>
  <nav aria-label="Site"><ul>{nav}<li><a rel="noopener" href="{REPO}">GitHub</a></li></ul></nav>
</header>
<main id="content">
{body}
</main>
<footer>
  <p>Skill-O is an open standard for carrying an ontology inside an <a rel="noopener" href="https://agentskills.io">Agent Skills</a> skill.
  The specification is published under <a rel="noopener" href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>, the validator under the <a rel="noopener" href="https://www.apache.org/licenses/LICENSE-2.0">Apache License 2.0</a>.
  <a rel="noopener" href="{REPO}/issues/new/choose">Suggest a change</a> or <a rel="noopener" href="{REPO}/edit/main/{source}">edit this page</a> on GitHub.</p>
</footer>
</body>
</html>
"""


def pack_skill(folder: Path, target: Path) -> None:
    """Zip one skill as its own folder, with SPECIFICATION.md added as references/SPECIFICATION.md.

    The skill in the repository holds no copy of the specification; the copy is taken at build time,
    so the download always carries the specification the site shows (spec 005 CS-02).
    """
    files = {f"{folder.name}/{p.relative_to(folder).as_posix()}": p.read_bytes()
             for p in folder.rglob("*") if p.is_file()}
    files[f"{folder.name}/references/SPECIFICATION.md"] = (ROOT / "SPECIFICATION.md").read_bytes()
    target.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for name in sorted(files):
            info = zipfile.ZipInfo(name, ZIP_DATE)
            info.external_attr = 0o644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, files[name])


def build(out: Path) -> None:
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    index = []
    now = current()
    for source, folder, label in PAGES:
        meta, text = front_matter(source.read_text(encoding="utf-8"))
        body = render(text.replace("{{validator}}", now["validator"]))
        if not folder:
            body = body.replace("<!-- release -->", release_panel(now)).replace("<!-- releases -->", release_list(releases()))
        target = out / folder / "index.html" if folder else out / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(page(meta.get("title", label), meta.get("description", ""), folder, body, now["version"]), encoding="utf-8")
        index.append((label, folder, meta.get("description", "")))

    # The specification as plain Markdown, for agents and tools.
    _, spec = front_matter((ROOT / "SPECIFICATION.md").read_text(encoding="utf-8"))
    (out / "specification.md").write_text(spec, encoding="utf-8")
    lines = ["# Skill-O", "", "> An open standard for carrying an ontology inside an Agent Skills skill.", ""]
    lines += [f"- [{label}]({BASE}/{folder + '/' if folder else ''}): {desc}" for label, folder, desc in index]
    lines += [f"- [Specification as Markdown]({BASE}/specification.md)", f"- [Repository]({REPO})", ""]
    (out / "llms.txt").write_text("\n".join(lines), encoding="utf-8")

    # Pages that moved keep their old address, which sends the reader on.
    for old, new in MOVED.items():
        (out / old).mkdir(parents=True, exist_ok=True)
        (out / old / "index.html").write_text(
            f'<!DOCTYPE html><html lang="en-GB"><head><meta charset="utf-8"><title>Moved</title>'
            f'<link rel="canonical" href="{BASE}/{new}/"><meta name="robots" content="noindex">'
            f'<meta http-equiv="refresh" content="0; url=/{new}/"></head>'
            f'<body><p>This page is now <a href="/{new}/">{BASE}/{new}/</a>.</p></body></html>\n', encoding="utf-8")

    for folder in sorted(p for p in SKILLS.iterdir() if (p / "SKILL.md").is_file()):
        pack_skill(folder, out / "skills" / f"{folder.name}.zip")

    (out / "404.html").write_text(page("Page not found", "This page does not exist.", "404",
        '<h1>Page not found</h1><p>Try the <a href="/">overview</a> or the <a href="/specification/">specification</a>.</p>', now["version"]),
        encoding="utf-8")
    sitemap = "".join(f"<url><loc>{BASE}/{folder + '/' if folder else ''}</loc></url>" for _, folder, _ in PAGES)
    (out / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sitemap}</urlset>\n',
        encoding="utf-8")
    (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    (out / "CNAME").write_text(DOMAIN + "\n", encoding="utf-8")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    # google4af2f66bed581da7.html proves to Google Search Console that the site's owner runs it; keep it.
    # standards.svg is the picture on the Standards page (spec 003 SI-06).
    for asset in ("style.css", "favicon.svg", "standards.svg", "social-preview.png", "google4af2f66bed581da7.html"):
        shutil.copy(SITE / asset, out / asset)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=ROOT / "_site")
    build(parser.parse_args().out)
