"""
Boundary Injector Tests
"""

import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / 'src' / 'python'))

from generator.boundary_injector import BoundaryInjector, create_boundary_injector
from hl7.schema_parser import FieldDef


class TestBoundaryInjector:
    """Boundary Injector 测试"""

    def test_injector_initialization(self):
        """测试注入器初始化"""
        injector = BoundaryInjector(schema_type="hl7")
        assert injector.schema_type == "hl7"
        assert injector.injection_count == 0

    def test_create_boundary_injector(self):
        """测试创建注入器工厂方法"""
        injector = create_boundary_injector(schema_type="fhir")
        assert injector.schema_type == "fhir"

    def test_inject_missing_required(self):
        """测试缺失必填字段注入"""
        injector = BoundaryInjector()
        fields = [
            FieldDef(position=1, name="RequiredField1", data_type="ST", length=100, required=True),
            FieldDef(position=2, name="OptionalField", data_type="ST", length=100, required=False)
        ]
        current_values = {"RequiredField1": "value1", "OptionalField": "value2"}

        result = injector.inject_missing_required(fields, current_values)

        # 必填字段应该被删除
        assert "RequiredField1" not in result
        # 可选字段应该保留
        assert "OptionalField" in result

    def test_inject_enum_overflow(self):
        """测试枚举范围溢出注入"""
        injector = BoundaryInjector()
        fields = [
            FieldDef(position=1, name="EnumField", data_type="ID", length=20,
                    required=True, enum_values=["A", "B", "C"])
        ]
        current_values = {"EnumField": "A"}

        result = injector.inject_enum_overflow(fields, current_values)

        # 值应该被替换为无效枚举值
        assert result["EnumField"] in injector.INVALID_ENUM_VALUES

    def test_inject_length_overflow(self):
        """测试字段长度溢出注入"""
        injector = BoundaryInjector()
        fields = [
            FieldDef(position=1, name="ShortField", data_type="ST", length=10, required=True)
        ]
        current_values = {"ShortField": "short"}

        result = injector.inject_length_overflow(fields, current_values)

        # 长度应该超过限制
        assert len(result["ShortField"]) > fields[0].length

    def test_inject_data_type_mismatch(self):
        """测试数据类型错误注入"""
        injector = BoundaryInjector()
        fields = [
            FieldDef(position=1, name="NumericField", data_type="NM", length=16, required=True)
        ]
        current_values = {"NumericField": "123"}

        result = injector.inject_data_type_mismatch(fields, current_values)

        # 值应该被替换为无效数据类型
        assert result["NumericField"] in injector.INVALID_DATA_TYPES["NM"]

    def test_apply_boundary_injections(self):
        """测试应用多个边界案例注入"""
        injector = BoundaryInjector()
        fields = [
            FieldDef(position=1, name="RequiredField", data_type="ST", length=100, required=True),
            FieldDef(position=2, name="EnumField", data_type="ID", length=20,
                    required=True, enum_values=["A", "B", "C"])
        ]
        current_values = {"RequiredField": "value1", "EnumField": "A"}

        result = injector.apply_boundary_injections(
            fields, current_values,
            injection_types=['missing_required', 'enum_overflow']
        )

        assert "RequiredField" not in result or result["EnumField"] in injector.INVALID_ENUM_VALUES

    def test_injection_count(self):
        """测试注入计数"""
        injector = BoundaryInjector()
        fields = [
            FieldDef(position=1, name="RequiredField", data_type="ST", length=100, required=True)
        ]
        current_values = {"RequiredField": "value1"}

        initial_count = injector.get_injection_count()
        injector.inject_missing_required(fields, current_values)
        assert injector.get_injection_count() > initial_count

        injector.reset_injection_count()
        assert injector.get_injection_count() == 0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])