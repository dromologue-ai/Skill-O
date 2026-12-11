# Skill-O

An open format for carrying an ontology inside an [Agent Skills](https://agentskills.io) skill, so that skills can share records and an app can check them.

Read it at **https://skill-ontology.ai**.

A Skill-O skill is an ordinary Agent Skills skill with an `ontology/` folder, holding its terms in OWL and its rules as SHACL shapes in Turtle, and three lines of metadata in `SKILL.md`:

```yaml
metadata:
  ontology: "https://example.org/ns/actions#"
  ontology-version: "1.0.0"
  skill-o: "0.1"
```

Skills that name the same ontology form a practice and can read each other's records. An app that knows nothing about Skill-O loads the skill unchanged.

## What is here

| Path | What it holds |
|---|---|
| [`SPECIFICATION.md`](SPECIFICATION.md) | The specification, the one source the site renders. |
| [`examples/`](examples) | A plain skill, a skill with its own ontology, and two skills sharing one. |
| [`src/skill_o/`](src/skill_o) | The reference validator. |
| [`tests/`](tests) | One test for each rule, each with a planted fault the validator must catch. |
| [`site/`](site) | The pages and build script for skill-ontology.ai. |
| [`PROPOSAL.md`](PROPOSAL.md) | The proposal offering Skill-O to the Agent Skills community. |

## Validate your skills

```bash
pip install skill-o
skill-o validate path/to/skills
```

Until the package is published, install it from this repository with `pip install git+https://github.com/dromologue-ai/skill-ontology`.

## Contribute

Suggest an addition or report a problem by [opening an issue](https://github.com/dromologue-ai/skill-ontology/issues/new/choose); propose a change with a pull request. [CONTRIBUTING.md](CONTRIBUTING.md) explains how.

## Licence

The specification, the site text and the examples are published under [CC BY 4.0](LICENSE). The validator and the site build script are published under the [Apache License 2.0](LICENSE-APACHE).
