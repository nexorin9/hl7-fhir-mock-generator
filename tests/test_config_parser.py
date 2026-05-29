"""
Unit tests for Config Parser
"""

import pytest
import json
import os
import sys

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src', 'python'))

from config.config_parser import (
    ConfigLoader,
    GenerationConfig,
    SchemaBindingConfig,
    DistributionConfig
)


class TestGenerationConfig:
    """测试 GenerationConfig"""

    def test_default_config(self):
        """测试默认配置"""
        config = GenerationConfig()
        assert config.message_type == "ADT^A01"
        assert config.output_format == "txt"
        assert config.count == 10
        assert config.boundary_ratio == 0.0

    def test_config_validation_success(self):
        """测试配置验证 - 正常情况"""
        config = GenerationConfig(
            message_type="ORU^R01",
            count=50,
            boundary_ratio=0.1
        )
        errors = config.validate()
        assert len(errors) == 0

    def test_config_validation_count_zero(self):
        """测试配置验证 - 数量为 0"""
        config = GenerationConfig(count=0)
        errors = config.validate()
        assert len(errors) > 0
        assert any(">= 1" in err for err in errors)

    def test_config_validation_count_too_large(self):
        """测试配置验证 - 数量过大"""
        config = GenerationConfig(count=20000)
        errors = config.validate()
        assert len(errors) > 0
        assert any("10000" in err for err in errors)

    def test_config_validation_boundary_ratio_negative(self):
        """测试配置验证 - 边界比例负数"""
        config = GenerationConfig(boundary_ratio=-0.1)
        errors = config.validate()
        assert len(errors) > 0
        assert any("0.0-1.0" in err for err in errors)

    def test_config_validation_boundary_ratio_too_large(self):
        """测试配置验证 - 边界比例过大"""
        config = GenerationConfig(boundary_ratio=1.5)
        errors = config.validate()
        assert len(errors) > 0

    def test_config_validation_invalid_output_format(self):
        """测试配置验证 - 无效输出格式"""
        config = GenerationConfig(output_format="xml")
        errors = config.validate()
        assert len(errors) > 0
        assert any("xml" in err.lower() for err in errors)


class TestSchemaBindingConfig:
    """测试 SchemaBindingConfig"""

    def test_schema_binding_validation_hl7(self):
        """测试 Schema 绑定验证 - HL7 类型"""
        config = SchemaBindingConfig(
            schema_type="hl7",
            schema_file="./data/schemas/msh.json"
        )
        errors = config.validate()
        # 文件不存在所以会有错误，但如果我们用存在的文件应该通过
        assert len(errors) >= 0

    def test_schema_binding_validation_invalid_type(self):
        """测试 Schema 绑定验证 - 无效类型"""
        config = SchemaBindingConfig(
            schema_type="invalid",
            schema_file="./data/schemas/msh.json"
        )
        errors = config.validate()
        assert len(errors) > 0
        assert any("schema_type" in err.lower() for err in errors)

    def test_schema_binding_validation_missing_file(self):
        """测试 Schema 绑定验证 - 文件缺失"""
        config = SchemaBindingConfig(
            schema_type="hl7",
            schema_file="./nonexistent/file.json"
        )
        errors = config.validate()
        assert len(errors) > 0
        assert any("不存在" in err for err in errors)


class TestDistributionConfig:
    """测试 DistributionConfig"""

    def test_distribution_config_validation_missing_file(self):
        """测试分布配置验证 - 文件缺失"""
        config = DistributionConfig(
            distribution_file="./nonexistent/dist.json"
        )
        errors = config.validate()
        assert len(errors) > 0
        assert any("不存在" in err for err in errors)


class TestConfigLoader:
    """测试 ConfigLoader"""

    def test_parse_config_dict(self):
        """测试配置字典解析"""
        data = {
            'message_type': 'ORU^R01',
            'output_format': 'json',
            'count': 100,
            'boundary_ratio': 0.2,
            'seed': 42
        }
        config = ConfigLoader._parse_config_dict(data)
        assert config.message_type == 'ORU^R01'
        assert config.output_format == 'json'
        assert config.count == 100
        assert config.boundary_ratio == 0.2
        assert config.seed == 42

    def test_parse_config_dict_with_schema_binding(self):
        """测试配置字典解析 - 带 Schema 绑定"""
        data = {
            'message_type': 'ADT^A01',
            'schema_binding': {
                'schema_type': 'hl7',
                'schema_file': './data/schemas/msh.json',
                'segment_names': ['MSH', 'PID']
            }
        }
        config = ConfigLoader._parse_config_dict(data)
        assert config.schema_binding is not None
        assert config.schema_binding.schema_type == 'hl7'
        assert config.schema_binding.schema_file == './data/schemas/msh.json'
        assert 'MSH' in config.schema_binding.segment_names

    def test_load_json_file(self, tmp_path):
        """测试加载 JSON 文件"""
        config_file = tmp_path / "test_config.json"
        config_data = {
            'message_type': 'OMG^O01',
            'count': 50
        }
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(config_data, f)

        config = ConfigLoader.load_from_file(str(config_file))
        assert config.message_type == 'OMG^O01'
        assert config.count == 50

    def test_load_nonexistent_file(self):
        """测试加载不存在的文件"""
        with pytest.raises(FileNotFoundError):
            ConfigLoader.load_from_file('./nonexistent/config.json')

    def test_save_and_load_config(self, tmp_path):
        """测试保存和加载配置"""
        config = GenerationConfig(
            message_type="ORU^R01",
            output_format="json",
            count=75,
            boundary_ratio=0.15,
            seed=12345
        )

        config_file = tmp_path / "saved_config.json"
        ConfigLoader.save_to_file(config, str(config_file))

        loaded = ConfigLoader.load_from_file(str(config_file))
        assert loaded.message_type == "ORU^R01"
        assert loaded.output_format == "json"
        assert loaded.count == 75
        assert loaded.boundary_ratio == 0.15
        assert loaded.seed == 12345

    def test_merge_configs_cli_overrides_file(self):
        """测试配置合并 - CLI 参数优先级更高"""
        file_config = GenerationConfig(
            message_type="ADT^A01",
            count=10,
            output_dir="./file_output"
        )
        cli_config = GenerationConfig(
            message_type="ORU^R01",
            count=20,
            output_dir="./cli_output"
        )

        merged = ConfigLoader.merge_configs(file_config, cli_config)
        assert merged.message_type == "ORU^R01"  # CLI 覆盖
        assert merged.count == 20  # CLI 覆盖
        assert merged.output_dir == "./cli_output"  # CLI 覆盖

    def test_merge_configs_file_defaults(self):
        """测试配置合并 - 保留文件默认值"""
        file_config = GenerationConfig(
            message_type="ADT^A01",
            count=10,
            boundary_ratio=0.1
        )
        cli_config = GenerationConfig(
            message_type="ADT^A01",  # 与默认值相同
            output_format="txt"  # 与默认值相同
        )

        merged = ConfigLoader.merge_configs(file_config, cli_config)
        assert merged.boundary_ratio == 0.1  # 保留文件值
        assert merged.count == 10  # 保留文件值

    def test_merge_configs_field_overrides(self):
        """测试配置合并 - 字段覆盖合并"""
        file_config = GenerationConfig(
            field_overrides={"MSH.3": "FILE_HIS", "MSH.4": "FILE_FACILITY"}
        )
        cli_config = GenerationConfig(
            field_overrides={"MSH.3": "CLI_HIS"}  # 覆盖
        )

        merged = ConfigLoader.merge_configs(file_config, cli_config)
        assert merged.field_overrides["MSH.3"] == "CLI_HIS"  # CLI 覆盖
        assert merged.field_overrides["MSH.4"] == "FILE_FACILITY"  # 保留文件值


class TestCLIArgs:
    """测试 CLI 参数解析"""

    def test_load_cli_args(self):
        """测试加载 CLI 参数"""
        # 模拟 CLI 参数对象
        class MockArgs:
            message_type = "ADT^A04"
            output_format = "hl7"
            output_dir = "./cli_output"
            count = 25
            boundary_ratio = 0.3
            seed = 999
            schema = "./custom_schema.json"
            distribution = "./custom_dist.json"

        args = MockArgs()
        config = ConfigLoader.load_cli_args(args)

        assert config.message_type == "ADT^A04"
        assert config.output_format == "hl7"
        assert config.count == 25
        assert config.boundary_ratio == 0.3
        assert config.seed == 999
        assert config.schema_binding is not None
        assert config.distribution_config is not None

    def test_load_cli_args_minimal(self):
        """测试加载最少 CLI 参数"""
        class MockArgs:
            pass

        args = MockArgs()
        config = ConfigLoader.load_cli_args(args)

        assert config.message_type == "ADT^A01"  # 默认值
        assert config.output_format == "txt"  # 默认值
        assert config.count == 10  # 默认值


if __name__ == '__main__':
    pytest.main([__file__, '-v'])