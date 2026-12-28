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


def releases_tool():
    import importlib.util
    spec = importlib.util.spec_from_file_location("releases", ROOT / "tools" / "releases.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_every_version_gets_a_github_release():
    """Spec 001 R-07: Release creates the missing GitHub releases with its own token, after PyPI has the package."""
    flow = yaml.safe_load(WORKFLOW.read_text())
    job = flow["jobs"]["github-release"]
    assert job["permissions"] == {"contents": "write"} and set(job["needs"]) == {"build", "publish"}
    assert "needs.publish.result == 'success' || needs.publish.result == 'skipped'" in job["if"]
    steps = job["steps"]
    assert steps[0]["with"]["fetch-depth"] == 0 and any("tools/releases.py publish" in s.get("run", "") for s in steps)
    tool = releases_tool()
    changelog = (ROOT / "CHANGELOG.md").read_text()
    versions = [v for v, _ in tool.numbered_entries(changelog)]
    assert versions[0] == re.search(r'^version: "([^"]+)"', (ROOT / "SPECIFICATION.md").read_text(), re.M).group(1)
    assert "Site" not in versions and not any("draft" in v for v in versions)
    assert tool.missing(changelog, {"v1.0.0"})[:2] == ["1.1", "1.2"]  # what was missing on 18 December 2026
    assert tool.missing(changelog, {tool.tag(v) for v in versions}) == []
    assert tool.tag("1.2") == "v1.2.0" and tool.tag("1.2.1") == "v1.2.1"


def agree_runs_after_a_skipped_publish(job: dict) -> bool:
    """GitHub skips a job whose ancestor was skipped unless its condition calls always() (spec 001 R-08)."""
    condition = str(job.get("if", ""))
    return "always()" in condition and "needs.github-release.result == 'success'" in condition


def test_the_release_check_catches_each_disagreement():
    """Spec 001 R-08: each planted disagreement is reported, and agreement reports nothing."""
    tool = releases_tool()
    assert tool.agreement_faults("1.2", "1.2.0", "1.2.0", "v1.2.0", "1.2") == []
    assert tool.agreement_faults("1.2", "1.2.0", "1.2.0", "v1.0.0", "1.2") == ["GitHub's latest release is v1.0.0, not v1.2.0"]
    assert tool.agreement_faults("1.2", "1.2.0", "1.1.0", "v1.2.0", "1.2") == ["PyPI's latest skill-o is 1.1.0, not 1.2.0"]
    assert tool.agreement_faults("1.2", "1.2.0", "1.2.0", "v1.2.0", "1.1") == ["skill-ontology.ai shows version 1.1, not 1.2"]
    assert tool.agreement_faults("1.3", "1.2.0", "1.2.0", "v1.2.0", "1.3")[0].startswith("SPECIFICATION.md says 1.3")
    assert tool.site_version('<a class="version" href="/#release">Version 1.2</a>') == "1.2" and tool.site_version(None) is None
    flow = yaml.safe_load(WORKFLOW.read_text())
    agree = flow["jobs"]["agree"]
    assert agree["needs"] == "github-release" and agree_runs_after_a_skipped_publish(agree)
    # Planted fault, as first written: with no condition, a skipped publish skipped the check.
    assert not agree_runs_after_a_skipped_publish({k: v for k, v in agree.items() if k != "if"})
    assert "releases.py agree --wait" in flow["jobs"]["agree"]["steps"][-1]["run"]
    daily = yaml.safe_load((ROOT / ".github" / "workflows" / "releases-agree.yml").read_text())
    assert "schedule" in (daily.get("on") or daily.get(True)) and "releases.py agree" in daily["jobs"]["agree"]["steps"][-1]["run"]


def tool_versions(texts: list[str]) -> dict[str, set[str]]:
    """The versions the workflows name for each action, for uv and for each pinned Python package."""
    named: dict[str, set[str]] = {}
    for text in texts:
        for tool, version in re.findall(r"uses: ([\w./-]+)@(\S+)", text) + re.findall(r"([\w-]+)==([\w.]+)", text):
            named.setdefault(tool, set()).add(version)
        for version in re.findall(r"setup-uv@\S+\s+with:\s+version: \"([\d.]+)\"", text):
            named.setdefault("uv", set()).add(version)
    return named


def test_every_workflow_names_one_version_of_each_tool():
    """spec 001 R-09"""
    texts = [p.read_text() for p in sorted(WORKFLOW.parent.glob("*.yml"))]
    named = tool_versions(texts)
    assert {"actions/checkout", "uv", "markdown"} <= set(named)
    assert {tool: versions for tool, versions in named.items() if len(versions) > 1} == {}
    left_behind = tool_versions([*texts, "- uses: actions/checkout@v1\n- run: pip install markdown==3.0\n"])
    assert {t for t, v in left_behind.items() if len(v) > 1} == {"actions/checkout", "markdown"}
