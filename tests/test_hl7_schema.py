"""
HL7 Schema Parser Tests
"""

import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / 'src' / 'python'))

from hl7.schema_parser import HL7SchemaParser, FieldDef, SegmentDef


class TestHL7SchemaParser:
    """HL7 Schema Parser 测试"""

    def test_parser_initialization(self):
        """测试解析器初始化"""
        parser = HL7SchemaParser()
        assert parser is not None
        assert len(parser.segments) > 0

    def test_get_builtin_segments(self):
        """测试获取内置段定义"""
        parser = HL7SchemaParser()
        segments = parser.get_all_segments()
        assert len(segments) > 0

    def test_get_segment(self):
        """测试获取特定段定义"""
        parser = HL7SchemaParser()
        msh = parser.get_segment('MSH')
        assert msh is not None
        assert msh.name == 'MSH'

    def test_msh_fields(self):
        """测试 MSH 段字段"""
        parser = HL7SchemaParser()
        msh = parser.get_segment('MSH')
        assert msh is not None
        assert len(msh.fields) > 0

        # 检查必填字段
        required_fields = msh.get_required_fields()
        assert len(required_fields) > 0

        # 检查 MSH-1 和 MSH-2
        field1 = msh.get_field(1)
        assert field1 is not None
        assert field1.name == 'FieldSeparator'
        assert field1.required == True

        field2 = msh.get_field(2)
        assert field2 is not None
        assert field2.name == 'EncodingCharacters'
        assert field2.required == True

    def test_pid_fields(self):
        """测试 PID 段字段"""
        parser = HL7SchemaParser()
        pid = parser.get_segment('PID')
        assert pid is not None
        assert len(pid.fields) > 0

        # 检查必填字段
        required_fields = pid.get_required_fields()
        assert len(required_fields) > 0

    def test_load_segment_from_json(self):
        """测试从 JSON 加载段定义"""
        parser = HL7SchemaParser()
        json_data = {
            "name": "TEST",
            "description": "Test Segment",
            "fields": [
                {"position": 1, "name": "TestField1", "data_type": "ST", "length": 10, "required": True},
                {"position": 2, "name": "TestField2", "data_type": "NM", "length": 5, "required": False}
            ]
        }
        segment = parser.load_segment_from_json(json_data)
        assert segment.name == "TEST"
        assert len(segment.fields) == 2

    def test_parse_hl7_message(self):
        """测试解析 HL7 消息"""
        message = "MSH|^~\\&|HIS|HOSPITAL|LIS|LAB|20250530120000||ORU^R01|MSG000123|P|2.5"
        segments = HL7SchemaParser.parse_hl7_message(message)

        assert len(segments) == 1
        assert segments[0]['name'] == 'MSH'
        # 解析后 fields[1] 是空字符串（MSH.1 是字段分隔符，在 split 时为空）
        # MSH.2 = "^~\&" 在 fields[2]
        assert segments[0]['fields'][2] == '^~\\&'
        assert segments[0]['fields'][3] == 'HIS'

    def test_validate_message(self):
        """测试消息验证"""
        parser = HL7SchemaParser()

        # 有效消息片段
        valid_segments = [
            {'name': 'MSH', 'fields': {
                1: '|',
                2: '^~\\&',
                9: 'ORU^R01',
                10: 'MSG001',
                11: 'P',
                12: '2.5'
            }}
        ]
        result = parser.validate_message(valid_segments)
        assert result['valid'] == True

    def test_data_type_info(self):
        """测试数据类型信息"""
        parser = HL7SchemaParser()
        info = parser.get_data_type_info('ST')
        assert info['name'] == 'String'
        assert info['max_length'] == 200


if __name__ == '__main__':
    pytest.main([__file__, '-v'])