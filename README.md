# UnitBridgeLedger

**Convert scientific table units without mixing dimensions.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

Use an explicit unit registry (length, area, time, mass, concentration fraction, temperature and pressure) and convert via canonical SI units. Support affine absolute temperature and separately temperature intervals; reject dimension mismatch with row witnesses.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
unitbridgeledger examples/clean.json
unitbridgeledger examples/flagged.json --json
```

Or run without installing: `python unitbridgeledger.py examples/clean.json`.

## Input contract

rows [{id,value,from,to}]; supported m/cm/mm/km, m2/km2/ha, s/min/h, kg/g/mg, fraction/percent/ppm, K/degC/degF, deltaK/deltaC/deltaF, Pa/kPa/hPa. No guessed aliases. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from unitbridgeledger import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
rows: 3
converted: 3
flagged: 0
exit: 0
```
### Flagged fixture

```text
rows: 2
converted: 0
flagged: 2
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Limited explicit unit set; temperature absolute and interval are distinct dimensions. Fraction units represent the same dimensionless basis only. Does not parse compound units or material-dependent conversions.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.

Primary reference: [BIPM SI Brochure](https://www.bipm.org/en/publications/si-brochure/). This small explicit unit registry is not a substitute for a general dimensional analysis library.
