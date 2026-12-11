---
title: Skill-O
description: An open format for carrying an ontology inside an Agent Skills skill, so that skills can share records and an app can check them.
---

# Skill-O

> An open format for carrying an ontology inside an Agent Skills skill.

## What is Skill-O?

[Agent Skills](https://agentskills.io) is an open format for packaging instructions an AI app loads to learn a task. Each skill works on its own. When two skills help with the same work, such as one that records the actions from a meeting and one that chases them a week later, they need to mean the same thing by "action", "owner" and "due". Without that, the second skill has to guess what the first one wrote.

Skill-O lets a skill say what its records mean. The skill carries an ontology: the kinds of thing its records hold, the links between them, and the rules every record must meet. Skills that carry the same ontology can read each other's records, and an app can check those records before anyone relies on them.

## How does it work?

A Skill-O skill is an ordinary Agent Skills skill with one extra folder and three extra lines of metadata.

```
record-meeting-actions/
├── SKILL.md
└── ontology/
    ├── ontology.ttl
    ├── imports/
    └── examples/
```

```yaml
metadata:
  ontology: "https://example.org/ns/actions#"
  ontology-version: "1.0.0"
  skill-o: "0.1"
```

`ontology/ontology.ttl` holds the terms, written in OWL, and the rules, written as SHACL shapes. Both are W3C standards, so any RDF tool can read them. `imports/` carries any open vocabulary the ontology builds on, such as SKOS or PROV-O, so nothing has to be fetched. `examples/` holds sample records that must pass the rules and records with a planted fault that must fail them.

Skills that name the same ontology form a practice. Nothing else is needed to declare one: a shared ontology IRI is the whole agreement.

## Why Skill-O?

- **Any app still loads the skill.** Skill-O adds nothing outside what the Agent Skills specification already allows, so an app that has never heard of it loads the skill as before.
- **Skills can work together.** A skill that writes records and a skill that reads them agree on what each term means, because they carry the same ontology.
- **Records can be checked.** The rules travel with the skill. An agent that can run a SHACL check finds a missing owner or a second due date before a person acts on it.
- **Open standards throughout.** OWL, SHACL and Turtle are W3C standards with many implementations. Skill-O encourages reuse of established vocabularies such as SKOS, Dublin Core, PROV-O and schema.org.
- **Safe to load.** The ontology folder holds data only: no scripts, no queries, nothing fetched from the network.

## Get started

- Read the [specification](/specification).
- Look at the [examples](/examples): a plain skill, a skill with its own ontology, and two skills that share one.
- Check your own skills with the reference validator:

```bash
pip install skill-o
skill-o validate ./my-skills
```

## Open development

Skill-O is an open specification, published under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), with a reference validator under the [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0). It is developed in the open at [github.com/dromologue-ai/skill-ontology](https://github.com/dromologue-ai/skill-ontology). Suggest an addition or report a problem by [opening an issue](https://github.com/dromologue-ai/skill-ontology/issues/new/choose), or propose a change to the text with a pull request. [How to contribute](/contribute) explains both.

Skill-O was started by [Dromologue](https://dromologue.ai), whose skills marketplace [Dromopronto](https://dromopronto.ai) publishes and checks skills in this format. Skill-O belongs to no single app, and it is offered to the Agent Skills community as an extension anyone may adopt.
