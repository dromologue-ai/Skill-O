---
title: Skill-O
description: An open standard for carrying an ontology inside an Agent Skills skill, so that skills can share records and an app can check them.
---

# Skill-O

> An open standard for carrying an ontology inside an Agent Skills skill, so that skills can share records and an app can check them.

<!-- release -->

## What is Skill-O?

[Agent Skills](https://agentskills.io) is an open format for the instructions an AI app loads to learn a task. A skill is a folder with a `SKILL.md` file, and any app that supports the format can load it. Skill-O adds one thing to that format: a way for a skill to say what its records mean, in a form a machine can check.

A record is what a skill leaves behind for later: the actions agreed in a meeting, the decisions in a log, the scope of a piece of client work. Skill-O lets a skill carry an ontology for its records. An ontology here is a short file that names the kinds of thing the records hold, the links between them, and the rules every record must meet. Skills that carry the same ontology can read each other's records, and an app can check those records before anyone relies on them.

## Why is it needed?

A single skill needs no ontology. It writes its output, a person reads it, and if something is wrong the person sees it. The need appears when skills work together, because then the reader of a record is often another skill rather than a person.

Take two skills. One reads a meeting's notes and writes down the actions agreed. The other reads those actions a week later and drafts the reminders. Today the first skill describes its records in prose, and the second skill reads them and guesses what the first one meant. Each guess is plausible. The first skill records someone mentioned beside an action as a second owner; the second skill sends both of them a reminder. The first skill invents a status, "unassigned", for work nobody took on; the second skill does not know the word and treats the action as open. Nothing fails: the records look right, the reminders go out, and the error surfaces when a person notices, if they do.

This gets worse as skills multiply. A team that uses twenty skills from a dozen authors has no way to know whether two of them mean the same thing by "client", "owner" or "due". When an author changes what a skill writes, nothing tells the skills that read it. Asking the agent to be careful does not help, because the agent is the one guessing.

Three things are missing, and Skill-O supplies each. The first is a shared statement of what each term means, which both skills can read. The second is a set of rules a record must meet, checked by a machine rather than judged by a model, so that the same records give the same answer every time. The third is a version, so that a change to the meaning is visible and the skills that depend on it can be told. The [worked example](/worked-example/) shows all three on the two skills above, with commands you can run.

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
  skill-o: "1.0"
```

`ontology/ontology.ttl` holds the terms, written in OWL, and the rules, written as SHACL shapes. OWL and SHACL are W3C standards, and Turtle is their plain-text file format, so any RDF tool can read the file and any SHACL engine can apply the rules. Each rule carries a message for the person who reads the result, such as "An action has at most one owner." `imports/` carries any open vocabulary the ontology builds on, such as SKOS or PROV-O, so nothing has to be fetched. `examples/` holds sample records that must pass the rules and records with a planted fault that must fail them, which proves the rules catch what they claim to.

Skills that name the same ontology form a practice. Nothing else declares one: a shared ontology IRI is the whole agreement. Each skill carries its own copy, so either works when installed alone, and the validator fails any two skills that name the same version but carry different copies.

## Why this design?

Skill-O sits inside the Agent Skills format. The extra folder and the metadata keys are both things the Agent Skills specification already allows, so an app that has never heard of Skill-O loads the skill exactly as before, and an author adopts Skill-O one skill at a time.

The ontology travels in the skill, and no registry holds it. Installing the skill installs its ontology, the two are versioned together, and an app checks records offline with no service to call.

The rules are SHACL, and a SHACL engine applies them. An agent asked to check its own work makes the same guesses it made writing it. A SHACL check is deterministic and gives the same result in any engine, and its messages tell the agent exactly what to fix.

The terms form an ontology. A JSON schema describes the shape of one document; an ontology describes what things are and how they link, so records written by different skills join into one graph, and a term can be tied to an established open vocabulary, such as `prov:Person` from PROV-O, to mean what it means everywhere else.

The folder holds data only. Shapes are limited to SHACL Core, with no SPARQL, scripts or rules, and nothing is fetched from the network, so loading a skill's ontology cannot run anything.

## Get started

Read the [worked example](/worked-example/) and run it: it takes ten minutes and shows a check catching two faults an agent made. Then read the [specification](/specification/), look at the [examples](/examples/), and see how Skill-O relates to [each standard it uses](/standards/). Check your own skills with the reference validator:

```bash
pip install skill-o=={{validator}}
skill-o validate ./my-skills
skill-o check ./my-skills/record-meeting-actions records.ttl
```

Or let your AI app do it: [download the check-skill-o skill](/check/), which runs the validator, or reads the files where it cannot, and explains each fault in plain words.

## Releases

Each version of the specification, and each change to this site, with a summary of what changed. [CHANGELOG.md](CHANGELOG.md) gives every change in full. Within a major version, every skill that conforms to an earlier version conforms to a later one.

<!-- releases -->

## Open development

Skill-O is an open standard, published under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), with a reference validator under the [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0). It is developed in the open at [github.com/dromologue-ai/Skill-O](https://github.com/dromologue-ai/Skill-O). Suggest an addition or report a problem by [opening an issue](https://github.com/dromologue-ai/Skill-O/issues/new/choose), or propose a change to the text with a pull request. [How to contribute](/contribute/) explains both.

Skill-O was started by [Dromologue](https://dromologue.ai), whose skills marketplace [Dromopronto](https://dromopronto.ai) publishes and checks skills in this format. Skill-O belongs to no single app, and it is offered to the Agent Skills community as an extension anyone may adopt.
