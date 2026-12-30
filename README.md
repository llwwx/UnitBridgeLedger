<div align="center">

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/UnitBridgeLedger/actions/workflows/ci.yml)

<img src="assets/banner.svg" alt="UnitBridgeLedger · A reading and its uncertainty" width="100%">

**Convert measurements and uncertainties together, applying temperature offsets only to the readings and checking unit compatibility.**

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

## One-minute demo

A reading of 32 °F with an uncertainty of 1.8 °F becomes 0 °C with an uncertainty of 1 °C. A 2 ha plot with a 0.05 ha uncertainty becomes 20,000 ± 500 m².

From the checkout with Python 3.11 or later

```bash
python unitbridgeledger.py examples/uncertainty.json --json
```

[Input](examples/uncertainty.json) → [Full report](examples/uncertainty.report.json) · `PASS` · exit `0`.

<img src="assets/concept.svg" alt="32 °F ± 1.8 °F becomes 0 °C ± 1 °C. A plot of 2 ha ± 0.05 ha becomes 20,000 m² ± 500 m²." width="100%">

> Apply the offset to the temperature reading only. For uncertainty, multiply by the absolute scale factor.

<details>
<summary>Inspect the JSON example</summary>

Input

```json
{"rows":[{"id":"probe","value":32,"from":"degF","to":"degC","uncertainty":1.8},{"id":"plot","value":2,"from":"ha","to":"m2","uncertainty":0.05}]}
```

Reported `summary`

```json
{"rows":2,"converted":2,"flagged":0,"converted_uncertainties":2}
```

</details>

## Why the offset applies once

Add optional `uncertainty` to any row as a finite, nonnegative magnitude in the source unit. For a conversion `y = a·x + b`, `details.rows[].output_uncertainty` is `|a| × uncertainty`. The output includes the original magnitude for comparison. Rows without the field retain their previous structure.

Use `deltaF` and `deltaC` for standalone temperature differences. Do not mix intervals and absolute readings. This operation rescales a supplied uncertainty without estimating confidence or combining independent sources. Values outside the numerical range are flagged per row.

## Why UnitBridgeLedger?

- An area is passed as a length.
- A temperature interval receives an offset.
- A fraction is read as a percent.

## How it works

Use an explicit unit registry (length, area, time, mass, concentration fraction, temperature and pressure) and convert via canonical SI units. Support affine absolute temperature and separately temperature intervals; reject dimension mismatch with row witnesses.

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python unitbridgeledger.py examples/clean.json
python -m pip install .
unitbridgeledger examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
unitbridgeledger examples/flagged.json
```

<img src="assets/demo.svg" alt="UnitBridgeLedger terminal runs, clean.json exits 0 and flagged.json exits 1" width="100%">

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from unitbridgeledger import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["rows"][1]["to"] = "deltaC"
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "rows": 3,
  "converted": 2,
  "flagged": 1
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
unitbridgeledger examples/clean.json --json > report.json
```

## Input and output

Each entry in `rows` supplies `id`, `value`, `from` and `to`. Use the exact unit codes below. Aliases are never inferred.

| Quantity | Accepted codes |
| --- | --- |
| Length | `m`, `cm`, `mm`, `km` |
| Area | `m2`, `km2`, `ha` |
| Time | `s`, `min`, `h` |
| Mass | `kg`, `g`, `mg` |
| Fraction | `fraction`, `percent`, `ppm` |
| Absolute temperature | `K`, `degC`, `degF` |
| Temperature interval | `deltaK`, `deltaC`, `deltaF` |
| Pressure | `Pa`, `kPa`, `hPa` |

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `rows` | array (3) | array (2) |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `rows` | `3` | `2` |
| `converted` | `3` | `0` |
| `flagged` | `0` | `2` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
unitbridgeledger [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

Limited explicit unit set; temperature absolute and interval are distinct dimensions. Fraction units represent the same dimensionless basis only. Does not parse compound units or material-dependent conversions.

## Development

<img src="assets/badges.svg" alt="Python 3.11+, standard library, v0.1.0, 0BSD" width="490">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
