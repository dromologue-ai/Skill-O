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

## Acceptance evidence

- R-01 to R-04: `tests/test_release.py` reads `.github/workflows/release.yml` and checks the trigger, the PyPI version check, the `id-token: write` permission, the `pypi` environment and `--trusted-publishing always`, and that no secret is named. A planted defect (a workflow that publishes with `secrets.PYPI_TOKEN`) is refused by the same check.
- R-05: the "built wheel installs" step in Release fails the job before the publish job runs.
- R-06: `tests/test_release.py::test_versions_agree`, with a planted mismatch shown to fail.
- Live: skill-o 1.0.0 published by the first run, at https://pypi.org/project/skill-o/1.0.0/.

## Set-up outside the repository

PyPI project `skill-o` has a trusted publisher: owner `dromologue-ai`, repository `Skill-O`, workflow `release.yml`, environment `pypi`. This is set once on PyPI by an owner of the project.
