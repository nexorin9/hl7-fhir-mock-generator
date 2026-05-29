# 快速开始指南

## 安装

### 从源码安装

```bash
cd hl7-fhir-mock-generator
pip install -e .
```

### 使用虚拟环境（推荐）

```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate  # Windows

pip install -e .
```

## 快速开始

### 生成 HL7 Mock 消息

```bash
# 使用内置 MSH Schema 生成 10 条 HL7 消息
hl7mock generate --type hl7 --count 10

# 使用自定义 Schema
hl7mock generate --schema data/schemas/msh.json --count 5

# 输出到指定目录
hl7mock generate --schema data/schemas/msh.json --output output/ --count 20
```

### 生成 FHIR Mock 数据

```bash
# 生成 FHIR Patient 资源
hl7mock generate --type fhir --count 10

# 使用自定义 FHIR Profile
hl7mock generate --schema data/schemas/patient_fhir.json --count 5
```

### 查看 Schema 定义

```bash
# 列出所有内置 Schema
hl7mock schema --list

# 查看特定 Schema 详情
hl7mock schema --name MSH

# 导出 Schema 为 JSON
hl7mock schema --name MSH --export msh_schema.json
```

### 学习数据分布

```bash
# 从历史消息学习数据分布
hl7mock distribution --input data/inputs/sample_hl7.txt --output learned_distribution.json

# 使用学习到的分布生成数据
hl7mock generate --distribution learned_distribution.json --count 10
```

### 边界案例注入

```bash
# 生成 10% 边界案例（故意违反 Schema 约束）
hl7mock generate --type hl7 --boundary-ratio 0.1 --count 100

# 生成 20% 边界案例
hl7mock generate --type fhir --boundary-ratio 0.2 --count 50
```

### 验证消息

```bash
# 验证 HL7 消息
hl7mock validate --type hl7 --input output/mock.hl7

# 验证 FHIR 资源
hl7mock validate --type fhir --input output/mock.json
```

## Python API 使用

### 基本用法

```python
from src.python.pipeline import create_pipeline

# 创建流水线
pipeline = create_pipeline(
    schema_path="data/schemas/msh.json",
    schema_type="hl7",
    count=10,
    boundary_ratio=0.1
)

# 运行生成
messages, output_files = pipeline.run()

print(f"生成 {len(messages)} 条消息")
print(f"输出文件: {output_files}")
```

### 使用 FHIR Schema

```python
from src.python.fhir.schema_parser import FHIRSchemaParser
from src.python.generator.fhir_generator import FHIRMockGenerator

# 加载 FHIR Schema
parser = FHIRSchemaParser()
schema = parser.load_profile_from_file("data/schemas/patient_fhir.json")

# 创建生成器
generator = FHIRMockGenerator(schema_data=schema, count=5)

# 生成数据
patients = generator.generate()
```

### 使用边界案例注入

```python
from src.python.generator.boundary_injector import BoundaryInjector

injector = BoundaryInjector(schema_type="hl7")

# 注入边界案例
injected_data = injector.apply_boundary_injections(
    fields=fields_list,
    current_values=normal_data,
    injection_types=['missing_required', 'enum_overflow', 'length_overflow']
)
```