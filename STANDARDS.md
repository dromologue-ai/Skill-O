---
title: Standards
description: The standards Skill-O implements (RDF, Turtle, OWL 2, SHACL, SKOS and open vocabularies) and the formats it targets, Agent Skills and AIP.
---

# Standards

> Skill-O defines no new data format. It implements W3C and IETF standards for what records mean and how they are checked, and carries them inside the formats agents already load, Agent Skills and AIP, changing none of them.

<figure class="diagram">
<img src="/standards.svg" width="960" height="830" alt="How the standards fit together, and what Skill-O adds: the standards Skill-O implements at the bottom, Skill-O in the middle, and the two target formats that carry it at the top. The picture is described in words below it.">
<figcaption>How the standards fit together, read from the bottom up. <a href="/standards.svg">Open the picture full size</a>.</figcaption>
</figure>

<details class="in-words">
<summary>The picture in words</summary>
<p>At the bottom are the standards Skill-O implements. RDF 1.1 is the data model, written in Turtle 1.1 for the ontology and in Turtle or JSON-LD 1.1 for records. OWL 2, SKOS and the open vocabularies (Dublin Core terms, PROV-O, FOAF, ORG, OWL-Time and schema.org) give the terms that say what data means, and each term is itself RDF. SHACL Core gives the shapes that say what a valid record looks like, and tests records that use those terms. Beside them, IRIs (RFC 3987) name every ontology and record, Semantic Versioning 2.0.0 gives each ontology its version, and RFC 2119 and RFC 8174 give the words MUST, SHOULD and MAY.</p>
<p>In the middle, Skill-O implements those standards as they stand and changes none of them. It adds three things: an ontology folder (<code>ontology.ttl</code> with the terms and shapes, <code>imports/</code> with only the outside terms it uses, <code>examples/</code> with records that must pass and fail); practices, where skills that name the same ontology IRI and major version read each other's records; and limits and a validator (SHACL Core only, no network, and the <code>skill-o validate</code> and <code>skill-o check</code> commands).</p>
<p>At the top are the two target formats that carry the same folder. An Agent Skills skill carries it as <code>ontology/</code> and names it with three metadata keys in <code>SKILL.md</code>; Agent Skills needs no change. An AIP procedure carries it as <code>references/ontology/</code>, named by its <code>owl:Ontology</code> header and <code>owl:versionInfo</code>, and can make the check a step; a small proposal would make this first-class.</p>
</details>

Skill-O draws on two kinds of standard. The first kind describes what data means and checks it: RDF, Turtle, OWL 2, SHACL, SKOS and the open vocabularies built on them, with Semantic Versioning and IRIs for names and versions. Skill-O implements these, and they are the substance of every ontology it carries. The second kind packages instructions for an agent. Skill-O treats these as target formats: it places its ontology folder inside them and asks nothing of them. [Agent Skills](https://agentskills.io) and [AIP](https://github.com/zach-blumenfeld/aip), the Agent Instruction Protocol, are the two targets today. Any other format that lets a package carry an extra folder and name it could become a target in the same way, and the ontology inside would not change.

## Standards Skill-O implements

| Standard | What Skill-O takes from it | Relationship |
|---|---|---|
| [RDF 1.1](https://www.w3.org/TR/rdf11-concepts/) | The data model: every term and record is a set of statements about IRIs | Builds on it |
| [Turtle 1.1](https://www.w3.org/TR/turtle/) | The file format of the ontology and its example records | Requires it, in UTF-8 |
| [OWL 2](https://www.w3.org/TR/owl2-overview/) | Classes, properties and the `owl:Ontology` header with its version | Builds on it |
| [SHACL](https://www.w3.org/TR/shacl/) | The shapes that say what a valid record looks like | Restricts it to SHACL Core, checked by SHACL-SHACL |
| [SKOS](https://www.w3.org/TR/skos-reference/) | Concept schemes for closed lists, and `skos:closeMatch` and `skos:exactMatch` for alignment | Reuses it |
| [Dublin Core terms](https://www.dublincore.org/specifications/dublin-core/dcmi-terms/), [PROV-O](https://www.w3.org/TR/prov-o/), [FOAF](http://xmlns.com/foaf/spec/), [ORG](https://www.w3.org/TR/vocab-org/), [OWL-Time](https://www.w3.org/TR/owl-time/), [schema.org](https://schema.org/) | Terms for titles, licences, provenance, people, organisations, time and common things | Reuses them in preference to new terms |
| [JSON-LD 1.1](https://www.w3.org/TR/json-ld11/) | A second way to write records | Allowed beside Turtle for records |
| [Semantic Versioning 2.0.0](https://semver.org/) | The form of `ontology-version` and `owl:versionInfo` | Requires it, judged by the effect on records |
| [IRIs (RFC 3987)](https://www.rfc-editor.org/rfc/rfc3987) | The name of each ontology and record | Requires absolute IRIs, with the scheme `https`, `http` or `urn` |
| [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119) and [RFC 8174](https://www.rfc-editor.org/rfc/rfc8174) | MUST, SHOULD and MAY | Uses them to state every rule |
| [ODRL 2.2](https://www.w3.org/TR/odrl-model/) | Policies that permit or prohibit a role from reading a class, a property, a classification or a context | Reuses its policy, permission, prohibition, assignee, target and action terms, read with deny by default |
| [RFC 2606](https://www.rfc-editor.org/rfc/rfc2606), [RFC 6761](https://www.rfc-editor.org/rfc/rfc6761) and [RFC 6963](https://www.rfc-editor.org/rfc/rfc6963) | Domain names reserved for examples and documentation | Asks that example records use them, so no real organisation's data reaches a published skill |

### RDF, Turtle and OWL 2

An ontology in Skill-O is an RDF graph. RDF names every kind of thing, every link and every record with an IRI, so two skills written by people who never met agree on a term when they use the same IRI, and on nothing else. Turtle is the text form of that graph that Skill-O requires, because a person can read it and every RDF library can parse it.

OWL 2 supplies the vocabulary for the terms: `owl:Class` for a kind of thing, `owl:ObjectProperty` and `owl:DatatypeProperty` for the links, and the `owl:Ontology` header that carries the ontology's IRI, its `owl:versionInfo` and its `owl:versionIRI`. Skill-O uses OWL to declare and describe terms. A skill may declare the type and label of a term it reuses, so the file reads on its own and stays within OWL 2 DL without importing the whole vocabulary. Nothing in Skill-O depends on a reasoner: the rules that records must meet are shapes, not OWL axioms.

### SHACL

OWL describes what a term means; SHACL says what a valid record looks like, and a SHACL engine reports each record that falls short, with a message for a person to read. That is the check that lets one skill rely on the records another wrote, and it needs no network and no model. Skill-O allows SHACL Core only. SHACL-SPARQL, SHACL rules and SHACL JavaScript are left out, because they run queries or code that the person loading a skill has not read. The shapes must themselves pass the SHACL shapes for SHACL, so a malformed shape is caught before it misjudges a record. Records are checked with the ontology beside them and no inference, unless the ontology asks for RDFS with SHACL's own `sh:entailment`; OWL reasoning is never applied, because engines differ in what it infers.

### SKOS and the open vocabularies

A skill should use an established term before defining its own. SKOS gives two things: concept schemes for closed lists, such as the statuses an action can have, with the shape naming the concepts in `sh:in`; and `skos:closeMatch` and `skos:exactMatch`, which let a skill align its own term with an outside one when it needs to keep its own. Dublin Core terms, PROV-O, FOAF, ORG, OWL-Time and schema.org cover titles, licences, provenance, people, organisations, time and common things. A skill can use such a term directly, specialise it with `rdfs:subClassOf` or `rdfs:subPropertyOf`, or align with it. When it imports one, it carries only the terms it uses, in `ontology/imports/`, so an app never needs the network to read the skill.

### Contexts, access and made-up examples

A skill may name the bounded context it works in, a `so:Context` that lists the classes and properties that apply there, so one ontology can serve many skills without each one reaching for all of it. Access is stated in ODRL 2.2: an `odrl:Set` policy beside the ontology permits or prohibits a role, the `odrl:assignee`, from the `odrl:read` or `odrl:use` action on a target, which may be a term, a classification that terms carry through `so:classification`, or a context. Skill-O reads policies with deny by default and lets a prohibition override a permission, and checks only that the skill's own examples keep to them. Enforcing them on live data is the job of the app or service that reads records for the skill, since a skill's instructions cannot stop a model reading what it is given. Example records should use the names that RFC 2606, RFC 6761 and RFC 6963 reserve for documentation, such as `example.org`, so a published skill never carries a real organisation's data.

### Versions, names and rules

Every ontology version is a Semantic Versioning 2.0.0 string, and the specification defines major, minor and patch by their effect on records: a change that can make a valid record invalid is major. Skills that name the same ontology IRI and the same major version form a practice and can read each other's records. Ontology IRIs must be absolute and use the `https`, `http` or `urn` scheme. The metadata keys sit in the YAML front matter that Agent Skills defines, as quoted strings. The specification states its rules with the RFC 2119 and RFC 8174 keywords, read only when written in capitals.

## Target formats

| Format | What Skill-O takes from it | Relationship |
|---|---|---|
| [Agent Skills](https://agentskills.io/specification) | The skill folder, `SKILL.md` and its `metadata` block | Extends it with an optional folder and six metadata keys; needs no change |
| [AIP](https://github.com/zach-blumenfeld/aip) | The procedure folder and its `references/` | Binds to it as it stands; a [proposal](https://github.com/zach-blumenfeld/aip/issues/39) would make the binding first-class |

A target format is a way of packaging instructions that agents already load, which Skill-O places its ontology folder inside. There are two today. Agent Skills packages instructions as a folder with a `SKILL.md`, and the agent reads them as prose. AIP packages a procedure as a folder with a `procedure.aip`: a script of typed steps that a runtime carries out, handing the agent only the steps that need judgement. The two answer different questions. Agent Skills says what the agent should know; AIP says in what order the work happens and what each step must produce. Neither says what the records passed between skills mean, which is the question Skill-O answers, so an ontology can sit in either.

The ontology folder is the same in both: `ontology.ttl` with the terms and shapes, `imports/` for the open vocabularies it builds on, and `examples/` for the records that must pass and fail. Only where the folder sits and how the skill names it differ.

### In an Agent Skills skill

The folder is `ontology/` at the top of the skill, and `SKILL.md` names the ontology in its metadata:

```
record-meeting-actions/
├── SKILL.md
└── ontology/
    ├── ontology.ttl
    ├── imports/
    └── examples/
```

```yaml
---
name: record-meeting-actions
description: Pull the actions out of meeting notes ...
metadata:
  ontology: "https://example.org/ns/actions#"
  ontology-version: "1.0.0"
  skill-o: "1.0"
---
```

The body of `SKILL.md` should point to the folder, so that an agent knows the terms are there, as in `Write the actions in Turtle, using the terms in [the ontology](ontology/ontology.ttl).` The [specification](/specification/) gives the rules in full.

The Agent Skills specification allows any extra folder and any string under `metadata`, so a Skill-O skill passes the reference validator, `agentskills validate`, and loads unchanged in an app that has never heard of Skill-O. **Agent Skills needs no change.** The [proposal to the Agent Skills community](https://github.com/dromologue-ai/Skill-O/blob/main/proposals/agent-skills.md) offers Skill-O as an optional convention and asks for nothing in the specification to change.

### In an AIP procedure

An AIP procedure folder may hold only `procedure.aip`, `references/`, `assets/` and `scripts/`, and AIP has no metadata block. So the ontology folder goes under `references/`, and the ontology names itself:

```
chase-open-actions/
├── procedure.aip
├── references/
│   └── ontology/
│       ├── ontology.ttl
│       ├── imports/
│       └── examples/
├── assets/
│   └── chase.md
└── scripts/
    └── check_records.py
```

The IRI is the `owl:Ontology` that `references/ontology/ontology.ttl` declares, and the version is its `owl:versionInfo`, which must be a semantic version. A procedure that carries `<https://example.org/ns/actions#>` 1.0.0 forms a practice with every Agent Skills skill that names the same ontology, and the validator checks that they carry the same graph.

The procedure points to the ontology with a `Use` line, and it can go further than a skill can. A skill asks the agent to check its records if it can; a procedure can make the check a step that the runtime carries out every time:

```
Execute check_records "Check the records against the SHACL shapes in the ontology." {
  Read records
  Run_Script scripts/check_records.py
  Use references/ontology/ontology.ttl ontology_reference
  Produce conforms: true_or_false "Whether the records meet every rule in the ontology."
          problems: string        "What the check reported, one line for each problem."
  Next_Step chase
}
```

The script runs `skill-o check` on the records and returns the result as typed state, so the next step, and anyone reading the run, can see whether the records held. The [whole procedure](https://github.com/dromologue-ai/Skill-O/tree/main/examples/aip/chase-open-actions) is in the examples. It has been checked with the Skill-O validator; it has not yet been run through AIP's own `aip validate`, and AIP's specification does not yet say whether a path under `references/` may name a subfolder, as `references/ontology/ontology.ttl` does.

AIP can carry Skill-O today without any change. Two small additions would make it a first-class part of AIP rather than a convention inside `references/`. A header clause, `Ontology "<iri>" "<version>"`, would let a runtime see which practice a procedure belongs to without parsing Turtle. And `aip export --skill`, which turns a procedure into an Agent Skills skill, could move `references/ontology/` to `ontology/` and write the three metadata keys, so the exported skill is a Skill-O skill too. **AIP would benefit from a small proposal**, drafted in [proposals/aip.md](https://github.com/dromologue-ai/Skill-O/blob/main/proposals/aip.md); it is a request, and nothing in Skill-O waits on it.

### Validating either

The reference validator finds both kinds in one pass. A folder with `SKILL.md` is checked as an Agent Skills skill; a folder with `procedure.aip` and no `SKILL.md` is checked as an AIP procedure:

```
$ skill-o validate examples
PRACTICE: <https://example.org/ns/actions#> major 1: chase-open-actions, chase-open-actions (AIP), record-meeting-actions
5 skill(s), 4 with an ontology: 0 error(s), 0 warning(s).
```

`skill-o check` takes either kind as the source of the shapes:

```
$ skill-o check examples/aip/chase-open-actions examples/worked-example/actions-a-week-later.ttl
<https://example.org/ns/actions#> 1.0.0: the records conform.
```

The validator checks only the ontology and how it is carried. AIP's own validator checks the procedure, and `agentskills validate` checks the skill.

## Licences

The specification is published under [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/) and the reference validator under the [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0). A skill's own ontology may carry any licence; the specification asks that `ontology.ttl` state it with `dcterms:license`.
