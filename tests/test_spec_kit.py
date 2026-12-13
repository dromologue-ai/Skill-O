"""Spec 004 SK-01 to SK-04: the Spec Kit layout, the traceability check and the gate."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import spec_trace  # noqa: E402


def test_every_feature_has_its_spec_plan_and_tasks():
    """spec 004 SK-01"""
    features = [p for p in (ROOT / "specs").glob("[0-9][0-9][0-9]-*") if p.is_dir()]
    assert features
    assert [p.name for p in features if not all((p / f).exists() for f in ("spec.md", "plan.md", "tasks.md"))] == []
    assert (ROOT / ".specify/memory/constitution.md").exists()


def test_the_check_and_the_gate_catch_each_planted_defect():
    """spec 004 SK-03, SK-04"""
    assert spec_trace.self_test() == []


def test_this_repository_keeps_its_traceability():
    """spec 004 SK-02, SK-03"""
    assert spec_trace.run_trace(ROOT, write=False) == 0
