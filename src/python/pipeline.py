"""
端到端 Mock 消息生成流水线
加载配置 → 解析 Schema → 加载分布 → 生成消息 → 验证输出 → 写入文件
"""

import json
import yaml
from pathlib import Path
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field

from .hl7.schema_parser import HL7SchemaParser
from .fhir.schema_parser import FHIRSchemaParser
from .distribution.learner import DistributionLearner
from .generator.hl7_generator import HL7MockGenerator
from .generator.fhir_generator import FHIRMockGenerator
from .utils.logger import get_logger, configure_logging
from .utils.errors import (
    GeneratorError, SchemaError, ConfigError, GenerationError,
    format_error
)

logger = get_logger(__name__)


@dataclass
class PipelineConfig:
    """完整流水线配置"""
    schema_path: Optional[str] = None
    schema_type: str = "auto"  # auto, hl7, fhir
    distribution_path: Optional[str] = None
    template_path: Optional[str] = None
    output_dir: str = "output"
    output_format: str = "json"  # json, hl7, txt
    count: int = 10
    boundary_ratio: float = 0.0
    seed: Optional[int] = None
    validation_enabled: bool = True
    template_variables: Dict[str, Any] = field(default_factory=dict)


class SchemaLoader:
    """自动检测并加载 Schema"""

    @staticmethod
    def detect_schema_type(file_path: str) -> str:
        """自动检测 Schema 类型"""
        ext = Path(file_path).suffix.lower()

        if ext == '.json':
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if 'resourceType' in data:
                    return 'fhir'
                if 'fields' in data and 'name' in data:
                    return 'hl7'

        return 'hl7'

    @classmethod
    def load(cls, schema_path: str, schema_type: str = "auto") -> tuple:
        """加载 Schema 返回 (parser, schema_data)"""
        if schema_type == "auto":
            schema_type = cls.detect_schema_type(schema_path)

        if schema_type == "fhir":
            parser = FHIRSchemaParser()
            schema_data = parser.load_profile_from_file(schema_path)
            return parser, schema_data, schema_type
        else:
            parser = HL7SchemaParser()
            schema_data = parser.load_segment_from_file(schema_path)
            return parser, schema_data, schema_type


class DistributionLoader:
    """加载预计算的分布数据"""

    @classmethod
    def load(cls, distribution_path: str) -> Dict[str, Any]:
        """加载分布数据"""
        path = Path(distribution_path)
        if path.suffix.lower() in ['.yaml', '.yml']:
            with open(distribution_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        else:
            with open(distribution_path, 'r', encoding='utf-8') as f:
                return json.load(f)


class GeneratorFactory:
    """根据 Schema 类型返回正确的 Generator"""

    @classmethod
    def create(
        cls,
        schema_type: str,
        schema_data: Any,
        distribution_data: Optional[Dict[str, Any]] = None,
        boundary_ratio: float = 0.0,
        seed: Optional[int] = None
    ) -> Any:
        """创建生成器"""
        if schema_type == "fhir":
            return FHIRMockGenerator(
                schema_data=schema_data,
                distribution_data=distribution_data,
                boundary_ratio=boundary_ratio,
                seed=seed
            )
        else:
            return HL7MockGenerator(
                schema_data=schema_data,
                distribution_data=distribution_data,
                boundary_ratio=boundary_ratio,
                seed=seed
            )


class ValidationStep:
    """生成后验证消息合规性"""

    @classmethod
    def validate(
        cls,
        generated_messages: List[Any],
        schema_type: str,
        parser: Any
    ) -> tuple:
        """验证生成的消息，返回 (valid_messages, errors)"""
        valid_messages = []
        errors = []

        for i, msg in enumerate(generated_messages):
            if schema_type == "fhir":
                result = parser.validate_resource(msg)
            else:
                # HL7 validation
                parsed = HL7SchemaParser.parse_hl7_message(msg)
                result = parser.validate_message(parsed)

            if result.get('valid', False):
                valid_messages.append(msg)
            else:
                errors.append({
                    'index': i,
                    'errors': result.get('errors', []),
                    'warnings': result.get('warnings', [])
                })

        return valid_messages, errors


class OutputWriter:
    """支持写入多个文件格式"""

    @classmethod
    def write(
        cls,
        messages: List[Any],
        output_dir: str,
        output_format: str = "json",
        prefix: str = "mock"
    ) -> List[str]:
        """写入消息到文件，返回输出文件路径列表"""
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        output_files = []

        if output_format == "hl7":
            file_path = output_path / f"{prefix}.hl7"
            with open(file_path, 'w', encoding='utf-8') as f:
                for msg in messages:
                    f.write(str(msg) + '\n')
            output_files.append(str(file_path))

        elif output_format == "txt":
            file_path = output_path / f"{prefix}.txt"
            with open(file_path, 'w', encoding='utf-8') as f:
                for msg in messages:
                    f.write(json.dumps(msg, ensure_ascii=False) + '\n')
            output_files.append(str(file_path))

        else:  # json
            file_path = output_path / f"{prefix}.json"
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(messages, f, ensure_ascii=False, indent=2)
            output_files.append(str(file_path))

        return output_files


class MockDataPipeline:
    """Mock 数据生成流水线"""

    def __init__(self, config: PipelineConfig):
        self.config = config
        self.parser = None
        self.schema_data = None
        self.schema_type = None
        self.distribution_data = None
        self.generator = None

    def initialize(self) -> 'MockDataPipeline':
        """初始化流水线组件"""
        logger.info("初始化生成流水线...")

        # 1. 加载 Schema
        if self.config.schema_path:
            self.parser, self.schema_data, self.schema_type = SchemaLoader.load(
                self.config.schema_path,
                self.config.schema_type
            )
            logger.info(f"已加载 Schema: {self.config.schema_path} (类型: {self.schema_type})")

        # 2. 加载分布数据
        if self.config.distribution_path:
            self.distribution_data = DistributionLoader.load(
                self.config.distribution_path
            )
            logger.info(f"已加载分布数据: {self.config.distribution_path}")

        # 3. 创建生成器
        self.generator = GeneratorFactory.create(
            schema_type=self.schema_type,
            schema_data=self.schema_data,
            distribution_data=self.distribution_data,
            boundary_ratio=self.config.boundary_ratio,
            seed=self.config.seed
        )
        logger.info("生成器创建完成")

        return self

    def generate(self) -> List[Any]:
        """执行生成"""
        logger.info(f"开始生成 {self.config.count} 条 Mock 数据...")

        try:
            messages = self.generator.generate(count=self.config.count)

            if self.config.validation_enabled:
                valid_messages, errors = ValidationStep.validate(
                    messages, self.schema_type, self.parser
                )
                if errors:
                    logger.warning(f"发现 {len(errors)} 条无效消息")
                messages = valid_messages

            logger.info(f"成功生成 {len(messages)} 条 Mock 数据")
            return messages

        except Exception as e:
            logger.error(f"生成失败: {format_error(e)}")
            raise GenerationError(f"生成失败: {e}")

    def save(self, messages: List[Any]) -> List[str]:
        """保存生成的消息"""
        return OutputWriter.write(
            messages=messages,
            output_dir=self.config.output_dir,
            output_format=self.config.output_format
        )

    def run(self) -> tuple:
        """运行完整流水线"""
        self.initialize()
        messages = self.generate()
        output_files = self.save(messages)
        return messages, output_files


def create_pipeline(
    schema_path: Optional[str] = None,
    schema_type: str = "auto",
    distribution_path: Optional[str] = None,
    output_dir: str = "output",
    count: int = 10,
    boundary_ratio: float = 0.0,
    seed: Optional[int] = None
) -> MockDataPipeline:
    """创建并配置流水线"""
    config = PipelineConfig(
        schema_path=schema_path,
        schema_type=schema_type,
        distribution_path=distribution_path,
        output_dir=output_dir,
        count=count,
        boundary_ratio=boundary_ratio,
        seed=seed
    )
    return MockDataPipeline(config)


if __name__ == '__main__':
    configure_logging(cli_mode=True)

    # 示例用法
    pipeline = create_pipeline(
        schema_path="data/schemas/msh.json",
        output_dir="output",
        count=5
    )
    messages, files = pipeline.run()
    print(f"生成完成，输出文件: {files}")