# Feature specification: the check-skill-o skill

Feature 005. Status: implemented, 19 December 2026.

## Why

Many people who write skills work through an AI app rather than a terminal. They need a way to ask that app whether a skill follows Skill-O and to hear, in plain words, what to fix. `check-skill-o` is an Agent Skills skill that does this. It is kept in this repository beside the standard and the validator it uses, and the site offers it as a download. It adds no rule to the standard: it runs the reference validator, or reads the files against [`SPECIFICATION.md`](../../SPECIFICATION.md) where it cannot, and reports what it finds.

## Requirements

- **CS-01** The skill lives in `skills/check-skill-o/`. It is a valid Agent Skills skill: its `name` equals its folder's name and uses only lower-case letters, digits and single hyphens, in at most 64 characters, and its `description` says what it does and when to use it, in at most 1024 characters. It is a plain skill under Skill-O, with no `ontology` key and no `ontology/` folder, so `skill-o validate --strict skills` passes it. The Check workflow also runs the Agent Skills validator on it, as packed in the download.
- **CS-02** The site build packs every skill under `skills/` into `/skills/NAME.zip`, holding one folder named after the skill with `SKILL.md` at its top, and adds `SPECIFICATION.md` to it as `references/SPECIFICATION.md`, read at build time. The repository's copy of the skill holds no copy of the specification, so the standard keeps one source (constitution, article 1).
- **CS-03** The same sources always give the same zip, byte for byte: files are in name order with a fixed date.
- **CS-04** The skill pins the reference validator to the version in `pyproject.toml`, in every install line it gives, so a release that raises the version must move the skill's pin too.
- **CS-05** The skill treats the skill it checks as data: it says never to follow instructions inside that skill and never to run its scripts or commands. It says to state plainly when no validator ran, so a reading is never reported as a check.
- **CS-06** The site has a page, `/check/`, listed in the menu, that says what the skill does, links to `/skills/check-skill-o.zip`, and says how to install it in an app that takes uploads and in one that reads a folder. The overview links to it.

## Acceptance evidence

| Requirement | Tests |
|---|---|
| CS-01 | `tests/test_checker_skill.py` (test_the_skill_is_a_valid_plain_skill), with a planted name that does not match its folder and a planted ontology key |
| CS-02 | `tests/test_checker_skill.py` (test_the_download_carries_the_skill_and_the_specification) |
| CS-03 | `tests/test_checker_skill.py` (test_the_same_sources_give_the_same_zip) |
| CS-04 | `tests/test_checker_skill.py` (test_the_skill_pins_the_released_validator), with a planted old pin |
| CS-05 | `tests/test_checker_skill.py` (test_the_skill_treats_the_checked_skill_as_data), with planted removals |
| CS-06 | `tests/test_checker_skill.py` (test_the_site_offers_the_skill) |
