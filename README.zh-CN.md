<div align="center">

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/UnitBridgeLedger/actions/workflows/ci.yml)

<img src="assets/banner.zh-CN.svg" alt="UnitBridgeLedger · 读数变了，误差怎么换算？" width="100%">

**成对换算测量值与不确定度，核对单位是否兼容，并确保温度偏移量只作用于读数。**

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

</div>

## 一分钟试跑

32 °F 的读数对应 0 °C，1.8 °F 的不确定度对应 1 °C。面积为 2 ± 0.05 ha 的地块转换后为 20,000 ± 500 m²。

在仓库根目录用 Python 3.11 或更高版本运行

```bash
python unitbridgeledger.py examples/uncertainty.json --json
```

[输入](examples/uncertainty.json) → [完整报告](examples/uncertainty.report.json)，`PASS`，退出码 `0`。

<img src="assets/concept.zh-CN.svg" alt="32 °F ± 1.8 °F 换算为 0 °C ± 1 °C。2 ha ± 0.05 ha 的面积换算为 20,000 m² ± 500 m²。" width="100%">

> 只对温度读数应用偏移量。不确定度仅乘以比例因子的绝对值。

<details>
<summary>查看 JSON 示例</summary>

输入

```json
{"rows":[{"id":"probe","value":32,"from":"degF","to":"degC","uncertainty":1.8},{"id":"plot","value":2,"from":"ha","to":"m2","uncertainty":0.05}]}
```

报告中的 `summary`

```json
{"rows":2,"converted":2,"flagged":0,"converted_uncertainties":2}
```

</details>

## 为什么偏移只用一次

每行可增加 `uncertainty`，表示用原单位给出的有限、非负绝对量。若换算为 `y = a·x + b`，则 `details.rows[].output_uncertainty` 为 `|a| × uncertainty`，报告同时保留原始不确定度。未提供该字段的行沿用原结构。

单独的温差请使用 `deltaF`、`deltaC`，不要与绝对读数混用。这里只换算给定不确定度，不估计置信水平，也不合并多个来源。数值超出范围时逐行标记。

## 为什么用 UnitBridgeLedger

- 面积被当成长度。
- 温差被加上偏移量。
- 比例被当成百分数。

## 工作原理

按显式单位表先转到同一维度的基准单位，再转为目标单位。绝对温度包含偏移量，温差只按比例换算。维度不匹配时报告会指出相应行。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python unitbridgeledger.py examples/clean.json
python -m pip install .
unitbridgeledger examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
unitbridgeledger examples/flagged.json
```

<img src="assets/demo.zh-CN.svg" alt="UnitBridgeLedger 终端实录，clean.json 退出码 0，flagged.json 退出码 1" width="100%">

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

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

预期摘要

```json
{
  "rows": 3,
  "converted": 2,
  "flagged": 1
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
unitbridgeledger examples/clean.json --json > report.json
```

## 输入与输出

`rows` 的每项包含 `id`、`value`、`from` 和 `to`。单位代码按原文匹配，不自动猜测别名。

| 量 | 可用单位代码 |
| --- | --- |
| 长度 | `m`、`cm`、`mm`、`km` |
| 面积 | `m2`、`km2`、`ha` |
| 时间 | `s`、`min`、`h` |
| 质量 | `kg`、`g`、`mg` |
| 比例 | `fraction`、`percent`、`ppm` |
| 绝对温度 | `K`、`degC`、`degF` |
| 温差 | `deltaK`、`deltaC`、`deltaF` |
| 压力 | `Pa`、`kPa`、`hPa` |

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `rows` | 数组 (3) | 数组 (2) |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `rows` | `3` | `2` |
| `converted` | `3` | `0` |
| `flagged` | `0` | `2` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
unitbridgeledger [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

绝对温度和温差属于不同维度。比例换算要求使用同一无量纲基准。工具不解析任意复合单位，也不处理依赖材料属性的换算。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，仅用标准库，版本 0.1.0，0BSD" width="490">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
