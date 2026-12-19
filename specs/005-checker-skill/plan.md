# Plan: the check-skill-o skill

The skill is `skills/check-skill-o/SKILL.md`, written for people who use an AI app. It runs `skill-o validate --json` and `agentskills validate` where the app can run commands, and otherwise walks the specification's sections in a fixed order, reading the files each concerns. It reads the rules from `references/SPECIFICATION.md`, which the site build adds to the download, so it never restates a rule of its own and cannot drift from the standard (constitution, article 1). Where that file is missing, as in the repository's copy, it reads the specification from the site.

`site/build.py` packs each folder under `skills/` that holds a `SKILL.md` with `pack_skill`, using fixed dates and name order so that the zip is reproducible (CS-03). `site/check.md` is the page that offers it, built like any other page, with the validator's version filled in from `{{validator}}`.

The Check workflow runs `skill-o validate --strict skills` and, on the zip the site build writes, `agentskills validate`, so the skill a reader downloads is the one checked.

The skill's install lines name the validator's version. `tests/test_checker_skill.py` fails when they differ from `pyproject.toml`, so the release that raises the version moves them in the same commit.
