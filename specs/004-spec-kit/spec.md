# Feature specification: Spec Kit, traceability and the spec gate

Feature 004. Status: implemented, 13 December 2026.

## Why

All code development in every Dromologue repository has a GitHub Spec Kit specification kept current with its tests (the owner\'s rule, 13 December 2026). `tools/spec_trace.py` makes that checkable here.

## Requirements

- **SK-01** Every feature has `specs/NNN-name/spec.md`, `plan.md` and `tasks.md`, and the constitution is `.specify/memory/constitution.md`.
- **SK-02** `python tools/spec_trace.py trace --write` writes `specs/TRACEABILITY.md` from the requirements and the tests that cite them, or the specification\'s acceptance table that names them; it is never edited by hand.
- **SK-03** `python tools/spec_trace.py trace` fails on a requirement no test cites that is not listed with a reason in `.specify/untraced.txt`, on a listed gap a test now cites, and on a stale matrix.
- **SK-04** `python tools/spec_trace.py gate BASE HEAD` fails on a pushed commit that changes the validator, the site build, the tools or the workflows without changing `specs/` (or `.specify/`) and a test. The Check workflow runs it on pushes to `main`, with the trace check and the script\'s self-test.

## Acceptance evidence

`tests/test_spec_kit.py` runs the script\'s self-test, which plants each defect in a throwaway repository, checks every feature has its three files, and checks this repository\'s own traceability.
