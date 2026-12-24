# Python support

Python 3.11 is the minimum. The validator and capture tool use the standard
library, including `tomllib` for sidecars, `json` for account data, `hashlib` for
digests and `urllib.request` for capture. Reading the files requires no Python
package installation.

| Python | GitHub check | What runs |
| --- | --- | --- |
| 3.11 | `ci / python (3.11)` | Required baseline, corpus validation, both test suites, Ruff and mypy |
| 3.12 | `ci / python (3.12)` | Both test suites |

The [workflow](../.github/workflows/ci.yml) runs these jobs independently.
Ruff targets `py311` and mypy targets `3.11` in [pyproject.toml](../pyproject.toml)
so contributors can use either interpreter without raising the minimum.

In a virtual environment, install the development tools with
`python3 -m pip install -r requirements-dev.txt` and run `scripts/check_all.sh`.
To reproduce the test jobs, run both commands under each interpreter.

```sh
python3 -m unittest test_validate
python3 -m unittest discover -s tests -t tests
```
