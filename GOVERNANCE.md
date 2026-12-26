# How Skill-O is governed

This note says who decides what Skill-O requires, how a change is made, and what an implementer can rely on. [CONTRIBUTING.md](CONTRIBUTING.md) explains how to take part.

## Who decides

Skill-O was started by [Dromologue](https://dromologue.ai), which maintains the specification, the reference validator and the site. The maintainers decide what is merged. There is one today, [dromologue](https://github.com/dromologue) on GitHub.

Dromologue intends Skill-O to be governed together with the [World Wide Web Consortium](https://www.w3.org/) (W3C), through one of its Community Groups, where anyone may join and no single company decides. No W3C group has agreed to this yet, and W3C does not endorse Skill-O. Until a group takes it up, the rules in this note apply.

Anyone may take part by opening an issue, a discussion or a pull request, and needs no membership or agreement beyond the licences named in CONTRIBUTING.md. A person who has contributed well over several months, or who maintains an independent implementation, may be invited to become a maintainer. The invitation is made to the person, not to their employer. A new maintainer is recorded in this file by pull request.

## How the specification changes

A **correction** fixes wording, a link, an example or a contradiction, and does not change which skills conform. It may be merged once the checks pass.

A **change of rule** alters what a conforming skill must, should or may do. It follows these steps:

1. It starts as an issue that describes a real skill or app and what Skill-O stops it from doing.
2. A pull request gives the text, and a test that refuses a planted fault if the validator is to check it.
3. If it adds a requirement, the pull request stays open for comment for at least fourteen days, from 1 January 2027.
4. A maintainer accepts or declines it and gives the reason on the pull request, answering the objections raised.

The maintainers look for agreement first. Where there is none, they decide, and the reason stays on the public record. A decision may be reopened when there is new evidence, such as an implementation that shows a problem.

Two limits hold for every change. Skill-O stays a strict extension of the [Agent Skills specification](https://agentskills.io/specification), so nothing it asks may make a skill invalid there. It also defines no data format of its own where a W3C standard already serves.

## What implementers can rely on

Versions follow [Semantic Versioning](https://semver.org/). A skill that conforms to one 1.x version conforms to every later 1.x version. Only a major version may break that, and [CHANGELOG.md](CHANGELOG.md) says what changed in each.

Version 1.4 is frozen from 26 December 2026 until 30 June 2027, so that others can build on it. During that time only corrections are merged, with one exception: a change needed to stay in step with Agent Skills. Proposals for new rules are welcome meanwhile and will be considered for the version that follows.

## Independent implementations

The specification is the standard, and the reference validator is one implementation of it. Where the two disagree, the specification is right and the validator has a bug. Independent validators, apps and skills are welcome, and need no permission. To have one listed, [tell us you have adopted Skill-O](https://github.com/dromologue-ai/Skill-O/issues/new/choose).

## Changing this note

A change to this note is a pull request, held open for at least fourteen days. The arrangement agreed with a W3C group will be proposed in the same way.
