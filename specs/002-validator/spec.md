# Feature specification: the reference validator

Feature 002. Status: implemented; this specification was written on 13 December 2026 from the validator as built (1.0.0).

## Why

[`SPECIFICATION.md`](../../SPECIFICATION.md) is the standard and its one source. The reference validator, `skill-o` in `src/skill_o/`, checks a skill or an AIP procedure against it. This specification states what the validator checks, so each check is traced to the test that shows it passing on the examples and failing on a planted fault, as [CONTRIBUTING.md](../../CONTRIBUTING.md) asks of every rule. It restates no rule of the standard; each requirement names the check.

## Requirements

- **V-01** A skill folder with an `ontology/` folder but no `ontology` metadata key is refused; a plain skill (no key, no folder) needs nothing.
- **V-02** `ontology` is an absolute `https`, `http` or `urn` IRI.
- **V-03** `ontology` equals, character for character, the IRI `ontology/ontology.ttl` declares as its `owl:Ontology`.
- **V-04** `ontology-version` is required, is a quoted string and is a semantic version.
- **V-05** `ontology-version` equals the ontology's `owl:versionInfo`.
- **V-06** `skill-o`, when present, names a released or draft version of Skill-O; an unknown one is refused.
- **V-07** A skill that names an ontology but carries no `ontology/` folder draws a warning.
- **V-08** `ontology/ontology.ttl` is valid Turtle.
- **V-09** `ontology/` holds only `.ttl` and `.md` files, in the subfolders `imports/` and `examples/` only.
- **V-10** A file at the top of `ontology/` other than `ontology.ttl` declares at most one `owl:Ontology`, an extension; until 1.3.0 none might declare one.
- **V-11** Every `owl:imports` names an ontology a file in the folder declares, in `imports/` or at the top; nothing is fetched.
- **V-12** Shapes use SHACL Core only; SPARQL-based constraints are refused.
- **V-13** Shapes are valid SHACL by the SHACL shapes for SHACL.
- **V-14** Records in `examples/valid/` conform to the shapes.
- **V-15** Records in `examples/invalid/` draw at least one result, of any severity.
- **V-16** An invalid example that names shapes with `so:breaks` breaks those shapes, at any severity, and violates no other; from 1.2.0 another shape's warning or information is not counted.
- **V-17** The ontology's own terms carry labels and comments.
- **V-18** Axioms added to another vocabulary's terms are flagged.
- **V-19** An ontology with no shapes draws a warning.
- **V-20** The SKILL.md body points to the ontology, or a warning says it does not.
- **V-21** Skills naming the same ontology and version carry isomorphic ontologies (a practice); a drifted copy is refused, and a raised version keeps the practice.
- **V-22** `skill-o validate` fails when it finds no skill, and the library API checks skills held in memory.
- **V-23** An AIP procedure keeps its ontology under `references/ontology/`, gives its version in the ontology, joins the practice of its ontology, fails when it drifts, and should point to its ontology.
- **V-24** `skill-o check SKILL RECORDS` reports each result and exits 1 when the records do not conform and 2 when the skill carries no usable ontology.
- **V-25** An `ontology/` folder over 512 KB draws a warning.
- **V-26** `skill-o: "1.1"` is accepted (added in 1.1.0).
- **V-27** An ontology with no concept scheme of its own and no class placed in a concept draws advice that it carries no taxonomy; advice never fails validation, even with `--strict`, and the summary counts it.
- **V-28** Each of the ontology's own classes that names no concept with `dcterms:subject` or a sub-property of it, and specialises no class of the ontology's own that does, is named in advice.
- **V-29** A value a class names with `dcterms:subject`, or a sub-property of it, that is not a declared `skos:Concept` draws a warning.
- **V-30** Records, and the examples, are checked with the ontology and its imports in the data graph beside them, so a shape may use a fact the ontology states, such as the scheme a concept is in (added in 1.2.0).
- **V-31** An ontology that states `sh:entailment <http://www.w3.org/ns/entailment/RDFS>` is checked with RDFS inference, and one that does not with none; `sh:entailment` naming any other regime is refused (added in 1.2.0).
- **V-32** `skill-o: "1.2"` is accepted (added in 1.2.0).
- **V-33** The JSON summary of `skill-o validate` gives the number of skills as `skill_count`, keeping `skills` as its older name until 2.0, and the specification's Validation section documents every field (added in 1.2.0).
- **V-34** The ontology folder may hold any number of extensions beside `ontology.ttl`. Each has an IRI of its own, unlike the skill's ontology and every other in the folder, and exactly one semantic `owl:versionInfo`; one that does not import the skill's ontology draws a warning; its own terms are held to V-17; its shapes apply to examples and records (added in 1.3.0).
- **V-35** The practice comparison (V-21) leaves extensions out, with any import only they need, so a skill that extends a shared ontology stays in its practice; skills carrying the same extension at the same version carry isomorphic graphs for it (added in 1.3.0).
- **V-36** `skill-o: "1.3"` is accepted (added in 1.3.0).
- **V-37** `skill-o: "1.4"` is accepted, and every skill that conforms to 1.3 conforms to 1.4 (added in 1.4.0).
- **V-38** The metadata keys `context` and `access-role` are strings holding absolute IRIs, and a plain skill that sets either is refused; `requires` is a string of skill names separated by commas, each a valid Agent Skills name of at most 64 characters, and a skill that requires itself is refused (added in 1.4.0).
- **V-39** A `so:Context` includes, through `so:includes`, only classes and properties the ontology or its extensions declare, and `metadata.context` names a context declared there; a context that includes no class draws a warning (added in 1.4.0).
- **V-40** A valid example of a skill that names a context holds only records whose classes and properties the context includes, directly or through a broader class or property; an invalid example that names `so:ContextRule` in `so:breaks` must hold such a record (added in 1.4.0).
- **V-41** `so:classification` names a SKOS concept; once any class the skill owns carries a classification, through itself or a broader class, every class it owns should, or the validator warns (added in 1.4.0).
- **V-42** An ODRL policy in the ontology folder names as targets only declared terms, classifications or contexts, and `metadata.access-role` names a role that some permission in the folder grants; otherwise the skill is refused (added in 1.4.0).
- **V-43** A valid example holds only what the skill's role may read: a class not permitted is refused, a prohibition overrides a permission, and a property is read with its record unless it is named or classified itself; an invalid example that names `so:AccessRule` must hold something the role may not read (added in 1.4.0).
- **V-44** `skill-o check` reports records outside the skill's context or its role's reach as violations and exits 1 (added in 1.4.0).
- **V-45** Among the skills validated together, a required skill that is absent draws advice, one that names the same ontology at another major version is refused, and a circle of requirements draws a warning (added in 1.4.0).
- **V-46** An example that names an IRI host, a mailbox or a telephone number that looks real, rather than a reserved name under RFC 2606, RFC 6761 or RFC 6963, draws a warning, so it fails only with `--strict` (added in 1.4.0).

## Acceptance evidence

Each test copies an example from `examples/`, plants one fault and reads the finding.

| Requirement | Tests |
|---|---|
| V-01 | `tests/test_validate.py` (test_folder_without_metadata_is_refused, test_a_plain_skill_needs_nothing) |
| V-02 | `tests/test_validate.py` (test_ontology_must_be_an_iri) |
| V-03 | `tests/test_validate.py` (test_iri_must_match_the_declared_ontology) |
| V-04 | `tests/test_validate.py` (test_version_is_required, test_unquoted_version_is_refused, test_version_must_be_semantic) |
| V-05 | `tests/test_validate.py` (test_version_must_match_version_info) |
| V-06 | `tests/test_validate.py` (test_unknown_spec_version_is_refused, test_released_and_draft_spec_versions_are_accepted) |
| V-07 | `tests/test_validate.py` (test_missing_folder_is_a_warning) |
| V-08 | `tests/test_validate.py` (test_bad_turtle_is_refused) |
| V-09 | `tests/test_validate.py` (test_scripts_and_other_files_are_refused) |
| V-10 | `tests/test_validate.py` (test_an_ontology_from_elsewhere_at_the_top_level_is_caught, test_an_extension_needs_an_iri_and_a_version_of_its_own) |
| V-11 | `tests/test_validate.py` (test_imports_must_be_carried) |
| V-12 | `tests/test_validate.py` (test_sparql_constraints_are_refused) |
| V-13 | `tests/test_validate.py` (test_malformed_shapes_are_refused) |
| V-14 | `tests/test_validate.py` (test_a_valid_example_must_conform) |
| V-15 | `tests/test_validate.py` (test_an_invalid_example_must_be_caught, test_a_fault_caught_only_as_a_warning_still_counts) |
| V-16 | `tests/test_validate.py` (test_an_invalid_example_must_break_the_shape_it_names, test_a_warning_beside_the_named_fault_is_not_a_second_fault) |
| V-17 | `tests/test_validate.py` (test_terms_need_labels_and_comments) |
| V-18 | `tests/test_validate.py` (test_changing_another_vocabulary_is_flagged) |
| V-19 | `tests/test_validate.py` (test_no_shapes_is_a_warning) |
| V-20 | `tests/test_validate.py` (test_body_should_point_to_the_ontology) |
| V-21 | `tests/test_validate.py` (test_examples_conform_and_the_practice_is_found, test_a_drifted_copy_is_refused, test_a_raised_version_keeps_the_practice) |
| V-22 | `tests/test_validate.py` (test_nothing_found_fails, test_skills_held_in_memory_are_checked) |
| V-23 | `tests/test_validate.py` (test_an_aip_procedure_joins_the_practice_of_its_ontology, test_an_aip_procedure_must_give_its_version_in_the_ontology, test_an_aip_procedure_keeps_the_ontology_under_references, test_an_aip_procedure_that_drifts_from_its_practice_fails, test_an_aip_procedure_should_point_to_its_ontology) |
| V-24 | `tests/test_validate.py` (test_the_first_draft_fails_with_both_faults, test_the_fixed_records_conform_for_both_skills_and_the_aip_procedure, test_records_cannot_be_checked_against_a_plain_skill) |
| V-25 | `tests/test_validate.py` (test_an_ontology_folder_over_512_kb_is_a_warning) |
| V-26 | `tests/test_validate.py` (test_released_and_draft_spec_versions_are_accepted) |
| V-27 | `tests/test_validate.py` (test_an_ontology_without_a_taxonomy_draws_advice_that_never_fails, test_a_skill_with_a_taxonomy_draws_no_advice) |
| V-28 | `tests/test_validate.py` (test_a_class_with_no_place_in_the_taxonomy_is_named, test_a_sub_property_of_subject_places_a_class) |
| V-29 | `tests/test_validate.py` (test_a_class_placed_in_something_not_a_concept_is_a_warning) |
| V-30 | `tests/test_validate.py` (test_a_shape_may_use_a_fact_the_ontology_states) |
| V-31 | `tests/test_validate.py` (test_an_ontology_may_ask_for_rdfs_entailment, test_only_rdfs_entailment_is_allowed) |
| V-32 | `tests/test_validate.py` (test_released_and_draft_spec_versions_are_accepted) |
| V-33 | `tests/test_validate.py` (test_the_json_summary_counts_skills_as_skill_count) |
| V-34 | `tests/test_validate.py` (test_an_ontology_folder_may_hold_several_extensions, test_an_extension_needs_an_iri_and_a_version_of_its_own, test_an_extension_should_import_what_it_extends_and_label_its_terms, test_records_are_checked_against_the_extensions_shapes, test_an_ontology_from_elsewhere_at_the_top_level_is_caught) |
| V-35 | `tests/test_validate.py` (test_an_extension_keeps_the_skill_in_its_practice, test_a_drifted_extension_is_refused) |
| V-36 | `tests/test_validate.py` (test_released_and_draft_spec_versions_are_accepted) |
| V-37 | `tests/test_contexts_and_access.py` (test_the_practice_conforms_and_1_4_is_accepted), `tests/test_validate.py` (test_released_and_draft_spec_versions_are_accepted, test_examples_conform_and_the_practice_is_found) |
| V-38 | `tests/test_contexts_and_access.py` (test_new_keys_must_be_iris_and_need_an_ontology, test_requires_lists_skill_names) |
| V-39 | `tests/test_contexts_and_access.py` (test_a_context_names_declared_terms_and_the_skill_a_declared_context, test_a_context_with_no_class_is_a_warning) |
| V-40 | `tests/test_contexts_and_access.py` (test_a_valid_example_must_stay_in_its_context, test_an_invalid_example_must_break_the_context_it_names) |
| V-41 | `tests/test_contexts_and_access.py` (test_a_classification_is_a_concept_and_covers_every_class) |
| V-42 | `tests/test_contexts_and_access.py` (test_a_policy_names_declared_targets_and_grants_the_role_something) |
| V-43 | `tests/test_contexts_and_access.py` (test_a_valid_example_must_be_readable_by_the_role, test_an_invalid_example_must_break_the_access_it_names) |
| V-44 | `tests/test_contexts_and_access.py` (test_check_refuses_records_outside_the_context_or_the_role) |
| V-45 | `tests/test_contexts_and_access.py` (test_required_skills_share_the_ontology_and_are_reported) |
| V-46 | `tests/test_contexts_and_access.py` (test_examples_hold_only_made_up_data) |
