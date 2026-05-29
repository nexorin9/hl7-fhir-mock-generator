# CLI 命令参考

## 全局选项

```
hl7mock [--help] [--version] [--verbose] [--config CONFIG]
```

## 子命令

### generate - 生成 Mock 数据

生成 HL7 v2.x 或 FHIR R4 格式的 Mock 测试数据。

```
hl7mock generate [OPTIONS]
```

**选项：**

| 选项 | 简写 | 说明 | 默认值 |
|------|------|------|--------|
| `--schema` | `-s` | Schema 文件路径 | 内置 Schema |
| `--type` | `-t` | 数据类型：`hl7` 或 `fhir` | `auto` |
| `--count` | `-c` | 生成数量 | `10` |
| `--output` | `-o` | 输出目录 | `output/` |
| `--format` | `-f` | 输出格式：`json`、`hl7`、`txt` | `json` |
| `--distribution` | `-d` | 分布数据文件路径 | 无 |
| `--boundary-ratio` | `-b` | 边界案例比例（0.0-1.0） | `0.0` |
| `--seed` | 无 | 随机种子（用于复现） | 无 |
| `--template` | 无 | 消息模板文件路径 | 无 |

**示例：**

```bash
# 基本用法
hl7mock generate --count 10

# 使用自定义 Schema
hl7mock generate --schema data/schemas/msh.json --count 20

# 生成 FHIR 数据
hl7mock generate --type fhir --count 5

# 生成边界案例
hl7mock generate --boundary-ratio 0.1 --count 100

# 指定输出目录和格式
hl7mock generate --output results/ --format hl7 --count 50
```

### schema - Schema 管理

查看和管理 HL7/FHIR Schema 定义。

```
hl7mock schema [OPTIONS]
```

**选项：**

| 选项 | 说明 |
|------|------|
| `--list` | 列出所有可用 Schema |
| `--name` | 查看特定 Schema 的详细信息 |
| `--export` | 导出 Schema 到文件 |

**示例：**

```bash
# 列出所有 Schema
hl7mock schema --list

# 查看 MSH 段定义
hl7mock schema --name MSH

# 导出 Schema
hl7mock schema --name MSH --export msh_schema.json
```

### distribution - 分布学习

从历史消息学习字段值域分布。

```
hl7mock distribution [OPTIONS]
```

**选项：**

| 选项 | 说明 | 默认值 |
|------|------|--------|
| `--input` | 输入消息文件 | 必需 |
| `--output` | 输出分布文件 | `distribution.json` |
| `--type` | 输入类型：`hl7` 或 `fhir` | `auto` |

**示例：**

```bash
# 学习 HL7 消息分布
hl7mock distribution --input data/inputs/sample_hl7.txt --output my_distribution.json

# 学习 FHIR 资源分布
hl7mock distribution --input data/inputs/sample_fhir.json --type fhir --output fhir_dist.json
```

### validate - 消息验证

验证 HL7 或 FHIR 消息是否符合 Schema 定义。

```
hl7mock validate [OPTIONS]
```

**选项：**

| 选项 | 说明 | 默认值 |
|------|------|--------|
| `--input` | 输入消息文件 | 必需 |
| `--type` | 消息类型：`hl7` 或 `fhir` | `auto` |
| `--schema` | 指定验证用的 Schema | 内置 Schema |

**示例：**

```bash
# 验证 HL7 消息
hl7mock validate --input output/mock.hl7 --type hl7

# 验证 FHIR 资源
hl7mock validate --input output/mock.json --type fhir
```

### info - 系统信息

显示系统信息和可用资源。

```
hl7mock info
```

**示例：**

```bash
hl7mock info
```

输出示例：
```
HL7/FHIR Mock Data Generator
Version: 0.1.0

Supported Standards:
  - HL7 v2.3, v2.4, v2.5, v2.5.1
  - FHIR R4, R4B

Built-in Schemas:
  - HL7: MSH, PID, PV1, OBX, ORC, OBR, NK1, AL1, DG1
  - FHIR: Patient, Observation, Encounter

Statistics:
  - Schemas: 11
  - Distribution types: 5
```

## 配置文件

支持使用 YAML 配置文件（`config.yaml`）：

```yaml
generator:
  schema: data/schemas/msh.json
  type: hl7
  count: 100
  boundary_ratio: 0.1
  output: output/
  format: json

distribution:
  input: data/inputs/history.txt
  output: learned_distribution.json

logging:
  level: INFO
  file: logs/generator.log
```

使用配置文件：

```bash
hl7mock generate --config config.yaml
```