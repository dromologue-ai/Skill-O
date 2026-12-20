"""Each rule of the specification, shown passing on the examples and failing on a planted fault."""

import shutil
from pathlib import Path

import pytest

from skill_o.validate import main, run

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def copy(tmp_path: Path, *names: str) -> Path:
    for name in names:
        src = next(p for p in EXAMPLES.glob(f"*/{name}") if p.parent.name != "aip")
        shutil.copytree(src, tmp_path / name)
    return tmp_path


def edit(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text, f"{old!r} not in {path}"
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def messages(result: dict, level: str = "error") -> str:
    return "\n".join(f["message"] for f in result["findings"] if f["level"] == level)


def test_examples_conform_and_the_practice_is_found():
    result = run([EXAMPLES])
    assert result["skill_count"] == 7 and result["with_ontology"] == 6
    assert result["errors"] == 0 and result["warnings"] == 0, result["findings"]
    assert result["practices"] == [{"ontology": "https://example.org/ns/actions#", "major": "1",
                                    "skills": ["chase-open-actions", "chase-open-actions (AIP)", "record-meeting-actions"],
                                    "versions": ["1.0.0"]},
                                   {"ontology": "https://example.org/ns/loans#", "major": "1",
                                    "skills": ["chase-overdue-loans", "record-loans"], "versions": ["1.0.0"]}]
    assert main(["validate", str(EXAMPLES)]) == 0


def test_a_plain_skill_needs_nothing(tmp_path):
    result = run([copy(tmp_path, "write-a-thank-you-note")])
    assert result["errors"] == 0 and result["warnings"] == 0


def test_folder_without_metadata_is_refused(tmp_path):
    root = copy(tmp_path, "log-decisions")
    edit(root / "log-decisions/SKILL.md", '  ontology: "https://example.org/ns/decisions#"\n', "")
    assert "names no ontology" in messages(run([root]))


def test_unquoted_version_is_refused(tmp_path):
    root = copy(tmp_path, "log-decisions")
    edit(root / "log-decisions/SKILL.md", 'skill-o: "1.0"', "skill-o: 1.0")
    assert "must be a string" in messages(run([root]))


@pytest.mark.parametrize("value, fault", [
    ('"decisions"', "absolute http, https or urn IRI"),
    ('"ftp://example.org/x#"', "absolute http, https or urn IRI"),
])
def test_ontology_must_be_an_iri(tmp_path, value, fault):
    root = copy(tmp_path, "log-decisions")
    edit(root / "log-decisions/SKILL.md", '"https://example.org/ns/decisions#"', value)
    assert fault in messages(run([root]))


def test_version_must_be_semantic(tmp_path):
    root = copy(tmp_path, "log-decisions")
    edit(root / "log-decisions/SKILL.md", 'ontology-version: "1.0.0"', 'ontology-version: "1.0"')
    assert "semantic version" in messages(run([root]))


def test_version_is_required(tmp_path):
    root = copy(tmp_path, "log-decisions")
    edit(root / "log-decisions/SKILL.md", '  ontology-version: "1.0.0"\n', "")
    assert "ontology-version is required" in messages(run([root]))


def test_unknown_spec_version_is_refused(tmp_path):
    root = copy(tmp_path, "log-decisions")
    edit(root / "log-decisions/SKILL.md", 'skill-o: "1.0"', 'skill-o: "9.9"')
    assert "not a version of the Skill-O specification" in messages(run([root]))


@pytest.mark.parametrize("version", ["1.4", "1.3", "1.2", "1.1", "1.0", "0.1"])
def test_released_and_draft_spec_versions_are_accepted(tmp_path, version):
    # spec 002 V-06, V-26, V-32, V-36, V-37. 1.0 released the 0.1 draft's rules unchanged, 1.1 adds only advice, 1.2 only passes what wrongly failed 1.3 only allows extensions and 1.4 binds only skills that use its new keys, so a skill naming any conforms.
    root = copy(tmp_path, "log-decisions")
    edit(root / "log-decisions/SKILL.md", 'skill-o: "1.0"', f'skill-o: "{version}"')
    assert run([root])["errors"] == 0


def test_missing_folder_is_a_warning(tmp_path):
    root = copy(tmp_path, "log-decisions")
    shutil.rmtree(root / "log-decisions/ontology")
    result = run([root])
    assert result["errors"] == 0 and "carries no ontology/ folder" in messages(result, "warning")
    assert main(["validate", "--strict", str(root)]) == 1


def test_iri_must_match_the_declared_ontology(tmp_path):
    root = copy(tmp_path, "log-decisions")
    edit(root / "log-decisions/SKILL.md", "ns/decisions#", "ns/choices#")
    assert "does not declare <https://example.org/ns/choices#> a owl:Ontology" in messages(run([root]))


def test_version_must_match_version_info(tmp_path):
    root = copy(tmp_path, "log-decisions")
    edit(root / "log-decisions/ontology/ontology.ttl", 'owl:versionInfo "1.0.0"', 'owl:versionInfo "1.1.0"')
    assert "owl:versionInfo must be exactly" in messages(run([root]))


def test_bad_turtle_is_refused(tmp_path):
    root = copy(tmp_path, "log-decisions")
    edit(root / "log-decisions/ontology/ontology.ttl", "dec:Decision a owl:Class ;", "dec:Decision a owl:Class ;;;; <<")
    assert "not valid Turtle" in messages(run([root]))


def test_scripts_and_other_files_are_refused(tmp_path):
    root = copy(tmp_path, "log-decisions")
    (root / "log-decisions/ontology/load.py").write_text("print('hi')\n")
    assert "only .ttl and .md files" in messages(run([root]))


def test_an_ontology_from_elsewhere_at_the_top_level_is_caught(tmp_path):
    # spec 002 V-10, V-34. From 1.3 a second ontology at the top is read as an extension, so a vocabulary moved out
    # of imports/ is caught: it does not import the skill's ontology and gives no version of its own.
    root = copy(tmp_path, "record-meeting-actions")
    shutil.move(root / "record-meeting-actions/ontology/imports/skos.ttl", root / "record-meeting-actions/ontology/skos.ttl")
    result = run([root])
    assert "an ontology from elsewhere belongs in ontology/imports/" in messages(result, "warning")
    assert "must give exactly one owl:versionInfo" in messages(result)
    assert "is not carried" not in messages(result)


def test_imports_must_be_carried(tmp_path):
    root = copy(tmp_path, "record-meeting-actions")
    (root / "record-meeting-actions/ontology/imports/skos.ttl").unlink()
    assert "owl:imports <http://www.w3.org/2004/02/skos/core> is not carried" in messages(run([root]))


def test_sparql_constraints_are_refused(tmp_path):
    root = copy(tmp_path, "log-decisions")
    with (root / "log-decisions/ontology/ontology.ttl").open("a") as f:
        f.write('dec:DecisionShape sh:sparql [ sh:select "SELECT $this WHERE { }" ] .\n')
    assert "SHACL Core only" in messages(run([root]))


def test_malformed_shapes_are_refused(tmp_path):
    root = copy(tmp_path, "log-decisions")
    edit(root / "log-decisions/ontology/ontology.ttl", "sh:maxCount 1 ; sh:class prov:Person",
         'sh:maxCount "one" ; sh:class prov:Person')
    assert "not well-formed SHACL" in messages(run([root]))


def test_a_valid_example_must_conform(tmp_path):
    root = copy(tmp_path, "log-decisions")
    edit(root / "log-decisions/ontology/examples/valid/venue.ttl", "dec:decidedBy :priya ; dec:decidedOn \"2026-03-04\"",
         "dec:decidedOn \"2026-03-04\"")
    assert "a valid example does not conform" in messages(run([root]))


def test_an_invalid_example_must_be_caught(tmp_path):
    root = copy(tmp_path, "log-decisions")
    edit(root / "log-decisions/ontology/ontology.ttl", "sh:minCount 1 ; sh:maxCount 1 ; sh:class prov:Person",
         "sh:class prov:Person")
    found = messages(run([root]))
    assert "an invalid example conforms" in found


def test_terms_need_labels_and_comments(tmp_path):
    root = copy(tmp_path, "log-decisions")
    edit(root / "log-decisions/ontology/ontology.ttl", '  rdfs:label "reason" ;\n', "")
    assert "no rdfs:label: dec:reason" in messages(run([root]), "warning")


def test_changing_another_vocabulary_is_flagged(tmp_path):
    root = copy(tmp_path, "log-decisions")
    with (root / "log-decisions/ontology/ontology.ttl").open("a") as f:
        f.write("prov:Person rdfs:subClassOf dec:Decision .\n")
    assert "adds axioms to terms from other namespaces" in messages(run([root]), "warning")


def test_no_shapes_is_a_warning(tmp_path):
    root = copy(tmp_path, "log-decisions")
    ttl = root / "log-decisions/ontology/ontology.ttl"
    ttl.write_text(ttl.read_text().split("dec:DecisionShape")[0])
    shutil.rmtree(root / "log-decisions/ontology/examples")
    assert "states no SHACL shapes" in messages(run([root]), "warning")


def test_body_should_point_to_the_ontology(tmp_path):
    root = copy(tmp_path, "log-decisions")
    edit(root / "log-decisions/SKILL.md", "[the ontology](ontology/ontology.ttl)", "the ontology")
    assert "never points to ontology/" in messages(run([root]), "warning")


def test_a_drifted_copy_is_refused(tmp_path):
    root = copy(tmp_path, "record-meeting-actions", "chase-open-actions")
    edit(root / "chase-open-actions/ontology/ontology.ttl", '"Open"@en', '"Still open"@en')
    assert "carries a different <https://example.org/ns/actions#> 1.0.0" in messages(run([root]))


def test_a_raised_version_keeps_the_practice(tmp_path):
    root = copy(tmp_path, "record-meeting-actions", "chase-open-actions")
    edit(root / "chase-open-actions/ontology/ontology.ttl", 'owl:versionInfo "1.0.0"', 'owl:versionInfo "1.1.0"')
    edit(root / "chase-open-actions/SKILL.md", 'ontology-version: "1.0.0"', 'ontology-version: "1.1.0"')
    result = run([root])
    assert result["errors"] == 0
    assert result["practices"][0]["versions"] == ["1.0.0", "1.1.0"]


def test_nothing_found_fails(tmp_path):
    assert main(["validate", str(tmp_path)]) == 1


def test_skills_held_in_memory_are_checked():
    from skill_o.validate import run_files

    home = next(EXAMPLES.glob("*/log-decisions"))
    files = {p.relative_to(home).as_posix(): p.read_text() for p in home.rglob("*") if p.is_file()}
    assert run_files({"log-decisions": files})["errors"] == 0
    files["ontology/ontology.ttl"] = files["ontology/ontology.ttl"].replace('"1.0.0"', '"2.0.0"', 1)
    result = run_files({"log-decisions": files})
    assert result["errors"] == 1 and result["findings"][0]["path"] == "log-decisions/ontology/ontology.ttl"
    with pytest.raises(ValueError):
        run_files({"log-decisions": {"../escape.md": "x"}})


def test_an_invalid_example_must_break_the_shape_it_names(tmp_path):
    root = copy(tmp_path, "log-decisions")
    edit(root / "log-decisions/ontology/examples/invalid/no-decider.ttl", "so:breaks dec:DecisionShape", "so:breaks dec:OtherShape")
    found = messages(run([root]))
    assert "says it breaks dec:OtherShape, but that shape reports nothing" in found
    assert "violates dec:DecisionShape as well as the shapes it names" in found


def test_a_fault_caught_only_as_a_warning_still_counts(tmp_path):
    root = copy(tmp_path, "log-decisions")
    edit(root / "log-decisions/ontology/ontology.ttl", "sh:targetClass dec:Decision ;", "sh:targetClass dec:Decision ; sh:severity sh:Warning ;")
    result = run([root])
    assert result["errors"] == 0, result["findings"]


# AIP procedures (https://github.com/zach-blumenfeld/aip) carry the ontology in references/ontology/.

AIP = EXAMPLES / "aip" / "chase-open-actions"
WORKED = EXAMPLES / "worked-example"


def aip_copy(tmp_path: Path) -> Path:
    target = tmp_path / "chase-open-actions"
    shutil.copytree(AIP, target)
    return target


def test_an_aip_procedure_joins_the_practice_of_its_ontology(tmp_path):
    copy(tmp_path, "record-meeting-actions")
    aip_copy(tmp_path)
    result = run([tmp_path])
    assert result["errors"] == 0, result["findings"]
    assert result["practices"][0]["skills"] == ["chase-open-actions (AIP)", "record-meeting-actions"]


def test_an_aip_procedure_must_give_its_version_in_the_ontology(tmp_path):
    home = aip_copy(tmp_path)
    edit(home / "references/ontology/ontology.ttl", 'owl:versionInfo "1.0.0" ;', "")
    assert "exactly one owl:versionInfo" in messages(run([tmp_path]))


def test_an_aip_procedure_keeps_the_ontology_under_references(tmp_path):
    home = aip_copy(tmp_path)
    shutil.copytree(home / "references/ontology", home / "ontology")
    assert "put the ontology in references/ontology/" in messages(run([tmp_path]))


def test_an_aip_procedure_that_drifts_from_its_practice_fails(tmp_path):
    copy(tmp_path, "record-meeting-actions")
    home = aip_copy(tmp_path)
    edit(home / "references/ontology/ontology.ttl", '"Dropped"@en', '"Abandoned"@en')
    assert "must carry the same graph" in messages(run([tmp_path]))


def test_an_aip_procedure_should_point_to_its_ontology(tmp_path):
    home = aip_copy(tmp_path)
    text = (home / "procedure.aip").read_text(encoding="utf-8").replace("references/ontology/", "references/")
    (home / "procedure.aip").write_text(text, encoding="utf-8")
    assert "never names references/ontology/" in messages(run([tmp_path]), "warning")


# Checking records: the worked example, step by step.

def test_the_first_draft_fails_with_both_faults(capsys):
    assert main(["check", str(EXAMPLES / "practice/record-meeting-actions"),
                 str(WORKED / "actions-first-draft.ttl")]) == 1
    out = capsys.readouterr().out
    assert ":troughs act:owner: An action has at most one owner." in out
    assert ":council act:status: An action is open, done or dropped." in out
    assert "2 violation(s)." in out


def test_the_fixed_records_conform_for_both_skills_and_the_aip_procedure():
    assert main(["check", str(EXAMPLES / "practice/record-meeting-actions"), str(WORKED / "actions.ttl")]) == 0
    assert main(["check", str(EXAMPLES / "practice/chase-open-actions"),
                 str(WORKED / "actions-a-week-later.ttl")]) == 0
    assert main(["check", str(AIP), str(WORKED / "actions-a-week-later.ttl")]) == 0


def test_records_cannot_be_checked_against_a_plain_skill(capsys):
    assert main(["check", str(EXAMPLES / "plain-skill/write-a-thank-you-note"), str(WORKED / "actions.ttl")]) == 2
    assert "NOT CHECKED" in capsys.readouterr().out


def test_an_ontology_folder_over_512_kb_is_a_warning(tmp_path):
    """spec 002 V-25. Written on 13 December 2026, when tracing the specification found the size rule untested."""
    root = copy(tmp_path, "log-decisions")
    assert "512" not in messages(run([root]), "warning")
    (root / "log-decisions/ontology/notes.md").write_text("x" * (512 * 1024 + 1), encoding="utf-8")
    assert "512" in messages(run([root]), "warning")


TAXONOMY = """
dec:Areas a skos:ConceptScheme ; rdfs:label "Areas" ; rdfs:comment "The areas of the work." .
dec:Governance a skos:Concept ; skos:prefLabel "Governance" ; skos:topConceptOf dec:Areas .
"""
PREFIXES = "@prefix skos: <http://www.w3.org/2004/02/skos/core#> .\n"


def ontology(root: Path) -> Path:
    return root / "log-decisions/ontology/ontology.ttl"


def with_taxonomy(tmp_path: Path, placing: str) -> Path:
    root = copy(tmp_path, "log-decisions")
    path = ontology(root)
    path.write_text(PREFIXES + path.read_text(encoding="utf-8") + TAXONOMY + placing, encoding="utf-8")
    return root


def test_an_ontology_without_a_taxonomy_draws_advice_that_never_fails(tmp_path):
    """spec 002 V-27. The examples carry no taxonomy: each draws advice, and neither a run nor --strict fails on it."""
    root = copy(tmp_path, "log-decisions")
    result = run([root])
    assert "carries no taxonomy" in messages(result, "advice")
    assert result["advice"] == 1 and result["errors"] == 0 and result["warnings"] == 0
    assert main(["validate", "--strict", str(root)]) == 0


def test_a_skill_with_a_taxonomy_draws_no_advice(tmp_path):
    """spec 002 V-27. A concept scheme of the ontology's own, with the class placed in a concept, draws no advice."""
    root = with_taxonomy(tmp_path, "dec:Decision dcterms:subject dec:Governance .\n")
    result = run([root])
    assert result["advice"] == 0 and result["errors"] == 0 and result["warnings"] == 0, result["findings"]


def test_a_class_with_no_place_in_the_taxonomy_is_named(tmp_path):
    """spec 002 V-28. With a scheme but the class unplaced, the class is named; a subclass of a placed class is not."""
    root = with_taxonomy(tmp_path, """
dec:Ruling a owl:Class ; rdfs:label "Ruling" ; rdfs:comment "A decision made by a panel." ; rdfs:subClassOf dec:Decision .
""")
    advice = messages(run([root]), "advice")
    assert "2 class(es) fall into no concept" in advice and "dec:Decision" in advice
    edit(ontology(root), "dec:Ruling a owl:Class", "dec:Decision dcterms:subject dec:Governance .\ndec:Ruling a owl:Class")
    assert run([root])["advice"] == 0


def test_a_sub_property_of_subject_places_a_class(tmp_path):
    """spec 002 V-28. A skill's own property declared under dcterms:subject places a class as dcterms:subject does."""
    root = with_taxonomy(tmp_path, """
dec:area a owl:AnnotationProperty ; rdfs:label "area" ; rdfs:comment "The area a class falls into." ;
  rdfs:subPropertyOf dcterms:subject .
dec:Decision dec:area dec:Governance .
""")
    result = run([root])
    assert result["advice"] == 0 and result["errors"] == 0, result["findings"]


def test_a_class_placed_in_something_not_a_concept_is_a_warning(tmp_path):
    """spec 002 V-29. Naming as a class's concept a term that is not a declared skos:Concept is a warning."""
    root = with_taxonomy(tmp_path, "dec:Decision dcterms:subject dec:Nowhere .\n")
    result = run([root])
    assert "not a skos:Concept" in messages(result, "warning") and "dec:Nowhere" in messages(result, "warning")
    assert result["errors"] == 0


# Skill-O 1.2: records are checked with the ontology beside them, RDFS only when asked, and so:breaks counts violations.

SCHEME = """
dec:Status a skos:ConceptScheme ; rdfs:label "Decision status" ; rdfs:comment "Whether a decision stands." .
dec:standing a skos:Concept ; skos:prefLabel "Standing" ; skos:inScheme dec:Status .
dec:status a owl:ObjectProperty ; rdfs:label "status" ; rdfs:comment "Whether the decision stands." ;
  rdfs:domain dec:Decision .
dec:StatusShape a sh:NodeShape ; sh:targetClass dec:Decision ;
  sh:property [ sh:path dec:status ; sh:maxCount 1 ;
    sh:node [ sh:property [ sh:path skos:inScheme ; sh:hasValue dec:Status ] ] ;
    sh:message "A decision's status is one of the decision statuses." ] .
"""


def with_scheme(tmp_path: Path) -> Path:
    root = copy(tmp_path, "log-decisions")
    path = ontology(root)
    path.write_text(PREFIXES + path.read_text(encoding="utf-8") + SCHEME, encoding="utf-8")
    edit(root / "log-decisions/ontology/examples/valid/venue.ttl", 'dec:decidedBy :priya ; dec:decidedOn "2026-03-04"',
         'dec:status dec:standing ; dec:decidedBy :priya ; dec:decidedOn "2026-03-04"')
    return root


def test_a_shape_may_use_a_fact_the_ontology_states(tmp_path, capsys):
    """spec 002 V-30. A record whose status is a concept the ontology places in a scheme conforms: the ontology is in
    the data graph beside the records. Planted defect: a status the ontology places in no scheme is refused."""
    root = with_scheme(tmp_path)
    result = run([root])
    assert result["errors"] == 0, result["findings"]
    records = root / "log-decisions/ontology/examples/valid/venue.ttl"
    assert main(["check", str(root / "log-decisions"), str(records)]) == 0
    edit(records, "dec:status dec:standing", "dec:status dec:overturned")
    assert "a valid example does not conform" in messages(run([root]))
    assert main(["check", str(root / "log-decisions"), str(records)]) == 1
    assert "A decision's status is one of the decision statuses." in capsys.readouterr().out


UNTYPED = """# Planted fault: two deciders on a decision whose type only its use of dec:decidedBy implies.
@prefix dec: <https://example.org/ns/decisions#> .
@prefix prov: <http://www.w3.org/ns/prov#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix : <https://example.org/records/fair/> .

:priya a prov:Person ; rdfs:label "Priya" .
:tom a prov:Person ; rdfs:label "Tom" .
:d3 rdfs:label "Close the car park" ; dec:decidedBy :priya , :tom .
"""


def test_an_ontology_may_ask_for_rdfs_entailment(tmp_path):
    """spec 002 V-31. With no inference, a fault on a record typed only by rdfs:domain is missed; once the ontology
    states sh:entailment RDFS, the check infers the type and catches it."""
    root = copy(tmp_path, "log-decisions")
    (root / "log-decisions/ontology/examples/invalid/untyped.ttl").write_text(UNTYPED, encoding="utf-8")
    assert "an invalid example conforms" in messages(run([root]))
    edit(ontology(root), "dec: a owl:Ontology ;", "dec: a owl:Ontology ;\n  sh:entailment <http://www.w3.org/ns/entailment/RDFS> ;")
    result = run([root])
    assert result["errors"] == 0, result["findings"]


def test_only_rdfs_entailment_is_allowed(tmp_path):
    """spec 002 V-31. An ontology that asks for any other entailment regime, such as OWL 2 RDF-Based, is refused."""
    root = copy(tmp_path, "log-decisions")
    edit(ontology(root), "dec: a owl:Ontology ;",
         "dec: a owl:Ontology ;\n  sh:entailment <http://www.w3.org/ns/owl-profile/RDF-Based_Semantics> ;")
    assert "sh:entailment may name only RDFS" in messages(run([root]))


def test_a_warning_beside_the_named_fault_is_not_a_second_fault(tmp_path):
    """spec 002 V-16, V-32. An advisory shape that also reports on an invalid example does not need naming in so:breaks;
    a second violation still does."""
    root = copy(tmp_path, "log-decisions")
    path = ontology(root)
    path.write_text(path.read_text(encoding="utf-8") + """
dec:UsualShape a sh:NodeShape ; sh:targetClass dec:Decision ; sh:node dec:DatedShape ; sh:severity sh:Warning ;
  sh:message "A decision usually says when it was made." .
dec:DatedShape a sh:NodeShape ; sh:property [ sh:path dec:decidedOn ; sh:minCount 1 ] .
""", encoding="utf-8")
    result = run([root])
    assert result["errors"] == 0, result["findings"]
    edit(path, "sh:node dec:DatedShape ; sh:severity sh:Warning ;", "sh:node dec:DatedShape ;")
    found = messages(run([root]))
    assert "violates dec:UsualShape as well as the shapes it names" in found


def test_the_json_summary_counts_skills_as_skill_count(tmp_path, capsys):
    """spec 002 V-33. The JSON summary gives the number of skills as skill_count, and keeps skills as its older name."""
    root = copy(tmp_path, "log-decisions")
    assert main(["validate", "--json", str(root)]) == 0
    import json
    out = json.loads(capsys.readouterr().out)
    assert out["skill_count"] == 1 and out["skills"] == 1
    assert isinstance(out["findings"], list) and isinstance(out["practices"], list)


# Skill-O 1.3: the ontology folder may hold as many extensions as it needs beside ontology.ttl.

EXTENSION = """@prefix act: <https://example.org/ns/actions#> .
@prefix {p}: <https://example.org/ns/{name}#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix sh: <http://www.w3.org/ns/shacl#> .

{p}: a owl:Ontology ;
  rdfs:label "{label}" ;
  owl:versionInfo "{version}" ;
  owl:imports <https://example.org/ns/actions#> .

{p}:{cls} a owl:Class ;
  rdfs:label "{cls}" ;
  rdfs:comment "{comment}" ;
  rdfs:subClassOf act:Action .

{p}:{cls}Shape a sh:NodeShape ;
  sh:targetClass {p}:{cls} ;
  sh:property [ sh:path act:due ; sh:minCount 1 ; sh:message "A {cls} has a date it is due." ] .
"""


def extend(skill: Path, file: str, p: str = "fu", name: str = "follow-ups", cls: str = "FollowUp",
           version: str = "1.0.0", comment: str = "An action that chases an earlier one.") -> Path:
    path = skill / "ontology" / file
    path.write_text(EXTENSION.format(p=p, name=name, cls=cls, version=version, comment=comment,
                                     label=name.replace("-", " ").capitalize()), encoding="utf-8")
    return path


def test_an_ontology_folder_may_hold_several_extensions(tmp_path):
    # spec 002 V-34
    root = copy(tmp_path, "record-meeting-actions")
    skill = root / "record-meeting-actions"
    extend(skill, "extension.ttl")
    extend(skill, "escalations.ttl", p="esc", name="escalations", cls="Escalation", comment="An action raised to a manager.")
    result = run([root])
    assert result["errors"] == 0 and result["warnings"] == 0, result["findings"]


def test_an_extension_needs_an_iri_and_a_version_of_its_own(tmp_path):
    # spec 002 V-34
    root = copy(tmp_path, "record-meeting-actions")
    skill = root / "record-meeting-actions"
    extend(skill, "unversioned.ttl", p="late", name="late-actions", cls="LateAction", version="1.0")
    extend(skill, "extension.ttl")
    extend(skill, "again.ttl")
    base = skill / "ontology/base-again.ttl"
    base.write_text("@prefix owl: <http://www.w3.org/2002/07/owl#> .\n"
                    "<https://example.org/ns/actions#> a owl:Ontology .\n", encoding="utf-8")
    found = messages(run([root]))
    assert "must give exactly one owl:versionInfo" in found
    assert "which again.ttl already declares" in found
    assert "which ontology.ttl declares; an extension needs an IRI of its own" in found


def test_an_extension_should_import_what_it_extends_and_label_its_terms(tmp_path):
    # spec 002 V-34, V-17: the extension's own terms are held to the same advice as the ontology's.
    root = copy(tmp_path, "record-meeting-actions")
    path = extend(root / "record-meeting-actions", "extension.ttl")
    edit(path, "  owl:imports <https://example.org/ns/actions#> .", "  rdfs:comment \"No import.\" .")
    edit(path, '  rdfs:label "FollowUp" ;\n', "")
    found = messages(run([root]), "warning")
    assert "does not owl:imports it" in found
    assert "have no rdfs:label: fu:FollowUp" in found


def test_records_are_checked_against_the_extensions_shapes(tmp_path):
    # spec 002 V-34: an extension's shapes apply to records as the ontology's do.
    root = copy(tmp_path, "record-meeting-actions")
    skill = root / "record-meeting-actions"
    extend(skill, "extension.ttl")
    record = tmp_path / "records.ttl"
    record.write_text("@prefix fu: <https://example.org/ns/follow-ups#> .\n"
                      "@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .\n"
                      "<https://example.org/r/a1> a fu:FollowUp ; rdfs:label \"Chase the venue\" .\n", encoding="utf-8")
    from skill_o.validate import check_records
    result = check_records(skill, [record])
    assert result["checked"] and not result["conforms"]
    assert any(r["message"] == "A FollowUp has a date it is due." for r in result["results"])


def test_an_extension_keeps_the_skill_in_its_practice(tmp_path):
    # spec 002 V-35: one skill may extend a shared ontology without leaving the practice.
    root = copy(tmp_path, "record-meeting-actions", "chase-open-actions")
    extend(root / "chase-open-actions", "extension.ttl")
    result = run([root])
    assert result["errors"] == 0, result["findings"]
    assert result["practices"][0]["skills"] == ["chase-open-actions", "record-meeting-actions"]


def test_a_drifted_extension_is_refused(tmp_path):
    # spec 002 V-35: skills that carry the same extension at the same version carry the same graph for it.
    root = copy(tmp_path, "record-meeting-actions", "chase-open-actions")
    extend(root / "chase-open-actions", "extension.ttl")
    extend(root / "record-meeting-actions", "extension.ttl", comment="Something else.")
    assert "carries a different <https://example.org/ns/follow-ups#> 1.0.0" in messages(run([root]))
