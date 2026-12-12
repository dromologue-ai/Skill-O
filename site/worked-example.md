---
title: Worked example
description: Run Skill-O end to end: two skills share an ontology, an agent's records fail a check, the fixed records pass, and a changed ontology is caught.
---

# Worked example

> Two skills share one ontology. An agent writes records from a meeting, the check catches two faults, the fixed records pass, and a changed ontology is caught before it reaches anyone.

Every command on this page runs on the files in the [repository](https://github.com/dromologue-ai/Skill-O), and the output shown is what they print. The repository's checks run the same commands on every change, so this page cannot fall out of step with the code without a check failing. The committee, its members and the IRIs under `example.org` are fictional.

## What you need

Python 3.11 or later and Git. Clone the repository and install the reference validator into a virtual environment:

```bash
git clone https://github.com/dromologue-ai/Skill-O.git
cd Skill-O
python3 -m venv .venv
. .venv/bin/activate
pip install -e .
```

## 1. Two skills that share records

[`record-meeting-actions`](https://github.com/dromologue-ai/Skill-O/tree/main/examples/practice/record-meeting-actions) reads a meeting's notes and writes down the actions agreed. [`chase-open-actions`](https://github.com/dromologue-ai/Skill-O/tree/main/examples/practice/chase-open-actions) reads those records a week later and drafts the reminders. The second skill is only as good as the records the first one writes, so both carry the same ontology, `https://example.org/ns/actions#` version 1.0.0, and both name it in `SKILL.md`:

```yaml
metadata:
  ontology: "https://example.org/ns/actions#"
  ontology-version: "1.0.0"
  skill-o: "0.1"
```

The ontology, in `ontology/ontology.ttl`, defines a meeting, an action, its owner, its due date and its status. Its rules are one SHACL shape, `act:ActionShape`, which says that an action says what is to be done, was agreed in exactly one meeting, has at most one owner and one due date, and is open, done or dropped. Each rule carries the message a person reads when a record breaks it.

Check that both skills, and the other examples, are well formed:

```
$ skill-o validate examples
PRACTICE: <https://example.org/ns/actions#> major 1: chase-open-actions, chase-open-actions (AIP), record-meeting-actions
5 skill(s), 4 with an ontology: 0 error(s), 0 warning(s).
```

The validator has found that three of the examples name the same ontology, and it reports them as one practice. One of the three is the same chasing skill written as an AIP procedure, which the [standards](/standards/) page explains.

## 2. The meeting

[`examples/worked-example/notes.md`](https://github.com/dromologue-ai/Skill-O/blob/main/examples/worked-example/notes.md) holds the notes of a committee meeting. Tom agreed to get quotes for the leaking water troughs by 17 December, and the notes add that Dev might know a plumber. Esther agreed to book the hall for the seed swap. Someone should write to the council about unused land, but nobody took it on. Sam agreed to cut spare keys.

## 3. The first draft fails the check

Given those notes, an agent following `record-meeting-actions` wrote [`actions-first-draft.ttl`](https://github.com/dromologue-ai/Skill-O/blob/main/examples/worked-example/actions-first-draft.ttl). It reads well, and it holds two faults that a person skimming it would likely miss. Dev is recorded as a second owner of the troughs action, because the notes mention him beside it. The letter to the council has the status `"unassigned"`, a value the agent made up because the notes gave it nothing to use.

Check the draft against the shapes the skill carries:

```
$ skill-o check examples/practice/record-meeting-actions examples/worked-example/actions-first-draft.ttl
VIOLATION: :council act:status: An action is open, done or dropped.
VIOLATION: :troughs act:owner: An action has at most one owner. Leave the owner out if the notes do not say.
<https://example.org/ns/actions#> 1.0.0: 2 violation(s).
```

The command exits with status 1. The check needs no network and no model: it is the SHACL standard applied to the records, so any SHACL engine gives the same answer.

## 4. The fixed records pass

The skill tells the agent to fix what the check reports. Tom alone owns the troughs action. The letter to the council comes out altogether, because the skill says that work nobody accepted is not an action, and that the agent should ask who owns it instead. The result is [`actions.ttl`](https://github.com/dromologue-ai/Skill-O/blob/main/examples/worked-example/actions.ttl):

```
$ skill-o check examples/practice/record-meeting-actions examples/worked-example/actions.ttl
<https://example.org/ns/actions#> 1.0.0: the records conform.
```

## 5. The second skill reads them

A week later `chase-open-actions` lists what is overdue and drafts a message to each owner. When Sam says the keys are cut, it marks that action `act:done` and keeps its identifier, giving [`actions-a-week-later.ttl`](https://github.com/dromologue-ai/Skill-O/blob/main/examples/worked-example/actions-a-week-later.ttl). The chasing skill checks against its own copy of the same ontology, and the records still conform:

```
$ skill-o check examples/practice/chase-open-actions examples/worked-example/actions-a-week-later.ttl
<https://example.org/ns/actions#> 1.0.0: the records conform.
```

Neither skill had to know how the other was written. They agreed on what an action is because they carry the same ontology, and the check holds each of them to it.

## 6. A changed ontology is caught

Suppose the author of `chase-open-actions` adds a fourth status, blocked, to their copy of the ontology and forgets to raise its version. Records marked blocked would then fail the recording skill's check, and nobody would know why. The validator catches the change before either skill is published. Copy the skills, make that edit, and validate:

```bash
cp -r examples/practice /tmp/practice
```

In `/tmp/practice/chase-open-actions/ontology/ontology.ttl`, add `act:blocked` to the status scheme and to the shape's `sh:in` list, then run:

```
$ skill-o validate /tmp/practice
ERROR: /tmp/practice/record-meeting-actions: carries a different <https://example.org/ns/actions#> 1.0.0 from /tmp/practice/chase-open-actions; skills that name the same ontology and version must carry the same graph (raise the version if it changed)
PRACTICE: <https://example.org/ns/actions#> major 1: chase-open-actions, record-meeting-actions
2 skill(s), 2 with an ontology: 1 error(s), 0 warning(s).
```

Raise the changed skill to 1.1.0, in `metadata.ontology-version` and in `owl:versionInfo`, and the validator passes again. A new status is a minor change, so the two skills still form one practice, and the version numbers now say which of them knows about blocked actions.

## See it in ProntoView

[Open the worked example in ProntoView](/viewer/) to look at the ontology and the three sets of records as a graph and as tables, without installing anything. The page holds only this example: the meeting actions ontology, the first draft, the fixed records and the records a week later. Choose the first draft and run the check, and ProntoView lists the same two faults that `skill-o check` reported in step 3, with the messages from the shape. The files on the page are read-only; to change them, download ProntoView and open them on your own machine.

[ProntoView](https://dromopronto.ai/prontoview) is an open-source viewer and editor for ontologies, taxonomies and the data mapped onto them, published under the Apache License 2.0. [Download it from its releases page](https://github.com/dromologue-ai/prontoview/releases), then open the same files:

```bash
pip install https://github.com/dromologue-ai/prontoview/releases/download/v0.12.0/prontoview-0.12.0-py3-none-any.whl
prontoview serve examples/practice/record-meeting-actions/ontology/ontology.ttl \
  examples/worked-example/actions-first-draft.ttl \
  --map actions-first-draft.ttl=ontology.ttl
```

## 7. Any app still loads the skills

Skill-O adds a folder and three metadata keys, both of which the Agent Skills specification allows, so the reference Agent Skills validator accepts every example unchanged:

```
$ pip install skills-ref
$ agentskills validate examples/practice/record-meeting-actions
Valid skill: examples/practice/record-meeting-actions
```

## Try it with your own agent

Copy the two skills from `examples/practice/` into the folder your app loads skills from (for Claude Code, `~/.claude/skills/`). Give the agent `examples/worked-example/notes.md` and ask it to write up the actions. Its records will differ from the ones on this page, since agents differ, and that is the point of the check: run `skill-o check` on whatever it writes, and the result tells you whether the next skill can rely on it.
