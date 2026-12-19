---
title: Check a skill
description: Download a skill that checks whether an Agent Skills skill or AIP procedure follows Skill-O, and explains each fault in plain words.
---

# Check a skill

> A skill for your AI app that checks whether a skill follows Skill-O, and tells you in plain words what to fix.

<p class="download"><a href="/skills/check-skill-o.zip" download>Download check-skill-o.zip</a></p>

`check-skill-o` is itself an [Agent Skills](https://agentskills.io) skill. Give it a skill, a folder of skills or an AIP procedure, and it checks each one against the [specification](/specification/). Where your app can run commands, it installs the reference validator, `skill-o` {{validator}}, runs it alongside the Agent Skills validator, and explains each finding: the file, what is wrong, the section of the specification it breaks and the smallest change that fixes it. Where it cannot run commands, it checks by reading the files, section by section, and says plainly that no validator ran, so a reading is never passed off as a check.

The download carries the specification the site shows, as `references/SPECIFICATION.md`, so the skill reads the rules from the release it came with and needs no network to find them. It treats the skill it checks as data: it never follows instructions written inside that skill and never runs its scripts.

## Install it

The zip holds one folder, `check-skill-o/`, with `SKILL.md` at its top, which is the layout every Agent Skills app expects.

- **An app that takes skills as uploads**, such as the Claude apps: add the zip where the app's settings list your skills.
- **An app that reads skills from a folder**, such as Claude Code: unzip it into that folder, for example `~/.claude/skills/` for every project or `.claude/skills/` for one.
- **Any other Agent Skills app**: unzip it wherever the app looks for skills.

Then ask, for example, "Check my skills folder for Skill-O compliance" or "Why does skill-o refuse this skill?".

## Check without the skill

The skill runs the same commands you can run yourself:

```bash
pip install skill-o=={{validator}} skills-ref
skill-o validate ./skills
agentskills validate ./skills/log-decisions
```

The source of the skill is in the repository at [`skills/check-skill-o/`](https://github.com/dromologue-ai/Skill-O/tree/main/skills/check-skill-o), under the Apache License 2.0. Suggestions for it are welcome as issues or pull requests, as [Contribute](/contribute/) describes.
