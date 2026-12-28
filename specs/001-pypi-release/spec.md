# Feature specification: publish the validator to PyPI

Feature 001. Status: implemented, 13 December 2026.

## Why

Projects that depend on the reference validator name it as `skill-o` at a version, the way Python packages are normally named. Until 1.0.0 the validator reached PyPI only when someone uploaded it by hand from a laptop, so a project that pinned `skill-o==1.0.0` could not install it. Releases must reach PyPI from the cloud, with no laptop and no stored token.

## Terms

Trusted Publishing is PyPI's way of accepting an upload from a named GitHub workflow, which proves who it is with a short-lived OpenID Connect token. No password or API token is stored.

## Requirements

- **R-01** When Check passes on a push to `main`, the Release workflow publishes the version in `pyproject.toml` to PyPI if PyPI does not have it yet.
- **R-02** If PyPI already has that version, Release builds and checks the package but publishes nothing.
- **R-03** Release can be started by hand (workflow dispatch) and follows the same rule.
- **R-04** Release publishes only through Trusted Publishing, from the `pypi` environment. The repository holds no PyPI token.
- **R-05** Before publishing, the built wheel is installed in a clean environment, reports the version in `pyproject.toml`, and validates the examples.
- **R-06** The version in `pyproject.toml` and `skill_o.__version__` are the same.
- **R-07** Every version of the specification in `CHANGELOG.md` has a GitHub release, tagged `vX.Y.Z` with the package version, at the commit that first set that version in `pyproject.toml`, with the changelog entry as its notes; the current version is the latest release. Release creates any that are missing, after PyPI has the package, with the workflow's own token (18 December 2026). Releases are never made by hand: the 1.0 release was, and the next two were forgotten.
- **R-08** The specification's version, the package version, PyPI's latest `skill-o`, GitHub's latest release and the version the live site shows all name the same release. Release checks this after each run, waiting up to ten minutes for the site and PyPI to catch up, and the Releases agree workflow checks it each day; either fails when they differ.

- **R-09** Every workflow names one version of each action, of uv and of each pinned Python package, so an update is made everywhere or nowhere.

## Acceptance evidence

- R-01 to R-04: `tests/test_release.py` reads `.github/workflows/release.yml` and checks the trigger, the PyPI version check, the `id-token: write` permission, the `pypi` environment and `--trusted-publishing always`, and that no secret is named. A planted defect (a workflow that publishes with `secrets.PYPI_TOKEN`) is refused by the same check.
- R-05: the "built wheel installs" step in Release fails the job before the publish job runs.
- R-06: `tests/test_release.py::test_versions_agree`, with a planted mismatch shown to fail.
- R-07: `tests/test_release.py::test_every_version_gets_a_github_release` reads the workflow's `github-release` job and `tools/releases.py`, and shows that a changelog with a version that has no tag yields that version to create, and site entries and drafts none.
- R-08: `tests/test_release.py::test_the_release_check_catches_each_disagreement` plants each disagreement (GitHub left at v1.0.0, PyPI behind, the site behind, the specification and package apart) and shows the check reports it.
- R-09: `tests/test_release.py::test_every_workflow_names_one_version_of_each_tool` reads every workflow, and shows that a workflow left at an older version is caught.
- Live: skill-o 1.0.0 published by the first run, at https://pypi.org/project/skill-o/1.0.0/.

## Set-up outside the repository

PyPI project `skill-o` has a trusted publisher: owner `dromologue-ai`, repository `Skill-O`, workflow `release.yml`, environment `pypi`. This is set once on PyPI by an owner of the project.
