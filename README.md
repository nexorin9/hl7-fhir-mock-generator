# HL7/FHIR Interface Mock Data Generator

医院接口 Mock 数据生成器 - 自动生成符合 HL7 v2.x 和 FHIR R4 规范的测试数据。

## 项目简介

本工具用于在医院信息系统接口上线前的 QA 测试场景中，自动生成逼真的 HL7 v2.x 和 FHIR JSON mock 测试数据。支持：

- **Schema 解析**：内置常见段定义（MSH、PID、PV1、OBX、ORC 等），支持 FHIR Profile 解析
- **数据分布学习**：从历史消息中学习字段值域分布，生成更逼真的数据
- **边界案例注入**：生成故意违反 Schema 约束的测试消息，验证接口健壮性
- **CLI + Web 界面**：支持命令行和 Web 界面两种使用方式

## 技术栈

- **Python**：核心引擎（Schema 解析、数据生成、流水线）
- **TypeScript/Node.js**：CLI 用户界面

## 快速开始

### 安装

```bash
# Python 依赖
pip install -r requirements.txt

# Node.js 依赖
npm install

# 编译 TypeScript
npm run build
```

### 基础使用

```bash
# 生成 HL7 Mock 消息
hl7mock generate --schema data/schemas/msh.json --count 10 --output output/

# 生成 FHIR Mock 数据
hl7mock generate --schema data/schemas/patient_fhir.json --count 5 --type fhir

# 学习数据分布
hl7mock distribution --input data/inputs/sample_hl7.txt --output data/distributions/

# 验证消息合规性
hl7mock validate --input output.hl7 --schema data/schemas/msh.json
```

## 项目结构

```
hl7-fhir-mock-generator/
├── data/                    # 示例数据
│   ├── schemas/            # HL7/FHIR Schema 文件
│   ├── distributions/      # 数据分布文件
│   └── inputs/             # 输入样本
├── templates/              # 消息模板
├── src/
│   ├── python/             # Python 核心模块
│   │   ├── hl7/            # HL7 Schema 解析器
│   │   ├── fhir/           # FHIR Schema 解析器
│   │   ├── generator/      # Mock 数据生成器
│   │   ├── config/          # 配置解析
│   │   ├── distribution/     # 数据分布学习
│   │   └── utils/           # 工具模块
│   └── ts/                 # TypeScript CLI
├── tests/                  # 测试套件
└── README.md
```

## 功能说明

### CLI 命令

| 命令 | 说明 |
|------|------|
| `hl7mock generate` | 生成 Mock 消息 |
| `hl7mock schema` | 解析并显示 Schema 定义 |
| `hl7mock distribution` | 从历史消息学习数据分布 |
| `hl7mock validate` | 验证消息是否符合 Schema |

### 边界案例注入

使用 `--boundary-ratio` 参数控制边界案例比例：

```bash
hl7mock generate --schema data/schemas/msh.json --count 100 --boundary-ratio 0.1
```

### Web 界面

启动 Python HTTP 服务后访问 `src/web/index.html`：

```bash
python -m http.server 8080 --directory src/web
```

## 示例数据

本项目在 `data/` 目录下提供了示例 Schema 和消息：

- `data/schemas/msh.json` - MSH 段定义
- `data/schemas/pid.json` - PID 段定义
- `data/schemas/patient_fhir.json` - FHIR Patient Resource

## License

MIT License

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8qaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |