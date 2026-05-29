"""
边界案例生成示例
演示如何使用边界案例注入器生成异常测试数据
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / 'src' / 'python'))

from generator.boundary_injector import BoundaryInjector, create_boundary_injector
from hl7.schema_parser import HL7SchemaParser, FieldDef


def inject_missing_required_fields():
    """注入缺失必填字段"""
    print("=" * 60)
    print("边界案例 1: 缺失必填字段")
    print("=" * 60)

    injector = BoundaryInjector(schema_type="hl7")

    # 定义测试字段
    fields = [
        FieldDef(position=1, name="RequiredField1", data_type="ST", length=100, required=True),
        FieldDef(position=2, name="RequiredField2", data_type="NM", length=10, required=True),
        FieldDef(position=3, name="OptionalField", data_type="ST", length=100, required=False)
    ]

    normal_data = {
        "RequiredField1": "value1",
        "RequiredField2": "123",
        "OptionalField": "opt"
    }

    print(f"原始数据: {normal_data}")

    # 注入边界案例
    injected = injector.inject_missing_required(fields, normal_data)

    print(f"注入后: {injected}")
    print("注意: 必填字段已被删除")


def inject_enum_overflow():
    """注入枚举范围溢出"""
    print("\n" + "=" * 60)
    print("边界案例 2: 枚举值溢出")
    print("=" * 60)

    injector = BoundaryInjector()

    fields = [
        FieldDef(
            position=1,
            name="GenderCode",
            data_type="ID",
            length=1,
            required=True,
            enum_values=["M", "F", "O", "U"]
        )
    ]

    normal_data = {"GenderCode": "M"}

    print(f"原始数据: {normal_data}")
    print(f"有效枚举值: {fields[0].enum_values}")

    injected = injector.inject_enum_overflow(fields, normal_data)

    print(f"注入后: {injected}")
    print(f"无效枚举值 '{injected['GenderCode']}' 不在有效范围内")


def inject_length_overflow():
    """注入字段长度溢出"""
    print("\n" + "=" * 60)
    print("边界案例 3: 字段长度溢出")
    print("=" * 60)

    injector = BoundaryInjector()

    fields = [
        FieldDef(position=1, name="ShortField", data_type="ST", length=10, required=True)
    ]

    normal_data = {"ShortField": "short"}

    print(f"原始数据: {normal_data}")
    print(f"字段最大长度: {fields[0].length}")

    injected = injector.inject_length_overflow(fields, normal_data)

    print(f"注入后: {injected}")
    print(f"实际长度: {len(injected['ShortField'])} (超过限制)")


def inject_data_type_mismatch():
    """注入数据类型错误"""
    print("\n" + "=" * 60)
    print("边界案例 4: 数据类型错误")
    print("=" * 60)

    injector = BoundaryInjector()

    fields = [
        FieldDef(position=1, name="NumericField", data_type="NM", length=16, required=True)
    ]

    normal_data = {"NumericField": "123.45"}

    print(f"原始数据: {normal_data}")
    print(f"字段类型: {fields[0].data_type}")

    injected = injector.inject_data_type_mismatch(fields, normal_data)

    print(f"注入后: {injected}")
    print(f"值 '{injected['NumericField']}' 类型不匹配")


def inject_multiple_boundaries():
    """注入多个边界案例"""
    print("\n" + "=" * 60)
    print("边界案例 5: 多个边界案例组合")
    print("=" * 60)

    injector = BoundaryInjector()

    fields = [
        FieldDef(position=1, name="RequiredField", data_type="ST", length=100, required=True),
        FieldDef(position=2, name="EnumField", data_type="ID", length=20,
                 required=True, enum_values=["A", "B", "C"]),
        FieldDef(position=3, name="ShortField", data_type="ST", length=10, required=False),
        FieldDef(position=4, name="NumericField", data_type="NM", length=16, required=False)
    ]

    normal_data = {
        "RequiredField": "required_value",
        "EnumField": "A",
        "ShortField": "short",
        "NumericField": "123"
    }

    print(f"原始数据: {normal_data}")
    print(f"注入类型: missing_required, enum_overflow, length_overflow, data_type_mismatch")

    injected = injector.apply_boundary_injections(
        fields,
        normal_data,
        injection_types=[
            'missing_required',
            'enum_overflow',
            'length_overflow',
            'data_type_mismatch'
        ]
    )

    print(f"注入后: {injected}")


def security_injection_tests():
    """安全注入测试"""
    print("\n" + "=" * 60)
    print("边界案例 6: 安全相关注入")
    print("=" * 60)

    injector = BoundaryInjector()

    fields = [
        FieldDef(position=1, name="TextField", data_type="ST", length=1000, required=True)
    ]

    normal_data = {"TextField": "normal text"}

    print(f"原始数据: {normal_data}")

    # SQL 注入
    sql_injected = injector.inject_sql_like_pattern(fields, normal_data.copy())
    print(f"\nSQL 注入: {sql_injected}")

    # XSS 特殊字符
    special_injected = injector.inject_special_characters(fields, normal_data.copy())
    print(f"特殊字符: {special_injected}")

    # 空字节
    null_injected = injector.inject_null_byte(fields, normal_data.copy())
    print(f"空字节注入: {null_injected}")


def main():
    """主函数"""
    inject_missing_required_fields()
    inject_enum_overflow()
    inject_length_overflow()
    inject_data_type_mismatch()
    inject_multiple_boundaries()
    security_injection_tests()

    print("\n" + "=" * 60)
    print("所有边界案例示例执行完成！")
    print("=" * 60)


if __name__ == "__main__":
    main()