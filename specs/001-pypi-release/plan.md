# Plan: publish the validator to PyPI

One workflow, `.github/workflows/release.yml`, with two jobs. `build` runs on every successful Check of a push to `main` and on dispatch: it reads the version from `pyproject.toml`, asks PyPI whether that version exists, builds with `uv build`, installs the wheel in a clean environment and validates the examples. `publish` runs only when the version is new: it takes the built files and runs `uv publish --trusted-publishing always` in the `pypi` environment with `id-token: write`. The build job has no OIDC permission, so nothing it runs can publish.

A release is therefore: bump `version` in `pyproject.toml` and `__version__` in `src/skill_o/__init__.py`, add the changelog entry, and push to `main`.
