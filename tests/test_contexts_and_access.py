"""Skill-O 1.4: contexts, access roles, required skills and made-up examples (spec 002 V-37 to V-46).

Each test copies the contexts-and-access practice from examples/, plants one fault and reads the finding."""

import json
import shutil
from pathlib import Path

from skill_o.validate import main, run

EXAMPLES = Path(__file__).resolve().parent.parent / "examples" / "contexts-and-access"
ONTOLOGY = "ontology/ontology.ttl"


def practice(tmp_path: Path) -> Path:
    shutil.copytree(EXAMPLES, tmp_path / "skills")
    return tmp_path / "skills"


def edit(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text, f"{old!r} not in {path}"
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def edit_both(root: Path, old: str, new: str) -> None:
    """Change the shared ontology in both skills, so the practice still agrees."""
    for skill in ("record-loans", "chase-overdue-loans"):
        edit(root / skill / ONTOLOGY, old, new)


def messages(result: dict, level: str = "error") -> str:
    return "\n".join(f["message"] for f in result["findings"] if f["level"] == level)


def test_the_practice_conforms_and_1_4_is_accepted(tmp_path):
    # spec 002 V-37: skill-o "1.4" is accepted; the example practice draws no error or warning.
    result = run([practice(tmp_path)])
    assert result["errors"] == 0 and result["warnings"] == 0, result["findings"]
    assert result["practices"][0]["skills"] == ["chase-overdue-loans", "record-loans"]


def test_new_keys_must_be_iris_and_need_an_ontology(tmp_path):
    # spec 002 V-38: context and access-role are absolute IRIs, and a plain skill may not set them.
    root = practice(tmp_path)
    edit(root / "chase-overdue-loans/SKILL.md", 'context: "https://example.org/ns/loans#LendingDesk"', 'context: "LendingDesk"')
    assert "metadata.context must be an absolute" in messages(run([root]))
    root = practice(tmp_path / "plain")
    skill_md = root / "record-loans/SKILL.md"
    edit(skill_md, '  ontology: "https://example.org/ns/loans#"\n  ontology-version: "1.0.0"\n  skill-o: "1.4"\n', "")
    shutil.rmtree(root / "record-loans/ontology")
    assert "metadata.context is set but metadata.ontology is not" in messages(run([root / "record-loans"]))


def test_requires_lists_skill_names(tmp_path):
    # spec 002 V-38: requires holds skill names separated by commas.
    root = practice(tmp_path)
    edit(root / "chase-overdue-loans/SKILL.md", 'requires: "record-loans"', 'requires: "Record Loans"')
    assert "is not a skill name" in messages(run([root]))


def test_a_context_names_declared_terms_and_the_skill_a_declared_context(tmp_path):
    # spec 002 V-39: a context includes only declared classes and properties, and metadata.context names a declared one.
    root = practice(tmp_path)
    edit_both(root, "so:includes loan:Member, loan:Tool, loan:Loan .", "so:includes loan:Member, loan:Tool, loan:Loan, loan:Van .")
    assert "includes terms the folder does not declare" in messages(run([root]))
    root = practice(tmp_path / "again")
    edit(root / "chase-overdue-loans/SKILL.md", "loans#LendingDesk", "loans#Workshop")
    assert "does not declare a so:Context" in messages(run([root]))


def test_a_context_with_no_class_is_a_warning(tmp_path):
    # spec 002 V-39: a context that includes no class draws a warning.
    root = practice(tmp_path)
    edit_both(root, "loan:Casework a so:Context ;", "loan:Empty a so:Context ; rdfs:label \"Empty\" ; rdfs:comment \"Nothing.\" ; so:includes loan:due .\nloan:Casework a so:Context ;")
    assert "includes no class" in messages(run([root]), "warning")


def test_a_valid_example_must_stay_in_its_context(tmp_path):
    # spec 002 V-40: a valid example of a skill that names a context holds only what the context includes.
    root = practice(tmp_path)
    shutil.copy(root / "chase-overdue-loans/ontology/examples/invalid/holds-a-referral.ttl",
                root / "chase-overdue-loans/ontology/examples/valid/holds-a-referral.ttl")
    edit(root / "chase-overdue-loans/ontology/examples/valid/holds-a-referral.ttl", ":r1 so:breaks so:ContextRule .\n", "")
    assert "which the context <https://example.org/ns/loans#LendingDesk> does not include" in messages(run([root]))


def test_an_invalid_example_must_break_the_context_it_names(tmp_path):
    # spec 002 V-40: an invalid example that names so:ContextRule must hold a record outside the context.
    root = practice(tmp_path)
    edit(root / "chase-overdue-loans/ontology/examples/invalid/holds-a-referral.ttl",
         "a loan:Referral ; loan:referred :m1", "a loan:Loan ; loan:borrower :m1")
    found = messages(run([root]))
    assert "says it breaks so:ContextRule, but that shape reports nothing" in found


def test_a_classification_is_a_concept_and_covers_every_class(tmp_path):
    # spec 002 V-41: so:classification names a declared concept; once some classes are classified, all should be.
    root = practice(tmp_path)
    edit_both(root, "dcterms:subject loan:Lending ; so:classification loan:Internal .\nloan:Tool",
              "dcterms:subject loan:Lending ; so:classification loan:Secret .\nloan:Tool")
    assert "not a skos:Concept the folder declares: loan:Secret" in messages(run([root]), "warning")
    root = practice(tmp_path / "again")
    edit_both(root, "dcterms:subject loan:Lending ; so:classification loan:Internal .\nloan:Tool",
              "dcterms:subject loan:Lending .\nloan:Tool")
    assert "carry no so:classification" in messages(run([root]), "warning")


def test_a_policy_names_declared_targets_and_grants_the_role_something(tmp_path):
    # spec 002 V-42: an access policy names only declared targets, and a role the folder grants nothing is refused.
    root = practice(tmp_path)
    edit_both(root, "odrl:target loan:Internal ]", "odrl:target loan:Everything ]")
    assert "names the target loan:Everything" in messages(run([root]))
    root = practice(tmp_path / "again")
    edit(root / "chase-overdue-loans/SKILL.md", "loans#DeskVolunteer", "loans#Visitor")
    assert "no ODRL policy in the folder lets that role read anything" in messages(run([root]))


def test_a_valid_example_must_be_readable_by_the_role(tmp_path):
    # spec 002 V-43: what is not permitted is refused, a prohibition overrides a permission, and a classified detail
    # is refused even on a record the role may read.
    root = practice(tmp_path)
    edit(root / "chase-overdue-loans/ontology/examples/valid/an-overdue-loan.ttl",
         ':m1 a loan:Member ; rdfs:label "Member 1" .', ':m1 a loan:Member ; rdfs:label "Member 1" ; loan:circumstances "Moving house" .')
    assert "loan:circumstances, which the role <https://example.org/ns/loans#DeskVolunteer> may not read" in messages(run([root]))
    root = practice(tmp_path / "again")
    edit_both(root, "odrl:prohibition [ odrl:assignee loan:DeskVolunteer ; odrl:action odrl:read ; odrl:target loan:Restricted ] ;",
              "odrl:prohibition [ odrl:assignee loan:DeskVolunteer ; odrl:action odrl:read ; odrl:target loan:Tool ] ;")
    assert "a record of loan:Tool, which the role" in messages(run([root]))


def test_an_invalid_example_must_break_the_access_it_names(tmp_path):
    # spec 002 V-43: an invalid example that names so:AccessRule must hold something the role may not read.
    root = practice(tmp_path)
    edit(root / "chase-overdue-loans/ontology/examples/invalid/reads-circumstances.ttl",
         ':m1 a loan:Member ; loan:circumstances "Off work for a month" .', ':m1 a loan:Member .\n:l1 a loan:Loan ; loan:borrower :m1 .')
    found = messages(run([root]))
    assert "says it breaks so:AccessRule, but that shape reports nothing" in found


def test_check_refuses_records_outside_the_context_or_the_role(tmp_path, capsys):
    # spec 002 V-44: skill-o check reports such records as violations and exits 1.
    root = practice(tmp_path)
    records = root / "chase-overdue-loans/ontology/examples/invalid/reads-circumstances.ttl"
    edit(records, ":m1 so:breaks so:AccessRule .\n", "")
    assert main(["check", str(root / "chase-overdue-loans"), str(records), "--json"]) == 1
    out = json.loads(capsys.readouterr().out)
    assert out["conforms"] is False
    assert any("may not read" in r["message"] for r in out["results"])
    assert main(["check", str(root / "record-loans"), str(records)]) == 0


def test_required_skills_share_the_ontology_and_are_reported(tmp_path):
    # spec 002 V-45: a missing required skill is advice; one at another major version of the same ontology is refused;
    # a circle is a warning; a skill may not require itself.
    root = practice(tmp_path)
    shutil.rmtree(root / "record-loans")
    assert "requires 'record-loans', which is not among the skills checked" in messages(run([root]), "advice")
    root = practice(tmp_path / "major")
    edit(root / "record-loans/SKILL.md", 'ontology-version: "1.0.0"', 'ontology-version: "2.0.0"')
    edit(root / "record-loans" / ONTOLOGY, 'owl:versionInfo "1.0.0"', 'owl:versionInfo "2.0.0"')
    assert "at major version 2, not 1" in messages(run([root]))
    root = practice(tmp_path / "circle")
    edit(root / "record-loans/SKILL.md", '  skill-o: "1.4"\n', '  skill-o: "1.4"\n  requires: "chase-overdue-loans"\n')
    assert "leads in a circle" in messages(run([root]), "warning")
    root = practice(tmp_path / "self")
    edit(root / "chase-overdue-loans/SKILL.md", 'requires: "record-loans"', 'requires: "record-loans, chase-overdue-loans"')
    assert "names the skill itself" in messages(run([root]))


def test_examples_hold_only_made_up_data(tmp_path):
    # spec 002 V-46: an example that names a real-looking address, mailbox or telephone number draws a warning,
    # which fails validation only with --strict.
    root = practice(tmp_path)
    example = root / "chase-overdue-loans/ontology/examples/valid/an-overdue-loan.ttl"
    edit(example, '@prefix : <https://example.org/records/tools/> .', '@prefix : <https://records.acme-bank.co.uk/tools/> .')
    assert "neither the ontology's nor reserved for examples" in messages(run([root]), "warning")
    root = practice(tmp_path / "mail")
    example = root / "chase-overdue-loans/ontology/examples/valid/an-overdue-loan.ttl"
    edit(example, 'rdfs:label "Member 1"', 'rdfs:label "Member 1, jo.bloggs@gmail.com, +44 7700 900123"')
    found = messages(run([root]), "warning")
    assert "mailboxes outside the domains reserved" in found and "looks like a telephone number" in found
    assert main(["validate", str(root)]) == 0 and main(["validate", "--strict", str(root)]) == 1
    root = practice(tmp_path / "fine")
    example = root / "chase-overdue-loans/ontology/examples/valid/an-overdue-loan.ttl"
    edit(example, 'rdfs:label "Member 1"', 'rdfs:label "Member 1, member1@example.org"')
    assert run([root])["warnings"] == 0
