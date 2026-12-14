# Feature specification: the site at skill-ontology.ai

Feature 003. Status: implemented; specification written on 13 December 2026 from the site as built.

## Requirements

- **SI-01** `site/build.py` renders the site from the Markdown in this repository; the specification has one source, `SPECIFICATION.md`, and the site holds no copy of it.
- **SI-02** Every page tells search engines what it is: its own description, language alternates and a WebPage node.
- **SI-03** A page that has moved sends the reader on to its new address.
- **SI-04** The Pages workflow publishes the built site on every push to `main`, under the custom domain.
- **SI-05** The site is built from this repository and its pinned Python packages alone: no build step downloads or runs another project's release. Other projects are linked for readers, never built in. The old viewer page, `/viewer/`, sends the reader to the worked example.
- **SI-06** The Standards page shows a picture of how the standards Skill-O implements fit together, what Skill-O adds to them, and the target formats that carry it (`site/standards.svg`, 14 December 2026). The picture names itself with a title and a description, and the page gives it alt text and the same content in words, so a reader who cannot see it loses nothing (WCAG 2.2 level AA, 1.1.1). Every standard the page's tables name appears in the picture.

## Acceptance evidence

| Requirement | Tests |
|---|---|
| SI-02 | `tests/test_site.py` (test_every_page_tells_search_engines_what_it_is) |
| SI-03 | `tests/test_site.py` (test_a_moved_page_sends_the_reader_on) |
| SI-05 | `tests/test_site.py` (test_the_site_is_built_from_this_repository_alone) |
| SI-06 | `tests/test_site.py` (test_the_standards_picture_has_a_text_equivalent) |

SI-01 is shown by the Check workflow building the site (`python site/build.py --out _site`); SI-04 by the live site. Both are listed in `.specify/untraced.txt`.
