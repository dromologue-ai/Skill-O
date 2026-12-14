"""What search engines read on skill-ontology.ai: each page's own description, language alternates and a WebPage node."""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MOVED_PAGES = {"formats", "viewer"}  # pages that only send the reader on (SI-03)


def test_every_page_tells_search_engines_what_it_is(tmp_path):
    subprocess.run([sys.executable, str(ROOT / "site" / "build.py"), "--out", str(tmp_path)], check=True)
    pages = sorted(p for p in tmp_path.glob("**/index.html") if p.parent.name not in MOVED_PAGES)
    assert len(pages) == 6
    for page in pages:
        text = page.read_text(encoding="utf-8")
        url = re.search(r'<link rel="canonical" href="([^"]+)">', text).group(1)
        description = re.search(r'<meta name="description" content="([^"]*)">', text).group(1)
        assert 50 <= len(description) <= 160, (page, len(description))
        assert f'<link rel="alternate" hreflang="en-GB" href="{url}">' in text and 'og:locale" content="en_GB"' in text, page
        assert '<meta name="twitter:title"' in text and 'noindex' not in text, page
        nodes = [json.loads(m) for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S)]
        assert any(n["@type"] == "WebPage" and n["url"] == url and n["inLanguage"] == "en-GB" for n in nodes), page
    assert 'name="robots" content="noindex"' in (tmp_path / "404.html").read_text(encoding="utf-8")  # a missing page is not indexed


def test_a_moved_page_sends_the_reader_on(tmp_path):
    subprocess.run([sys.executable, str(ROOT / "site" / "build.py"), "--out", str(tmp_path)], check=True)
    old = (tmp_path / "formats" / "index.html").read_text(encoding="utf-8")
    assert '<meta http-equiv="refresh" content="0; url=/standards/">' in old and 'noindex' in old
    assert (tmp_path / "standards" / "index.html").exists()
    assert "/formats/" not in (tmp_path / "sitemap.xml").read_text(encoding="utf-8")


def test_the_site_is_built_from_this_repository_alone(tmp_path):
    """SI-05: no workflow or site script downloads or runs another project's release, and /viewer/ moved."""
    steps = list((ROOT / ".github" / "workflows").glob("*.yml")) + [p for p in (ROOT / "site").iterdir()
                                                                    if p.suffix in (".py", ".sh")]
    found = [p.name for p in steps if re.search(r"releases/download|pip install https?://", p.read_text(encoding="utf-8"))]
    assert found == [], found
    planted = "run: pip install https://example.org/releases/download/v1/x.whl"
    assert re.search(r"releases/download|pip install https?://", planted)
    subprocess.run([sys.executable, str(ROOT / "site" / "build.py"), "--out", str(tmp_path)], check=True)
    assert 'url=/worked-example/' in (tmp_path / "viewer" / "index.html").read_text(encoding="utf-8")


def picture_problems(svg: str, page: str, standards: list[str]) -> list[str]:
    """What stops a reader who cannot see the picture from getting what it says (spec 003 SI-06)."""
    problems = []
    if not re.search(r'<svg[^>]*role="img"[^>]*aria-labelledby="title desc"', svg):
        problems.append("the picture does not name its title and description")
    if not re.search(r'<title id="title">[^<]+</title>', svg) or not re.search(r'<desc id="desc">[^<]{200,}</desc>', svg):
        problems.append("the picture has no title or no full description")
    img = re.search(r'<img src="/standards.svg"[^>]*alt="([^"]{40,})"', page)
    if not img:
        problems.append("the page shows the picture without alt text")
    if "The picture in words" not in page:
        problems.append("the page does not give the picture in words")
    problems += [f"{name} is in the tables but not in the picture" for name in standards if name not in svg]
    return problems


def test_the_standards_picture_has_a_text_equivalent(tmp_path):
    """SI-06: the Standards page shows the picture, which a screen reader can read, and it names every standard."""
    subprocess.run([sys.executable, str(ROOT / "site" / "build.py"), "--out", str(tmp_path)], check=True)
    svg = (tmp_path / "standards.svg").read_text(encoding="utf-8")
    page = (tmp_path / "standards" / "index.html").read_text(encoding="utf-8")
    source = (ROOT / "STANDARDS.md").read_text(encoding="utf-8")
    # The first cell of each table row names a standard or a format: [RDF 1.1](...) -> "RDF 1.1".
    standards = [name for cell in re.findall(r"^\| (.+?) \|", source, re.M) for name in re.findall(r"\[([^\]]+)\]\(", cell)]
    standards = [re.sub(r"^(IRIs) \(RFC 3987\)$", r"\1", n).replace("Dublin Core terms", "Dublin Core") for n in standards]
    assert len(standards) >= 15, standards
    assert picture_problems(svg, page, standards) == []
    # Planted faults: a picture with no description, a page without alt text, a standard left out.
    assert "the picture has no title or no full description" in picture_problems(re.sub(r"<desc.*?</desc>", "", svg, flags=re.S), page, standards)
    assert "the page shows the picture without alt text" in picture_problems(svg, re.sub(r' alt="[^"]*"', "", page), standards)
    assert "SHACL is in the tables but not in the picture" in picture_problems(svg.replace("SHACL", "S"), page, standards)
