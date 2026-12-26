# Proposal to the Agent Skills community

Posted on 12 December 2026 as [discussion 711](https://github.com/agentskills/agentskills/discussions/711), when Skill-O was the 0.1 draft. The text below is as posted. It asks for nothing to change in the Agent Skills specification.

---

**Title:** Skill-O: an optional convention for skills that carry an ontology

Skills that help with the same work often need to exchange records. One skill pulls the actions out of a meeting's notes; another, a week later, reads those actions and drafts the reminders. For that to work, both skills have to mean the same thing by an action, its owner and its due date, and the second has to be able to tell when the first wrote something malformed. Today each skill describes its records in prose, and every pair of skills that share records settles the meaning privately, if at all.

[Skill-O](https://skill-ontology.ai) is a small convention that lets a skill carry an ontology for its records, written in W3C standards (OWL for the terms, SHACL for the rules, Turtle as the file format), entirely inside what the Agent Skills specification already allows:

```
record-meeting-actions/
├── SKILL.md
└── ontology/
    ├── ontology.ttl      # terms and SHACL shapes
    ├── imports/          # any open vocabulary it builds on, carried locally
    └── examples/         # records that must pass, and planted faults that must fail
```

```yaml
metadata:
  ontology: "https://example.org/ns/actions#"
  ontology-version: "1.0.0"
  skill-o: "0.1"
```

The extra folder sits alongside `scripts/`, `references/` and `assets/`, and the three keys are string values under `metadata`, so a Skill-O skill passes `skills-ref validate` and loads unchanged in any app that knows nothing about ontologies. An app that does know can read the terms when the task calls for them, check records against the shapes, and recognise that two skills naming the same ontology IRI form a group whose records interoperate. The folder holds data only: SHACL Core, no SPARQL or JavaScript, and nothing fetched from the network.

The draft specification, a reference validator with a test for each rule, and three worked examples (a plain skill, a skill with its own ontology, two skills sharing one) are at https://github.com/dromologue-ai/Skill-O under CC BY 4.0 and Apache 2.0. Dromopronto (https://dromopronto.ai), a skills marketplace, already publishes and checks skills in this form.

We would value the community's view on three questions:

1. Is `ontology/` a reasonable folder name, or would maintainers prefer such files under `assets/`?
2. Would a short note in the Agent Skills documentation, pointing to optional conventions like this one, be welcome?
3. Are the `metadata` key names (`ontology`, `ontology-version`, `skill-o`) unique enough, given the specification's advice that keys be "reasonably unique to avoid accidental conflicts"?

Issues and pull requests on the Skill-O repository are open to anyone.
