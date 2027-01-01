---
title: How to contribute
description: How to suggest additions to Skill-O, report problems and propose changes through GitHub issues and pull requests.
---

# How to contribute

> Skill-O is developed in the open on GitHub. Anyone may suggest an addition, report a problem or propose a change.

## Suggest an addition or report a problem

[Open an issue](https://github.com/dromologue-ai/Skill-O/issues/new/choose) and pick the form that fits.

- **Suggest an addition** to the specification: a new rule, a new metadata key, support for another vocabulary or format. Say what you want to do with a skill that Skill-O does not yet allow, and give an example.
- **Report a problem** with the specification: a rule that is unclear, contradicts itself, or conflicts with the Agent Skills specification.
- **Report a validator bug**: the validator passes a skill it should refuse, or refuses one it should pass. Attach the smallest skill folder that shows it.
- **Tell us you have adopted Skill-O** in an app, a tool or a set of skills, so it can be listed.

For an open question that is not yet a proposal, start a [discussion](https://github.com/dromologue-ai/Skill-O/discussions).

## Propose a change with a pull request

Fork the repository and make your change on a branch of your fork. Change the text in `SPECIFICATION.md`, and the validator in `src/skill_o/` if the change affects what it checks. Every new or changed rule needs a test in `tests/` that shows the validator passing a skill that follows the rule and refusing one with a planted fault. Code here is developed from [Spec Kit](.specify/README.md) specifications: a change to the validator, the site build or the workflows also changes its feature in `specs/` in the same commit, and its test cites the requirement it holds (`spec 002 V-04`). Regenerate the matrix with `python tools/spec_trace.py trace --write`. Then run the checks:

```bash
pip install -e ".[test]" skills-ref
pytest
skill-o validate --strict examples
agentskills validate examples/one-skill/log-decisions
```

Open a pull request against `main` and fill in the template. The same checks run on every pull request.

When a check fails on GitHub, read the failed job's log and find the cause before pushing again. Fix it, then pass the same checks on your own machine with the commands the workflow runs. Where a check cannot run there, say so in the pull request and push once with the cause stated. Start a run again unchanged only when its log shows a fault outside the repository, and only once.

Small fixes to wording, links and examples are welcome as pull requests without an issue first. A change to what a conforming skill must or must not do should start as an issue, so it can be discussed before anyone writes the text.

## How decisions are made

A maintainer reviews each pull request. From 1 January 2027, a change that adds a requirement is held open for at least fourteen days for comment before it is merged; changes merged before then were not held. Skill-O stays a strict extension of the [Agent Skills specification](https://agentskills.io/specification): a proposal that would make a Skill-O skill invalid under Agent Skills is declined. [GOVERNANCE.md](https://github.com/dromologue-ai/Skill-O/blob/main/GOVERNANCE.md) says who the maintainers are, how a change of rule is decided and how long version 1.4 is frozen.

The reference validator is published to PyPI as [`skill-o`](https://pypi.org/project/skill-o/) by the Release workflow, through PyPI Trusted Publishing, so no token is kept anywhere. To release it, raise `version` in `pyproject.toml` and `__version__` in `src/skill_o/__init__.py` together, add a changelog entry and push to `main`; once Check passes, Release publishes any version PyPI does not have yet. See [`specs/001-pypi-release`](specs/001-pypi-release/spec.md).

Released versions of the specification are tagged in the repository and listed in [`CHANGELOG.md`](https://github.com/dromologue-ai/Skill-O/blob/main/CHANGELOG.md). Until version 1.0, a minor version may change a requirement; after 1.0, only a major version may.

## Writing style

The specification is written in plain British English. Define a term before using it, use one word for one thing throughout, and use MUST, SHOULD and MAY only in their RFC 2119 sense.

## Licence of contributions

By contributing you agree that your contribution to the specification text and examples is published under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), and your contribution to the validator under the [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0), as the rest of the repository is.
