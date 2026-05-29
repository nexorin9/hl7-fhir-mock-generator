"""
基础使用示例
演示如何生成 HL7 和 FHIR Mock 数据
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / 'src' / 'python'))

from hl7.schema_parser import HL7SchemaParser
from fhir.schema_parser import FHIRSchemaParser
from generator.hl7_generator import HL7MockGenerator
from generator.fhir_generator import FHIRMockGenerator
from pipeline import create_pipeline


def example_hl7_basic():
    """HL7 基本用法"""
    print("=" * 50)
    print("示例 1: 生成 HL7 Mock 消息")
    print("=" * 50)

    # 创建解析器
    parser = HL7SchemaParser()

    # 获取 MSH 段定义
    msh = parser.get_segment('MSH')
    print(f"Schema: {msh.name}")
    print(f"字段数: {len(msh.fields)}")

    # 创建生成器
    generator = HL7MockGenerator(schema_data=msh, count=3)

    # 生成消息
    messages = generator.generate()

    print(f"\n生成 {len(messages)} 条消息:")
    for i, msg in enumerate(messages, 1):
        print(f"\n--- 消息 {i} ---")
        print(msg[:200] + "..." if len(msg) > 200 else msg)


def example_fhir_basic():
    """FHIR 基本用法"""
    print("\n" + "=" * 50)
    print("示例 2: 生成 FHIR Mock 数据")
    print("=" * 50)

    # 创建解析器
    parser = FHIRSchemaParser()

    # 获取 Patient 资源定义
    patient_schema = parser.get_definition('Patient')
    print(f"Schema: {patient_schema.name}")
    print(f"元素数: {len(patient_schema.elements)}")

    # 创建生成器
    generator = FHIRMockGenerator(schema_data=patient_schema, count=3)

    # 生成数据
    patients = generator.generate()

    print(f"\n生成 {len(patients)} 条 Patient 资源:")
    for i, patient in enumerate(patients, 1):
        print(f"\n--- Patient {i} ---")
        print(f"ID: {patient.get('id', 'N/A')}")
        print(f"Name: {patient.get('name', [])}")


def example_pipeline():
    """使用流水线"""
    print("\n" + "=" * 50)
    print("示例 3: 使用流水线生成数据")
    print("=" * 50)

    # 创建流水线
    pipeline = create_pipeline(
        schema_path=None,  # 使用内置 Schema
        schema_type="hl7",
        count=5,
        boundary_ratio=0.0
    )

    # 运行流水线
    try:
        messages, output_files = pipeline.run()
        print(f"\n生成 {len(messages)} 条消息")
        print(f"输出文件: {output_files}")
    except Exception as e:
        print(f"流水线运行出错: {e}")


def example_with_distribution():
    """使用数据分布生成更真实的数据"""
    print("\n" + "=" * 50)
    print("示例 4: 使用数据分布")
    print("=" * 50)

    # 创建解析器
    parser = HL7SchemaParser()
    msh = parser.get_segment('MSH')

    # 创建带分布的生成器
    distribution_data = {
        "3": {  # MSH-3 (Sending Application)
            "type": "categorical",
            "values": [
                {"value": "HIS", "weight": 0.6},
                {"value": "CIS", "weight": 0.3},
                {"value": "LIS", "weight": 0.1}
            ]
        }
    }

    generator = HL7MockGenerator(
        schema_data=msh,
        distribution_data=distribution_data,
        count=5
    )

    messages = generator.generate()

    print(f"生成 {len(messages)} 条消息（使用分布数据）:")
    for i, msg in enumerate(messages, 1):
        print(f"\n--- 消息 {i} ---")
        print(msg[:150] + "..." if len(msg) > 150 else msg)


if __name__ == "__main__":
    example_hl7_basic()
    example_fhir_basic()
    example_pipeline()
    example_with_distribution()
    print("\n所有示例执行完成！")