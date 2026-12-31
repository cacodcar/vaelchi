# Publishing Vaelchi

Releases use the `Publish to PyPI` workflow in `.github/workflows/release.yml`.
It runs the full quality workflow on Python 3.12 and 3.13, verifies that the tag
matches the package version, and publishes six tested wheels for Linux x86-64,
macOS arm64 and Windows x86-64 plus one source distribution through PyPI
Trusted Publishing. After PyPI accepts the upload, the workflow attaches the
same seven files to the GitHub release and verifies their SHA-256 digests.
Only the attachment job receives `contents: write` through GitHub Actions'
short-lived `GITHUB_TOKEN`.

## One-time PyPI setup

Register a GitHub publisher using these exact values:

| Field | Value |
| --- | --- |
| PyPI project | `vaelchi` |
| GitHub owner | `cacodcar` |
| GitHub repository | `vaelchi` |
| Workflow filename | `release.yml` |
| GitHub environment | `pypi` |

For the first upload, use a pending publisher on the PyPI account's Publishing
page. No PyPI API token is stored in the repository.

## Release procedure

1. Follow the distribution validation instructions in
   [Quality gates](QUALITY_GATES.md), under "Preparing a release".
2. Keep the package version, README files, and changelog aligned. The PyPI
   description uses `README-PYPI.md` so that it displays one logo.
3. Confirm that the release commit passes the hosted Python matrix.
4. Publish a GitHub release with the matching tag, for example `v0.1.0`.
5. Check the `Publish to PyPI` workflow, the PyPI project page and the seven
   distribution files under **Assets** on the GitHub release.
6. Verify installation from PyPI in a clean environment.

If an upload fails, inspect the failed job before rerunning it. PyPI release
files cannot be overwritten; use a new version for changed distributions.

## Restore missing GitHub release files

If PyPI already has all seven files, open **Actions → Attach GitHub release
assets → Run workflow**. Select `main` and enter the published tag, including
the `v` prefix. For Vaelchi 0.4.0 you can also run the following command.

```sh
gh workflow run release-assets.yml --repo cacodcar/vaelchi --ref main -f tag=v0.4.0
```

The manual workflow downloads the selected version from PyPI and verifies
each file against PyPI's SHA-256 checksum. It skips matching assets and
uploads only missing files. It never builds packages, creates a release or
publishes to PyPI. If an existing filename has a different digest or an
incomplete upload, the job stops before uploading anything. Inspect that
asset on GitHub before retrying.
