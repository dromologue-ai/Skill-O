# Plan: the reference validator

Backfilled on 13 December 2026 from the code as built. One module, `src/skill_o/validate.py`, with the command in `src/skill_o/__main__.py`. It reads `SKILL.md` front matter with PyYAML, the ontology with rdflib, and checks shapes and records with pySHACL, using the SHACL shapes for SHACL for V-13. Python 3.11 and 3.13 are both tested in CI (`.github/workflows/check.yml`). A change to a rule changes `SPECIFICATION.md`, this specification and `tests/test_validate.py` in the same commit (constitution 3 and 6).
