# Changelog

## 1.4, 20 December 2026

**In short:** a skill may name the bounded context it works in, the role it acts as and the skills it calls, and its examples should hold only made-up data. Reference validator 1.4.0.

Three optional metadata keys arrive. `context` names a `so:Context` declared in the ontology, which lists through `so:includes` the classes and properties that apply in one part of the business, so many skills can share one ontology while each works in its own part of it; a valid example must stay inside the context, and an invalid one may name `so:ContextRule` in `so:breaks`. `access-role` names the role the skill acts as, and ODRL 2.2 policies beside the ontology say what each role may read, by term, by a classification that terms carry through `so:classification`, or by context, with deny by default and a prohibition overriding a permission; a valid example must be readable by the role, and an invalid one may name `so:AccessRule`. The specification says that the app or service reading records for the skill enforces the policy, and `skill-o check` reports records outside a skill's context or role as violations. `requires` lists the skills a skill calls: the validator advises when one is missing from the set it checks, refuses one that names the same ontology at another major version, and warns of a circle. Finally, example records should use the names RFC 2606, RFC 6761 and RFC 6963 reserve for documentation, and the validator warns of real-looking addresses, mailboxes and telephone numbers, so `--strict` fails on them. A new example practice, `examples/contexts-and-access`, shows all of it. The requirements bind only skills that use the new keys and the rest are recommendations, so every skill that conforms to 1.3 conforms to 1.4. Reference validator 1.4.0 checks all of it and accepts `skill-o: "1.4"`; the `check-skill-o` skill now pins it.

## Site, 19 December 2026

**In short:** the front page no longer lists every release; the current release links to this changelog instead.

The Releases section at the foot of the overview is gone. The panel at the top still shows the current release, its date, its summary and the validator that goes with it, and its link to what changed in each version now opens this changelog. Every entry still opens with an **In short:** line, which the panel shows for the current release. No rule of the specification changes.

## 1.3, 19 December 2026

**In short:** the ontology folder may hold as many extensions as a skill needs beside `ontology.ttl`, such as `extension.ttl`, each an ontology of its own that builds on the skill's. Reference validator 1.3.0.

Until now only `ontology.ttl` could declare an `owl:Ontology` at the top of `ontology/`, so a person who wanted to add terms to a shared ontology for one skill had either to change the shared copy, and leave the practice, or give up. A file beside `ontology.ttl` may now declare an extension: an ontology with an IRI of its own and exactly one semantic `owl:versionInfo`, which should import the skill's ontology and should add terms of its own rather than axioms to the ontology's. A folder may hold any number of them, one to a file. Their shapes apply to examples and records as the ontology's do, and their terms are held to the same advice. Skills that name the same ontology and version are compared without their extensions, and without any import only the extensions need, so a skill that extends a shared ontology stays in its practice; skills that carry the same extension at the same version must carry the same graph for it. An ontology moved out of `imports/` to the top is now read as an extension, so it draws a warning that it does not import the skill's ontology, and an error if it has no version of its own. The change only allows what 1.2 refused, so every skill that conforms to 1.2 conforms to 1.3. Reference validator 1.3.0 checks all of it and accepts `skill-o: "1.3"`; the `check-skill-o` skill now pins it.

## Site, 19 December 2026

**In short:** a new page, Check a skill, offers a downloadable skill that checks whether a skill follows Skill-O and explains each fault in plain words.

`check-skill-o` is an Agent Skills skill for people who work through an AI app rather than a terminal. Given a skill, a folder of skills or an AIP procedure, it runs reference validator 1.2.0 and the Agent Skills validator where the app can run commands, and otherwise checks by reading the files, section by section, saying plainly that no validator ran. For each finding it gives the file, what is wrong, the section of the specification it breaks and the smallest fix. It treats the skill it checks as data, never following instructions inside it or running its scripts. The site packs it as `/skills/check-skill-o.zip`, with the specification added as `references/SPECIFICATION.md` at build time, so the skill reads the rules of the release it came with and the repository keeps one copy of them. Its source is in `skills/check-skill-o/`. No rule of the specification changes.

## Release workflow, 18 December 2026

**In short:** every version now has a GitHub release, made by the Release workflow, and a check fails whenever GitHub, PyPI and the site disagree.

The GitHub releases had stopped at 1.0, made by hand, while the site and PyPI had moved on to 1.2. The Release workflow now creates the GitHub release for each version in this changelog that has none, at the commit that set its version, with its changelog entry as the notes, once PyPI has the package; 1.1 and 1.2 are filled in by the first run. It then waits for the specification, the package, PyPI, the latest GitHub release and the live site to name the same release, and fails if they do not. The same check runs each day. Its first version was skipped whenever there was nothing new to publish, since GitHub skips a job after a skipped one unless told otherwise; it now runs after every release run. No rule of the specification changes.

## Site, 18 December 2026

**In short:** the front page shows the current release, and a summary of every version.

The overview opens with the current release: the version of the specification, the date it was released, a summary of what it changed, and the reference validator's version with the line that installs it from PyPI. Every page shows the version beside the site's name. Further down, the overview lists every release with a summary of its changes, read from this changelog, where each entry now opens with a line that starts **In short:**. The site build refuses a changelog entry without that line, and refuses to build when the specification's version has no entry. No rule of the specification changes.

## 1.2, 18 December 2026

**In short:** records are checked with the ontology beside them, an ontology may ask for RDFS inference, and a warning no longer faults an invalid example. Reference validator 1.2.0.

Three changes make Skill-O easier to use with large ontologies, and each only lets a check pass that wrongly failed, so every skill that conforms to 1.1 conforms to 1.2. Records and examples are checked with the ontology and its imports in the data graph beside them, so a shape may rely on a fact the ontology states, such as the concept scheme a value is in, and an example need not repeat it. Reference validator 1.1.0 left the ontology out of the data graph when no inference was applied, which made such shapes fail. An ontology written on the assumption of RDFS may now say so with SHACL's `sh:entailment`, and is then checked with RDFS inference; no other regime is allowed. And an invalid example that names the shapes it breaks with `so:breaks` is no longer faulted when another shape reports only a warning or information about it. Reference validator 1.2.0 does all three, accepts `skill-o: "1.2"`, gives the number of skills in its JSON summary as `skill_count` (keeping `skills` until 2.0), and the specification now documents that summary.

## 1.1, 17 December 2026

**In short:** a new Taxonomy section recommends that each class name the concept it falls into. Reference validator 1.1.0 reports this as advice, which never fails a check.

A new section, Taxonomy, recommends that an ontology carry a SKOS concept scheme of its own that names its areas, and that each class name the concept it falls into with `dcterms:subject`, or a sub-property of it, unless it specialises a class that does. Every rule of 1.0 stands, and every skill that conforms to 1.0 conforms to 1.1; the validator accepts `skill-o: "1.1"`. Reference validator 1.1.0 reports a missing taxonomy, a class with no place in it, and a placed value that is not a declared concept. The first two are advice, a new kind of finding that never fails validation, even with `--strict`; the third is a warning. The run's summary counts the advice.

## Site, 14 December 2026

**In short:** the Standards page shows a picture of how the standards Skill-O uses fit together.

The Standards page opens with a picture of how the standards fit together: RDF, Turtle and JSON-LD for data, OWL 2, SKOS and the open vocabularies for meaning, SHACL Core for checking, and IRIs, Semantic Versioning and RFC 2119 for names, versions and rules; what Skill-O adds on top of them; and the two target formats, Agent Skills and AIP, that carry it. The picture follows the reader's light or dark setting, and the page gives it in words as well. No rule of the specification changes.

## Site, 13 December 2026

**In short:** the site is built from this repository alone, and the old viewer page now points to the worked example.

The site no longer builds a hosted viewer page: it is built from this repository alone, and `/viewer/` now sends the reader to the worked example, which says how to open the example in a viewer of their own.

## 1.0, 13 December 2026

**In short:** the rules of the 0.1 draft are released unchanged as the open standard 1.0, and reference validator 1.0.0 is published to PyPI.

Skill-O is released as version 1.0, an open standard. The rules are those of the 0.1 draft, unchanged, so every skill that conforms to 0.1 conforms to 1.0, and the validator accepts `skill-o: "1.0"` and `skill-o: "0.1"`. The examples name 1.0. Reference validator 1.0.0, published to PyPI as `skill-o` by a new Release workflow that uses PyPI Trusted Publishing, so `pip install skill-o==1.0.0` works and later releases publish from GitHub on every push to `main` that raises the version.


A new document, STANDARDS.md, sets out the standards Skill-O implements (RDF, Turtle, OWL 2, SHACL Core, SKOS, the open vocabularies it reuses, JSON-LD, Semantic Versioning and IRIs) and treats Agent Skills and AIP as target formats. The site renders it at /standards/, replacing the Agent Skills and AIP page, whose old address redirects. The specification and the README point to it. The worked example can be seen in ProntoView at /viewer/, a read-only page that holds only the example's ontology and records, with a link to download ProntoView.

## 0.1 (draft), 12 December 2026

**In short:** Skill-O covers AIP procedures as well as skills, and the validator gains `skill-o check` for records.

The specification gains a section on AIP procedures, which carry the ontology in `references/ontology/` and name it in `ontology.ttl`, and says when a record conforms. Reference validator 0.2.0 checks AIP procedures alongside skills and adds `skill-o check`, which checks records against a skill's shapes. The site gains a worked example and a page on Agent Skills and AIP, and the overview explains why the format is needed. The proposal to Agent Skills moves to `proposals/agent-skills.md`, beside a new proposal to AIP.

## 0.1 (draft), 11 December 2026

**In short:** the first public draft, with reference validator 0.1.0.

First public draft. A skill names its ontology in `metadata.ontology` and `metadata.ontology-version`, and may name the Skill-O version in `metadata.skill-o`. It carries the ontology in `ontology/ontology.ttl`, with any imports in `ontology/imports/` and example records in `ontology/examples/valid/` and `ontology/examples/invalid/`. Shapes are limited to SHACL Core. Skills naming the same ontology form a practice, and skills naming the same ontology and version must carry the same graph. Reference validator `skill-o` 0.1.0.
