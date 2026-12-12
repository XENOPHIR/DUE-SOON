# Dependency scan

**Tool:** [pip-audit](https://pypi.org/project/pip-audit/) 2.10. It checks every pinned package
against the Python Packaging Advisory Database.

**When:** in CI on every push and pull request (step "Dependency vulnerability scan" of the job
"Lint, tests and dependency scan"). A known vulnerability fails the pipeline, so nothing with one
can be merged.

**What:** `requirements.txt`, the exact versions that go into the container. Before the 1.0.0
release the development tools in `requirements-dev.txt` were scanned as well.

## Results

| Date | Release | File | Packages | Result |
| --- | --- | --- | --- | --- |
| 2026-12-12 | 0.1.0 | `requirements.txt` | 37 | No known vulnerabilities found |
| 2026-12-12 | 0.2.0 | `requirements.txt` | 38 | No known vulnerabilities found |
| 2026-12-12 | 1.0.0 | `requirements.txt` | 38 | No known vulnerabilities found |
| 2026-12-12 | 1.0.0 | `requirements-dev.txt` | 76 | No known vulnerabilities found |

## Findings and what was done

No vulnerabilities were found, so no package had to be upgraded or excepted.

| Advisory | Package | Decision | Date |
| --- | --- | --- | --- |
| none | | | |

## What happens when a finding appears

1. Upgrade the package to a fixed version: raise the lower bound in `pyproject.toml` if needed,
   recompile the pinned files with `uv pip compile` and run the tests.
2. If there is no fixed version yet, check whether DUE-SOON uses the affected code. If it does
   not, ignore that advisory with `pip-audit --ignore-vuln <ID>` and record the advisory, the reason
   and a date to check again in the table above.
3. Every finding and decision goes into the table above.
