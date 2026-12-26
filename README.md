# Skill-O: ontologies for Agent Skills

[![Check](https://github.com/dromologue-ai/Skill-O/actions/workflows/check.yml/badge.svg)](https://github.com/dromologue-ai/Skill-O/actions/workflows/check.yml)
[![Specification: CC BY 4.0](https://img.shields.io/badge/specification-CC%20BY%204.0-1f5f5b)](LICENSE)
[![Validator: Apache 2.0](https://img.shields.io/badge/validator-Apache%202.0-1f5f5b)](LICENSE-APACHE)

Skill-O is an open standard for carrying an ontology inside a skill, so that skills can share records and an app can check them. The ontology is written in W3C standards: RDF and OWL 2 for the terms, SHACL Core for the rules, SKOS for controlled lists, all in Turtle, reusing open vocabularies such as Dublin Core terms and PROV-O. Skill-O carries it inside the formats agents already load. Its two target formats today are [Agent Skills](https://agentskills.io) skills (the format used by Claude and other AI agents) and [AIP](https://github.com/zach-blumenfeld/aip) procedures. This repository holds the specification, a Python reference validator, examples and the site.

Read it at **https://skill-ontology.ai**.

## Why it is needed

A skill on its own needs no ontology: it writes its output, a person reads it, and if something is wrong the person sees it. The need appears when skills work together, because the reader of a record is then another skill. One skill writes down the actions agreed in a meeting; another reads them a week later and drafts the reminders. Today the first skill describes its records in prose and the second guesses what it meant. When the first records someone mentioned in passing as a second owner, or invents a status nobody defined, the second skill acts on it, and nothing fails until a person notices.

Skill-O lets a skill carry what is missing: a shared statement of what each term in its records means, rules that a machine checks the records against, and a version that makes a change of meaning visible. Skills that carry the same ontology can read each other's records, and any SHACL engine can tell whether a record meets the rules, giving the same answer every time.

## How it works

A Skill-O skill is an ordinary Agent Skills skill with an `ontology/` folder, holding its terms in OWL and its rules as SHACL shapes in Turtle, and three lines of metadata in `SKILL.md`:

```yaml
metadata:
  ontology: "https://example.org/ns/actions#"
  ontology-version: "1.0.0"
  skill-o: "1.0"
```

Skills that name the same ontology form a practice and can read each other's records. An app that knows nothing about Skill-O loads the skill unchanged, since Agent Skills already allows both the folder and the keys. An [AIP](https://github.com/zach-blumenfeld/aip) procedure carries the same folder under `references/ontology/`.

## Standards

Skill-O defines no new data format. It implements these standards, and changes none of them:

| Standard | How Skill-O uses it |
|---|---|
| [RDF 1.1](https://www.w3.org/TR/rdf11-concepts/) and [Turtle 1.1](https://www.w3.org/TR/turtle/) | The data model and the file format of every ontology and example record |
| [OWL 2](https://www.w3.org/TR/owl2-overview/) | Classes, properties and the ontology header with its IRI and version |
| [SHACL](https://www.w3.org/TR/shacl/) | The rules records must meet, in SHACL Core only, checked against SHACL-SHACL |
| [SKOS](https://www.w3.org/TR/skos-reference/) | Concept schemes for closed lists, and alignment with outside terms |
| [Dublin Core terms](https://www.dublincore.org/specifications/dublin-core/dcmi-terms/), [PROV-O](https://www.w3.org/TR/prov-o/), [FOAF](http://xmlns.com/foaf/spec/), [ORG](https://www.w3.org/TR/vocab-org/), [OWL-Time](https://www.w3.org/TR/owl-time/), [schema.org](https://schema.org/) | Reused in preference to new terms, carried as small modules |
| [JSON-LD 1.1](https://www.w3.org/TR/json-ld11/) | A second way to write records |
| [Semantic Versioning 2.0.0](https://semver.org/) and [IRIs](https://www.rfc-editor.org/rfc/rfc3987) | The version and the name of each ontology |

It targets two packaging formats and asks neither to change: [Agent Skills](https://agentskills.io/specification), which it extends with an optional folder and up to six metadata keys, and [AIP](https://github.com/zach-blumenfeld/aip), whose `references/` folder carries the ontology as it stands. [STANDARDS.md](STANDARDS.md), also at [skill-ontology.ai/standards](https://skill-ontology.ai/standards/), sets out the relationship to each in full.

## A worked example you can run

Two example skills share one ontology. An agent's first draft of the records from a meeting breaks two rules, the fixed records pass, and the second skill reads them. With Python 3.11 or later:

```bash
git clone https://github.com/dromologue-ai/Skill-O.git
cd Skill-O
python3 -m venv .venv && . .venv/bin/activate
pip install -e .

skill-o validate examples
skill-o check examples/practice/record-meeting-actions examples/worked-example/actions-first-draft.ttl
skill-o check examples/practice/record-meeting-actions examples/worked-example/actions.ttl
```

The first check prints:

```
VIOLATION: :council act:status: An action is open, done or dropped.
VIOLATION: :troughs act:owner: An action has at most one owner. Leave the owner out if the notes do not say.
<https://example.org/ns/actions#> 1.0.0: 2 violation(s).
```

and the second, `the records conform.` The [worked example](https://skill-ontology.ai/worked-example/) takes each step in turn, including what happens when one skill changes the ontology without raising its version.

## What is here

| Path | What it holds |
|---|---|
| [`SPECIFICATION.md`](SPECIFICATION.md) | The specification, the one source the site renders. |
| [`STANDARDS.md`](STANDARDS.md) | The standards Skill-O implements and the formats it targets. |
| [`examples/`](examples) | A plain skill, a skill with its own ontology, two skills sharing one, the same chasing skill as an AIP procedure, and the worked example's records. |
| [`src/skill_o/`](src/skill_o) | The reference validator: `skill-o validate` checks skills and procedures, `skill-o check` checks records. |
| [`skills/`](skills) | `check-skill-o`, a skill that checks other skills for compliance with Skill-O and explains each fault; [download it](https://skill-ontology.ai/check/) from the site. |
| [`tests/`](tests) | One test for each rule, each with a planted fault the validator must catch, and the worked example's steps. |
| [`site/`](site) | The pages and build script for skill-ontology.ai. |
| [`proposals/`](proposals) | The proposals to the [Agent Skills](proposals/agent-skills.md) community and to [AIP](proposals/aip.md). |

## Contribute

Suggest an addition or report a problem by [opening an issue](https://github.com/dromologue-ai/Skill-O/issues/new/choose); propose a change with a pull request. [CONTRIBUTING.md](CONTRIBUTING.md) explains how. [GOVERNANCE.md](GOVERNANCE.md) says who decides and what implementers can rely on.

## Licence

The specification, the site text and the examples are published under [CC BY 4.0](LICENSE). The validator and the site build script are published under the [Apache License 2.0](LICENSE-APACHE).
