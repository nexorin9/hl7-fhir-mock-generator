# Python API 参考

## 模块列表

### Core Modules

- `src.python.hl7.schema_parser` - HL7 v2.x Schema 解析器
- `src.python.fhir.schema_parser` - FHIR R4/R4B Schema 解析器
- `src.python.distribution.learner` - 数据分布学习器
- `src.python.generator.hl7_generator` - HL7 Mock 消息生成器
- `src.python.generator.fhir_generator` - FHIR Mock 数据生成器
- `src.python.config.config_parser` - 配置文件解析器
- `src.python.pipeline` - 端到端生成流水线
- `src.python.cli` - Python CLI 入口

### Utility Modules

- `src.python.utils.logger` - 日志模块
- `src.python.utils.errors` - 异常类

### Generator Modules

- `src.python.generator.boundary_injector` - 边界案例注入器
- `src.python.generator.reference_resolver` - FHIR 引用解析器
- `src.python.generator.hl7_id_generator` - HL7 消息 ID 生成器

---

## HL7SchemaParser

```python
from src.python.hl7.schema_parser import HL7SchemaParser
```

### 方法

#### `get_segment(name: str) -> Optional[SegmentDef]`
获取指定段定义。

#### `get_all_segments() -> List[SegmentDef]`
获取所有已加载的段定义。

#### `load_segment_from_json(json_data: Dict) -> SegmentDef`
从 JSON 数据加载段定义。

#### `load_segment_from_file(file_path: str) -> SegmentDef`
从 JSON 文件加载段定义。

#### `validate_message(message_segments: List[Dict]) -> Dict`
验证 HL7 消息片段。

#### `parse_hl7_message(message_text: str) -> List[Dict]`
解析 HL7 消息文本为结构化数据。

#### `get_data_type_info(data_type: str) -> Dict`
获取数据类型信息。

---

## FHIRSchemaParser

```python
from src.python.fhir.schema_parser import FHIRSchemaParser
```

### 方法

#### `get_definition(resource_type: str) -> Optional[StructureDefinition]`
获取资源定义。

#### `get_all_definitions() -> List[StructureDefinition]`
获取所有已加载的资源定义。

#### `load_profile_from_json(json_data: Dict) -> StructureDefinition`
从 JSON 数据加载 Profile 定义。

#### `load_profile_from_file(file_path: str) -> StructureDefinition`
从 JSON 文件加载 Profile。

#### `validate_resource(resource: Dict) -> Dict`
验证 FHIR 资源是否符合 Schema。

---

## MockDataPipeline

```python
from src.python.pipeline import MockDataPipeline, create_pipeline
```

### 方法

#### `initialize() -> MockDataPipeline`
初始化流水线组件。

#### `generate() -> List[Any]`
执行生成。

#### `save(messages: List[Any]) -> List[str]`
保存生成的消息。

#### `run() -> tuple`
运行完整流水线。

### 示例

```python
from src.python.pipeline import create_pipeline

pipeline = create_pipeline(
    schema_path="data/schemas/msh.json",
    schema_type="hl7",
    count=10,
    boundary_ratio=0.1
)

messages, output_files = pipeline.run()
```

---

## BoundaryInjector

```python
from src.python.generator.boundary_injector import BoundaryInjector
```

### 方法

#### `inject_missing_required(fields, current_values) -> Dict`
缺失必填字段注入。

#### `inject_enum_overflow(fields, current_values) -> Dict`
枚举范围溢出注入。

#### `inject_length_overflow(fields, current_values) -> Dict`
字段长度溢出注入。

#### `inject_data_type_mismatch(fields, current_values) -> Dict`
数据类型错误注入。

#### `inject_cardinality_violation(fields, current_values) -> Dict`
Cardinality 违反注入。

#### `apply_boundary_injections(fields, current_values, injection_types) -> Dict`
应用多个边界案例注入。

### 示例

```python
injector = BoundaryInjector(schema_type="hl7")
injected = injector.apply_boundary_injections(
    fields=fields_list,
    current_values=normal_data,
    injection_types=['missing_required', 'enum_overflow', 'length_overflow']
)
```

---

## ReferenceResolver

```python
from src.python.generator.reference_resolver import ReferenceResolver
```

### 方法

#### `register_resource(resource_type, resource, resource_id) -> str`
注册生成的资源。

#### `add_reference(source_type, source_id, target_type, target_id, path) -> ResourceReference`
添加引用关系。

#### `resolve_reference(target_type, target_id, resource) -> str`
解析引用。

#### `validate_references() -> List[Dict]`
验证所有引用的有效性。

### 示例

```python
resolver = ReferenceResolver()

# 注册 Patient
patient_id = resolver.register_resource("Patient", {"id": "P001"})

# 注册 Observation，引用 Patient
obs_id = resolver.register_resource("Observation", {"id": "O001"})
resolver.add_reference("Observation", obs_id, "Patient", patient_id, "subject")

# 解析引用
ref = resolver.resolve_reference("Patient", patient_id)
```

---

## 日志模块

```python
from src.python.utils.logger import get_logger, configure_logging
```

### 配置

```python
configure_logging(
    log_dir="logs/",
    cli_mode=True,
    default_level=logging.INFO
)
```

### 获取日志记录器

```python
logger = get_logger(__name__)
logger.info("消息")
```

---

## 异常类

```python
from src.python.utils.errors import (
    GeneratorError,
    SchemaError,
    ValidationError,
    ConfigError,
    GenerationError,
    TemplateError,
    DistributionError,
    ReferenceError
)
```

### 使用示例

```python
from src.python.utils.errors import SchemaError, format_error

try:
    parser.load_segment_from_file("invalid.json")
except SchemaError as e:
    print(format_error(e))
```