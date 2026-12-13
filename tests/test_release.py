"""Spec 001 R-01 to R-04, R-06 (publish the validator to PyPI): the Release workflow and version agreement."""
import re
import tomllib
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "release.yml"


def release_faults(text: str) -> list[str]:
    """Return what a release workflow gets wrong against R-01 to R-04."""
    faults = []
    flow = yaml.safe_load(text)
    on = flow.get("on") or flow.get(True) or {}
    run = on.get("workflow_run") or {}
    if run.get("workflows") != ["Check"] or run.get("branches") != ["main"]:
        faults.append("R-01: must run after Check on main")
    if "workflow_dispatch" not in on:
        faults.append("R-03: must allow a manual start")
    if "pypi.org/pypi/skill-o/" not in text:
        faults.append("R-02: must ask PyPI whether the version exists")
    publish = flow["jobs"].get("publish", {})
    if publish.get("permissions", {}).get("id-token") != "write":
        faults.append("R-04: publish job needs id-token: write")
    env = publish.get("environment")
    if (env.get("name") if isinstance(env, dict) else env) != "pypi":
        faults.append("R-04: publish job must use the pypi environment")
    if "--trusted-publishing always" not in text:
        faults.append("R-04: must publish with Trusted Publishing only")
    if re.search(r"secrets\.", text):
        faults.append("R-04: must name no secret")
    if flow["jobs"].get("build", {}).get("permissions", {}).get("id-token"):
        faults.append("R-04: build job must not hold an OIDC token")
    return faults


def test_release_workflow_meets_spec():
    assert release_faults(WORKFLOW.read_text()) == []


def test_planted_token_upload_is_refused():
    planted = WORKFLOW.read_text().replace(
        "uv publish --trusted-publishing always dist/*",
        "uv publish --token ${{ secrets.PYPI_TOKEN }} dist/*")
    faults = release_faults(planted)
    assert any("Trusted Publishing" in f for f in faults)
    assert any("no secret" in f for f in faults)


def versions_agree(pyproject: str, init: str) -> bool:
    declared = tomllib.loads(pyproject)["project"]["version"]
    found = re.search(r'__version__ = "([^"]+)"', init)
    return bool(found) and found.group(1) == declared


def test_versions_agree():
    assert versions_agree((ROOT / "pyproject.toml").read_text(),
                          (ROOT / "src" / "skill_o" / "__init__.py").read_text())


def test_planted_version_mismatch_is_caught():
    assert not versions_agree('[project]\nversion = "1.0.0"\n', '__version__ = "0.9.9"\n')
