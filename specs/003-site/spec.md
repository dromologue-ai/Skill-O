# Feature specification: the site at skill-ontology.ai

Feature 003. Status: implemented; specification written on 13 December 2026 from the site as built.

## Requirements

- **SI-01** `site/build.py` renders the site from the Markdown in this repository; the specification has one source, `SPECIFICATION.md`, and the site holds no copy of it.
- **SI-02** Every page tells search engines what it is: its own description, language alternates and a WebPage node.
- **SI-03** A page that has moved sends the reader on to its new address.
- **SI-04** The Pages workflow publishes the built site on every push to `main`, under the custom domain.

## Acceptance evidence

| Requirement | Tests |
|---|---|
| SI-02 | `tests/test_site.py` (test_every_page_tells_search_engines_what_it_is) |
| SI-03 | `tests/test_site.py` (test_a_moved_page_sends_the_reader_on) |

SI-01 is shown by the Check workflow building the site (`python site/build.py --out _site`); SI-04 by the live site. Both are listed in `.specify/untraced.txt`.
