---
title: Examples
description: Skill-O examples: a plain skill, a skill with its own ontology, two skills that share one, and an AIP procedure.
---

# Examples

> Four examples, each complete and ready to copy. The validator's tests run on all of them, and the [worked example](/worked-example/) runs the shared ontology end to end.

All three are in the [examples folder](https://github.com/dromologue-ai/skill-ontology/tree/main/examples) of the repository. The organisations, people and IRIs under `example.org` are fictional.

## A plain skill

[`write-a-thank-you-note`](https://github.com/dromologue-ai/skill-ontology/tree/main/examples/plain-skill/write-a-thank-you-note) names no ontology and has no `ontology/` folder. Skill-O asks nothing of it, and the validator passes it. Most skills are like this, and they need not change.

## A skill with its own ontology

[`log-decisions`](https://github.com/dromologue-ai/skill-ontology/tree/main/examples/one-skill/log-decisions) keeps a log of decisions. Its ontology, `https://example.org/ns/decisions#` version 1.0.0, defines a decision, who made it, when and why, and which earlier decision it replaces. It reuses `prov:Person` from PROV-O by its IRI and specialises `prov:wasAttributedTo` rather than redefining it.

One shape states the rules: a decision says what was decided, names exactly one person who made it, and has at most one date. `examples/valid/venue.ttl` meets them. `examples/invalid/` holds two planted faults, a decision with two deciders and a decision with none, and each must fail.

```
log-decisions/
├── SKILL.md
└── ontology/
    ├── ontology.ttl
    └── examples/
        ├── valid/venue.ttl
        └── invalid/
            ├── no-decider.ttl
            └── two-deciders.ttl
```

## Two skills that share an ontology

[`record-meeting-actions`](https://github.com/dromologue-ai/skill-ontology/tree/main/examples/practice/record-meeting-actions) writes the actions agreed in a meeting. [`chase-open-actions`](https://github.com/dromologue-ai/skill-ontology/tree/main/examples/practice/chase-open-actions) reads them later and drafts the reminders. Both name `https://example.org/ns/actions#` version 1.0.0, so together they form a practice, and the validator reports them as one.

The ontology imports SKOS, carried as a small module in `ontology/imports/skos.ttl`, and uses it for the list of statuses an action can have: open, done or dropped. The shape refuses any other status, and `examples/invalid/unknown-status.ttl` proves it.

Each skill carries its own copy of the ontology, so either works when installed alone. The validator checks that the two copies hold the same graph; if one drifts, it fails until that skill raises its version.

```bash
$ skill-o validate examples
PRACTICE: <https://example.org/ns/actions#> major 1: chase-open-actions, record-meeting-actions
4 skill(s), 3 with an ontology: 0 error(s), 0 warning(s).
```

## The same skill as an AIP procedure

[`chase-open-actions`](https://github.com/dromologue-ai/skill-ontology/tree/main/examples/aip/chase-open-actions) under `examples/aip/` is the chasing skill written as an [AIP](https://github.com/zach-blumenfeld/aip) procedure. It carries the same ontology in `references/ontology/`, so the validator counts it in the same practice, and it checks the records in an `Execute` step that runs `scripts/check_records.py`. [Agent Skills and AIP](/formats/) explains the layout.
