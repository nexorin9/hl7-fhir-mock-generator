"""
Pipeline Tests
"""

import pytest
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / 'src' / 'python'))

from pipeline import (
    PipelineConfig, SchemaLoader, DistributionLoader,
    GeneratorFactory, ValidationStep, OutputWriter, MockDataPipeline
)


class TestSchemaLoader:
    """Schema Loader 测试"""

    def test_detect_schema_type_fhir(self):
        """测试 FHIR Schema 类型检测"""
        schema_data = {
            "resourceType": "Patient",
            "name": "Patient",
            "elements": []
        }
        temp_file = Path('/tmp/test_fhir.json')
        with open(temp_file, 'w') as f:
            json.dump(schema_data, f)

        schema_type = SchemaLoader.detect_schema_type(str(temp_file))
        assert schema_type == 'fhir'

    def test_detect_schema_type_hl7(self):
        """测试 HL7 Schema 类型检测"""
        schema_data = {
            "name": "MSH",
            "description": "Message Header",
            "fields": []
        }
        temp_file = Path('/tmp/test_hl7.json')
        with open(temp_file, 'w') as f:
            json.dump(schema_data, f)

        schema_type = SchemaLoader.detect_schema_type(str(temp_file))
        assert schema_type == 'hl7'


class TestPipelineConfig:
    """Pipeline Config 测试"""

    def test_config_defaults(self):
        """测试默认配置"""
        config = PipelineConfig()
        assert config.schema_type == "auto"
        assert config.count == 10
        assert config.boundary_ratio == 0.0
        assert config.validation_enabled == True

    def test_config_custom(self):
        """测试自定义配置"""
        config = PipelineConfig(
            schema_path="test.json",
            schema_type="fhir",
            count=100,
            boundary_ratio=0.1
        )
        assert config.schema_path == "test.json"
        assert config.schema_type == "fhir"
        assert config.count == 100
        assert config.boundary_ratio == 0.1


class TestOutputWriter:
    """Output Writer 测试"""

    def test_write_json(self, tmp_path):
        """测试 JSON 格式输出"""
        messages = [
            {"resourceType": "Patient", "id": "1"},
            {"resourceType": "Patient", "id": "2"}
        ]
        output_files = OutputWriter.write(
            messages=messages,
            output_dir=str(tmp_path),
            output_format="json",
            prefix="test"
        )
        assert len(output_files) == 1
        assert output_files[0].endswith('.json')

        with open(output_files[0], 'r') as f:
            data = json.load(f)
            assert len(data) == 2


class TestMockDataPipeline:
    """Mock Data Pipeline 测试"""

    def test_pipeline_config(self):
        """测试流水线配置"""
        config = PipelineConfig(
            schema_path=None,
            count=5
        )
        pipeline = MockDataPipeline(config)
        assert pipeline.config.count == 5
        assert pipeline.parser is None


if __name__ == '__main__':
    pytest.main([__file__, '-v'])