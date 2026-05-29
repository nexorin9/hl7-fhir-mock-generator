# 配置文件参考

## 概述

HL7/FHIR Mock Generator 支持 YAML 和 JSON 两种配置文件格式。

## 配置文件结构

```yaml
# 生成器配置
generator:
  schema: data/schemas/msh.json       # Schema 文件路径
  type: hl7                           # 类型：hl7 或 fhir
  count: 100                          # 生成数量
  boundary_ratio: 0.1                 # 边界案例比例 (0.0-1.0)
  output: output/                     # 输出目录
  format: json                        # 输出格式：json, hl7, txt
  seed: null                          # 随机种子（用于复现）
  validation_enabled: true            # 是否启用验证

# 分布数据配置
distribution:
  input: data/inputs/history.txt      # 输入消息文件
  output: distribution.json           # 输出分布文件
  type: hl7                           # 输入类型：hl7 或 fhir

# 模板配置
template:
  path: templates/hl7/adt.json       # 模板文件路径
  variables:                          # 模板变量
    sending_application: HIS
    sending_facility: HOSPITAL

# 日志配置
logging:
  level: INFO                         # 日志级别
  file: logs/generator.log           # 日志文件路径
  cli_colors: true                    # CLI 彩色输出
```

## Generator 配置项

| 配置项 | 类型 | 说明 | 默认值 |
|--------|------|------|--------|
| `schema` | string | Schema 文件路径 | 内置 Schema |
| `type` | string | 数据类型：`hl7` 或 `fhir` | `auto` |
| `count` | integer | 生成数量 | `10` |
| `boundary_ratio` | float | 边界案例比例（0.0-1.0） | `0.0` |
| `output` | string | 输出目录 | `output/` |
| `format` | string | 输出格式 | `json` |
| `seed` | integer | 随机种子 | `null` |
| `validation_enabled` | boolean | 是否启用验证 | `true` |

## Distribution 配置项

| 配置项 | 类型 | 说明 | 默认值 |
|--------|------|------|--------|
| `input` | string | 输入消息文件 | 必需 |
| `output` | string | 输出分布文件 | `distribution.json` |
| `type` | string | 输入类型 | `auto` |

## Template 配置项

| 配置项 | 类型 | 说明 | 默认值 |
|--------|------|------|--------|
| `path` | string | 模板文件路径 | 无 |
| `variables` | object | 模板变量键值对 | `{}` |

## Logging 配置项

| 配置项 | 类型 | 说明 | 默认值 |
|--------|------|------|--------|
| `level` | string | 日志级别：DEBUG, INFO, WARNING, ERROR | `INFO` |
| `file` | string | 日志文件路径 | 无 |
| `cli_colors` | boolean | CLI 彩色输出 | `true` |

## 示例配置文件

### 基本用法

```yaml
generator:
  schema: data/schemas/msh.json
  type: hl7
  count: 50
  output: output/
```

### 带边界案例注入

```yaml
generator:
  schema: data/schemas/patient_fhir.json
  type: fhir
  count: 100
  boundary_ratio: 0.15
  output: boundary_tests/
  validation_enabled: true
```

### 使用模板

```yaml
template:
  path: templates/hl7/adt.json
  variables:
    sending_application: HIS
    sending_facility: HOSPITAL
    receiving_application: CIS
    receiving_facility: CLINIC

generator:
  count: 20
  output: output/
```

### 完整配置

```yaml
generator:
  schema: data/schemas/msh.json
  type: hl7
  count: 1000
  boundary_ratio: 0.1
  output: output/
  format: json
  seed: 42
  validation_enabled: true

distribution:
  input: data/inputs/historical_messages.txt
  output: learned_distributions.json
  type: hl7

template:
  path: templates/hl7/adt.json
  variables:
    sending_application: HIS

logging:
  level: DEBUG
  file: logs/generator.log
  cli_colors: true
```