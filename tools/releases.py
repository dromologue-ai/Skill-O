#!/usr/bin/env python3
"""Keep the GitHub releases in step with the specification, the package and the site (spec 001 R-07, R-08).

  releases.py publish
      Creates the GitHub release for every numbered version in CHANGELOG.md that has
      none yet, oldest first, at the commit that first set that version in
      pyproject.toml, with the changelog entry as its notes. The current version is
      marked latest. Needs GH_TOKEN with contents: write, and the full Git history.

  releases.py agree [--wait SECONDS]
      Fails unless the specification, the package, PyPI, the latest GitHub release
      and the live site all name the same release. With --wait, keeps asking until
      they agree or the time runs out, since the site and PyPI can lag a push.

Only the Python standard library and the gh command are used.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = "dromologue-ai/Skill-O"
SITE = "https://skill-ontology.ai/"


def numbered_entries(changelog: str) -> list[tuple[str, str]]:
    """Each released version of the specification in CHANGELOG.md, newest first, with its notes.

    Site entries and drafts are not releases of the standard, so they have no GitHub release.
    """
    entries = []
    for block in re.split(r"^## ", changelog, flags=re.M)[1:]:
        heading, _, body = block.partition("\n")
        name = heading.rpartition(", ")[0]
        if re.fullmatch(r"\d+\.\d+", name):
            entries.append((name, body.strip()))
    return entries


def tag(version: str) -> str:
    """The Git tag of a release: the package version, which is the specification's version with a patch number."""
    return f"v{version}.0" if version.count(".") == 1 else f"v{version}"


def missing(changelog: str, existing_tags: set[str]) -> list[str]:
    """Versions that need a GitHub release, oldest first."""
    return [v for v, _ in reversed(numbered_entries(changelog)) if tag(v) not in existing_tags]


def agreement_faults(spec: str, package: str, pypi: str | None, github: str | None, site: str | None) -> list[str]:
    """What stops the five places that name a release from agreeing. Empty when they agree."""
    faults = []
    if tag(spec) != f"v{package}":
        faults.append(f"SPECIFICATION.md says {spec} but pyproject.toml says {package}")
    if pypi != package:
        faults.append(f"PyPI's latest skill-o is {pypi}, not {package}")
    if github != f"v{package}":
        faults.append(f"GitHub's latest release is {github}, not v{package}")
    if site != spec:
        faults.append(f"skill-ontology.ai shows version {site}, not {spec}")
    return faults


def local_versions() -> tuple[str, str]:
    spec = re.search(r'^version: "([^"]+)"', (ROOT / "SPECIFICATION.md").read_text(encoding="utf-8"), re.M).group(1)
    package = re.search(r'^version = "([^"]+)"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"), re.M).group(1)
    return spec, package


def fetch(url: str) -> str | None:
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "skill-o-release-check"}), timeout=30) as r:
            return r.read().decode("utf-8")
    except OSError:
        return None


def site_version(page: str | None) -> str | None:
    found = re.search(r'<a class="version" href="/#release">Version ([^<]+)</a>', page or "")
    return found.group(1) if found else None


def remote_versions() -> tuple[str | None, str | None, str | None]:
    pypi = fetch("https://pypi.org/pypi/skill-o/json")
    github = fetch(f"https://api.github.com/repos/{REPO}/releases/latest")
    return (json.loads(pypi)["info"]["version"] if pypi else None,
            json.loads(github)["tag_name"] if github else None,
            site_version(fetch(SITE + f"?check={int(time.time())}")))


def gh(*args: str, stdin: str | None = None) -> str:
    return subprocess.run(["gh", *args], input=stdin, capture_output=False, stdout=subprocess.PIPE, text=True, check=True).stdout


def first_commit_with(version: str) -> str:
    """The oldest commit whose pyproject.toml carries this package version."""
    commits = subprocess.run(["git", "log", "--reverse", "--format=%H", "-G", rf'^version = "{re.escape(version)}"', "--", "pyproject.toml"],
                             cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    if not commits:
        raise SystemExit(f"no commit sets version {version} in pyproject.toml")
    return commits[0]


def publish() -> None:
    spec, package = local_versions()
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    notes = dict(numbered_entries(changelog))
    existing = set(json.loads(gh("api", f"repos/{REPO}/tags?per_page=100", "--jq", "[.[].name]")))
    for version in missing(changelog, existing):
        package_version = tag(version)[1:]
        body = (f"{notes[version]}\n\nInstall the reference validator with `pip install skill-o=={package_version}`. "
                f"Read the specification at {SITE}specification/.")
        latest = "true" if version == spec else "false"
        print(f"Creating {tag(version)} at {first_commit_with(package_version)} (latest: {latest})")
        gh("api", f"repos/{REPO}/releases", "-f", f"tag_name={tag(version)}", "-f", f"target_commitish={first_commit_with(package_version)}",
           "-f", f"name=Skill-O {version}", "-F", "body=@-", "-f", f"make_latest={latest}", "--jq", ".html_url", stdin=body)


def agree(wait: int) -> int:
    spec, package = local_versions()
    deadline = time.time() + wait
    while True:
        faults = agreement_faults(spec, package, *remote_versions())
        if not faults or time.time() >= deadline:
            break
        time.sleep(30)
    for fault in faults:
        print(f"::error::{fault}")
    print("The specification, package, PyPI, GitHub release and site agree on", spec if not faults else "nothing")
    return 1 if faults else 0


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "publish":
        publish()
    elif command == "agree":
        sys.exit(agree(int(sys.argv[3]) if sys.argv[2:3] == ["--wait"] else 0))
    else:
        sys.exit(__doc__)
