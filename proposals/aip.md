# Proposal to AIP

A draft for posting as an issue at https://github.com/zach-blumenfeld/aip/issues. AIP can carry a Skill-O ontology today without any change; this asks for two small additions that would let a runtime and the skill exporter recognise one.

---

**Title:** Naming the ontology a procedure's records use

Procedures that work on the same records need to mean the same thing by them. One procedure writes the actions agreed in a meeting; another, a week later, reads them and drafts reminders. AIP already makes the second procedure's steps typed and checkable, but the records passed between the two procedures are strings whose meaning each procedure settles in its own prompts.

[Skill-O](https://skill-ontology.ai) is an open format for carrying an ontology with a skill: terms in OWL, rules as SHACL shapes, both in Turtle, with example records that must pass and fail. It was written for Agent Skills, and it fits in an AIP procedure as it stands. The ontology folder goes in `references/ontology/`, a `Use references/ontology/ontology.ttl` line points to it, and an `Execute` step runs the SHACL check as a script and produces `conforms: true_or_false`, so the runtime enforces the check rather than the agent remembering it. A complete example is at https://github.com/dromologue-ai/skill-ontology/tree/main/examples/aip/chase-open-actions, and the binding is described at https://skill-ontology.ai/formats/.

Because AIP has no metadata, the procedure's ontology is found by parsing `references/ontology/ontology.ttl`. Two additions would make it visible to AIP itself:

1. **An optional header clause**, `Ontology "<iri>" "<version>"`, after `Requires`. The compiler would check that `references/ontology/ontology.ttl` exists and, if it chooses, that it declares that IRI and version. A runtime or catalogue could then group procedures that share an ontology without reading Turtle.
2. **Skill export.** `aip export --skill` could copy `references/ontology/` to `ontology/` and write `ontology`, `ontology-version` and `skill-o` under `metadata`, beside the `aip-procedure`, `aip-bundle` and `aip-language` keys it writes now, so an exported procedure is a valid Skill-O skill.

We would value your view on two questions:

1. Do paths under `references/` with subfolders, such as `references/ontology/ontology.ttl`, satisfy the `missing_file` check? The specification says files must exist "under" `references/`, which we read as allowing them.
2. Would you prefer the ontology clause in the header, or as a named string with a reserved name, which needs no grammar change?

Skill-O's specification is CC BY 4.0 and its validator Apache 2.0. Issues and pull requests at https://github.com/dromologue-ai/skill-ontology are open to anyone.
