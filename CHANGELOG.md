# Changelog

## 0.1 (draft), 11 December 2026

First public draft. A skill names its ontology in `metadata.ontology` and `metadata.ontology-version`, and may name the Skill-O version in `metadata.skill-o`. It carries the ontology in `ontology/ontology.ttl`, with any imports in `ontology/imports/` and example records in `ontology/examples/valid/` and `ontology/examples/invalid/`. Shapes are limited to SHACL Core. Skills naming the same ontology form a practice, and skills naming the same ontology and version must carry the same graph. Reference validator `skill-o` 0.1.0.
