# Skill-O constitution

Version 1.0.0, 13 December 2026.

1. The standard has one source. `SPECIFICATION.md` states every rule; the site renders it and the validator checks it, and neither holds a copy.
2. Skill-O stays a strict extension of the Agent Skills specification. Nothing it asks may make a skill invalid under Agent Skills.
3. Every rule the validator checks has a test that shows it passing on the examples and failing on a planted fault.
4. A skill carries what it needs: the validator fetches nothing, and treats an ontology as data, never instruction.
5. Releases come from the cloud only, through Trusted Publishing, with no stored token; the package version and `skill_o.__version__` agree.
6. Spec-driven development. Code is developed from GitHub Spec Kit specifications: this constitution, and `specs/NNN-name/spec.md`, `plan.md` and `tasks.md` for each feature. A change to the code changes its specification and its tests in the same commit. Every requirement is cited by a test or listed with its reason in `.specify/untraced.txt`; `specs/TRACEABILITY.md`, generated, shows which. The Check workflow refuses a pushed commit that changes code without its specification and a test.
7. Plain British English, in the simplest words that carry the point.
