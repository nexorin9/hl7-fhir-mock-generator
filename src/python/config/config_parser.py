"""
Configuration Parser for HL7/FHIR Mock Generator
实现 mock 生成器的配置文件解析，支持 YAML/JSON 格式的配置。
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Union
import json
import os


@dataclass
class SchemaBindingConfig:
    """将 Schema 文件与生成器绑定"""
    schema_type: str  # "hl7" or "fhir"
    schema_file: str  # Schema 文件路径
    segment_names: List[str] = field(default_factory=list)  # 要生成的段名称列表

    def validate(self) -> List[str]:
        """验证配置合法性"""
        errors = []
        if self.schema_type not in ["hl7", "fhir"]:
            errors.append(f"无效的 schema_type: {self.schema_type}，应为 'hl7' 或 'fhir'")
        if not self.schema_file:
            errors.append("schema_file 不能为空")
        elif not os.path.exists(self.schema_file):
            errors.append(f"Schema 文件不存在: {self.schema_file}")
        return errors


@dataclass
class DistributionConfig:
    """将分布数据文件与生成器绑定"""
    distribution_file: str  # 分布数据文件路径
    field_mappings: Dict[str, str] = field(default_factory=dict)  # 字段映射

    def validate(self) -> List[str]:
        """验证配置合法性"""
        errors = []
        if not self.distribution_file:
            errors.append("distribution_file 不能为空")
        elif not os.path.exists(self.distribution_file):
            errors.append(f"分布数据文件不存在: {self.distribution_file}")
        return errors


@dataclass
class GenerationConfig:
    """表示生成配置（消息类型、字段覆盖、边界案例比例等）"""
    message_type: str = "ADT^A01"  # HL7 消息类型
    output_format: str = "txt"  # 输出格式: txt, json, hl7
    output_dir: str = "./output"  # 输出目录
    count: int = 10  # 生成数量
    boundary_ratio: float = 0.0  # 边界案例比例 (0.0 - 1.0)
    schema_binding: Optional[SchemaBindingConfig] = None  # Schema 绑定
    distribution_config: Optional[DistributionConfig] = None  # 分布数据绑定
    field_overrides: Dict[str, Any] = field(default_factory=dict)  # 字段覆盖配置
    seed: Optional[int] = None  # 随机种子

    def validate(self) -> List[str]:
        """验证配置合法性"""
        errors = []
        if self.count < 1:
            errors.append(f"生成数量必须 >= 1，当前值: {self.count}")
        if self.count > 10000:
            errors.append(f"生成数量过大，最大支持 10000，当前值: {self.count}")
        if not (0.0 <= self.boundary_ratio <= 1.0):
            errors.append(f"边界案例比例必须在 0.0-1.0 之间，当前值: {self.boundary_ratio}")
        if self.output_format not in ["txt", "json", "hl7"]:
            errors.append(f"不支持的输出格式: {self.output_format}，应为 'txt'、'json' 或 'hl7'")
        if self.schema_binding:
            errors.extend(self.schema_binding.validate())
        if self.distribution_config:
            errors.extend(self.distribution_config.validate())
        return errors


class ConfigLoader:
    """配置文件加载器"""

    @staticmethod
    def load_from_file(file_path: str) -> GenerationConfig:
        """
        从文件加载配置

        Args:
            file_path: 配置文件路径（支持 .yaml, .yml, .json）

        Returns:
            GenerationConfig 对象
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"配置文件不存在: {file_path}")

        ext = os.path.splitext(file_path)[1].lower()
        if ext in ['.yaml', '.yml']:
            return ConfigLoader._load_yaml(file_path)
        elif ext == '.json':
            return ConfigLoader._load_json(file_path)
        else:
            raise ValueError(f"不支持的配置文件格式: {ext}，仅支持 .yaml/.yml/.json")

    @staticmethod
    def _load_yaml(file_path: str) -> GenerationConfig:
        """从 YAML 文件加载配置"""
        try:
            import yaml
        except ImportError:
            raise ImportError("需要安装 pyyaml 库来解析 YAML 文件: pip install pyyaml")

        with open(file_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        return ConfigLoader._parse_config_dict(data)

    @staticmethod
    def _load_json(file_path: str) -> GenerationConfig:
        """从 JSON 文件加载配置"""
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return ConfigLoader._parse_config_dict(data)

    @staticmethod
    def _parse_config_dict(data: Dict[str, Any]) -> GenerationConfig:
        """解析配置字典"""
        # 解析 Schema 绑定
        schema_binding = None
        if 'schema_binding' in data and data['schema_binding']:
            sb_data = data['schema_binding']
            schema_binding = SchemaBindingConfig(
                schema_type=sb_data.get('schema_type', 'hl7'),
                schema_file=sb_data.get('schema_file', ''),
                segment_names=sb_data.get('segment_names', [])
            )

        # 解析分布配置
        distribution_config = None
        if 'distribution_config' in data and data['distribution_config']:
            dc_data = data['distribution_config']
            distribution_config = DistributionConfig(
                distribution_file=dc_data.get('distribution_file', ''),
                field_mappings=dc_data.get('field_mappings', {})
            )

        # 解析主配置
        config = GenerationConfig(
            message_type=data.get('message_type', 'ADT^A01'),
            output_format=data.get('output_format', 'txt'),
            output_dir=data.get('output_dir', './output'),
            count=data.get('count', 10),
            boundary_ratio=data.get('boundary_ratio', 0.0),
            schema_binding=schema_binding,
            distribution_config=distribution_config,
            field_overrides=data.get('field_overrides', {}),
            seed=data.get('seed')
        )

        return config

    @staticmethod
    def load_cli_args(args: Any) -> GenerationConfig:
        """
        从 CLI 参数加载配置

        Args:
            args: argparse.Namespace 对象或类似结构

        Returns:
            GenerationConfig 对象
        """
        config = GenerationConfig(
            message_type=getattr(args, 'message_type', 'ADT^A01'),
            output_format=getattr(args, 'output_format', 'txt'),
            output_dir=getattr(args, 'output_dir', './output'),
            count=getattr(args, 'count', 10),
            boundary_ratio=getattr(args, 'boundary_ratio', 0.0),
            seed=getattr(args, 'seed', None)
        )

        # 如果 CLI 指定了 schema 文件
        if hasattr(args, 'schema') and args.schema:
            config.schema_binding = SchemaBindingConfig(
                schema_type='hl7' if args.schema.endswith('.json') else 'hl7',
                schema_file=args.schema,
                segment_names=[]
            )

        # 如果 CLI 指定了 distribution 文件
        if hasattr(args, 'distribution') and args.distribution:
            config.distribution_config = DistributionConfig(
                distribution_file=args.distribution,
                field_mappings={}
            )

        return config

    @staticmethod
    def merge_configs(file_config: GenerationConfig, cli_config: GenerationConfig) -> GenerationConfig:
        """
        合并配置文件和 CLI 参数，CLI 参数优先级更高

        Args:
            file_config: 从文件加载的配置
            cli_config: 从 CLI 参数加载的配置

        Returns:
            合并后的配置
        """
        merged = GenerationConfig(
            message_type=cli_config.message_type if cli_config.message_type != 'ADT^A01' else file_config.message_type,
            output_format=cli_config.output_format if cli_config.output_format != 'txt' else file_config.output_format,
            output_dir=cli_config.output_dir if cli_config.output_dir != './output' else file_config.output_dir,
            count=cli_config.count if cli_config.count != 10 else file_config.count,
            boundary_ratio=cli_config.boundary_ratio if cli_config.boundary_ratio != 0.0 else file_config.boundary_ratio,
            schema_binding=cli_config.schema_binding if cli_config.schema_binding else file_config.schema_binding,
            distribution_config=cli_config.distribution_config if cli_config.distribution_config else file_config.distribution_config,
            seed=cli_config.seed if cli_config.seed is not None else file_config.seed
        )

        # 合并字段覆盖配置
        merged.field_overrides = dict(file_config.field_overrides)
        merged.field_overrides.update(cli_config.field_overrides)

        return merged

    @staticmethod
    def save_to_file(config: GenerationConfig, file_path: str) -> None:
        """
        保存配置到文件

        Args:
            config: GenerationConfig 对象
            file_path: 输出文件路径
        """
        data = {
            'message_type': config.message_type,
            'output_format': config.output_format,
            'output_dir': config.output_dir,
            'count': config.count,
            'boundary_ratio': config.boundary_ratio,
            'field_overrides': config.field_overrides,
            'seed': config.seed
        }

        if config.schema_binding:
            data['schema_binding'] = {
                'schema_type': config.schema_binding.schema_type,
                'schema_file': config.schema_binding.schema_file,
                'segment_names': config.schema_binding.segment_names
            }

        if config.distribution_config:
            data['distribution_config'] = {
                'distribution_file': config.distribution_config.distribution_file,
                'field_mappings': config.distribution_config.field_mappings
            }

        ext = os.path.splitext(file_path)[1].lower()
        if ext in ['.yaml', '.yml']:
            try:
                import yaml
                with open(file_path, 'w', encoding='utf-8') as f:
                    yaml.dump(data, f, allow_unicode=True, default_flow_style=False)
            except ImportError:
                raise ImportError("需要安装 pyyaml 库来保存 YAML 文件")
        elif ext == '.json':
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        else:
            raise ValueError(f"不支持的配置文件格式: {ext}")


def demo():
    """演示配置加载器的使用"""
    print("=== Configuration Parser Demo ===")
    print()

    # 创建示例配置
    config = GenerationConfig(
        message_type="ORU^R01",
        output_format="json",
        output_dir="./output",
        count=100,
        boundary_ratio=0.1,
        schema_binding=SchemaBindingConfig(
            schema_type="hl7",
            schema_file="./data/schemas/msh.json",
            segment_names=["MSH", "PID", "OBX"]
        ),
        distribution_config=DistributionConfig(
            distribution_file="./data/distributions/msh_distribution.json",
            field_mappings={"MSH.3": "sending_application"}
        ),
        field_overrides={"MSH.3": "CUSTOM_HIS"},
        seed=42
    )

    # 验证配置
    errors = config.validate()
    if errors:
        print("配置验证失败:")
        for err in errors:
            print(f"  - {err}")
    else:
        print("配置验证通过")
    print()

    # 保存配置
    config_file = "./test_config.json"
    ConfigLoader.save_to_file(config, config_file)
    print(f"配置已保存到: {config_file}")
    print()

    # 加载配置
    loaded_config = ConfigLoader.load_from_file(config_file)
    print("加载的配置:")
    print(f"  message_type: {loaded_config.message_type}")
    print(f"  output_format: {loaded_config.output_format}")
    print(f"  count: {loaded_config.count}")
    print(f"  boundary_ratio: {loaded_config.boundary_ratio}")
    print(f"  seed: {loaded_config.seed}")
    if loaded_config.schema_binding:
        print(f"  schema_binding: {loaded_config.schema_binding.schema_type} - {loaded_config.schema_binding.schema_file}")
    print()

    # 测试合并
    print("=== 配置合并测试 ===")
    cli_args = type('obj', (object,), {
        'message_type': 'ADT^A01',
        'output_format': 'hl7',
        'output_dir': './cli_output',
        'count': 5,
        'boundary_ratio': 0.2,
        'seed': 123,
        'schema': None,
        'distribution': None
    })()

    cli_config = ConfigLoader.load_cli_args(cli_args)
    merged = ConfigLoader.merge_configs(loaded_config, cli_config)
    print(f"合并后 message_type: {merged.message_type}")
    print(f"合并后 output_dir: {merged.output_dir}")
    print(f"合并后 count: {merged.count}")
    print(f"合并后 boundary_ratio: {merged.boundary_ratio}")
    print(f"合并后 seed: {merged.seed}")


if __name__ == '__main__':
    demo()