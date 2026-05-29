"""
批量生成示例
演示如何批量生成大量 Mock 数据
"""

import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent / 'src' / 'python'))

from hl7.schema_parser import HL7SchemaParser
from fhir.schema_parser import FHIRSchemaParser
from generator.hl7_generator import HL7MockGenerator
from generator.fhir_generator import FHIRMockGenerator


def batch_generate_hl7(count=100, batch_size=10):
    """批量生成 HL7 消息"""
    print(f"开始批量生成 {count} 条 HL7 消息...")

    parser = HL7SchemaParser()
    msh = parser.get_segment('MSH')

    generator = HL7MockGenerator(schema_data=msh, count=count)

    all_messages = []
    start_time = datetime.now()

    # 分批生成
    for i in range(0, count, batch_size):
        batch = generator.generate(count=min(batch_size, count - i))
        all_messages.extend(batch)
        print(f"  已生成 {len(all_messages)}/{count} 条")

    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()

    print(f"\n完成！共生成 {len(all_messages)} 条消息")
    print(f"耗时: {duration:.2f} 秒")
    print(f"平均速度: {len(all_messages)/duration:.2f} 条/秒")

    return all_messages


def batch_generate_fhir(count=100, batch_size=10):
    """批量生成 FHIR 资源"""
    print(f"开始批量生成 {count} 条 FHIR 资源...")

    parser = FHIRSchemaParser()
    patient_schema = parser.get_definition('Patient')

    generator = FHIRMockGenerator(schema_data=patient_schema, count=count)

    all_resources = []
    start_time = datetime.now()

    # 分批生成
    for i in range(0, count, batch_size):
        batch = generator.generate(count=min(batch_size, count - i))
        all_resources.extend(batch)
        print(f"  已生成 {len(all_resources)}/{count} 条")

    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()

    print(f"\n完成！共生成 {len(all_resources)} 条资源")
    print(f"耗时: {duration:.2f} 秒")
    print(f"平均速度: {len(all_resources)/duration:.2f} 条/秒")

    return all_resources


def generate_with_boundaries(total_count=100, boundary_ratio=0.1):
    """生成包含边界案例的数据"""
    print(f"生成 {total_count} 条数据（边界案例比例: {boundary_ratio})...")

    parser = HL7SchemaParser()
    msh = parser.get_segment('MSH')

    boundary_count = int(total_count * boundary_ratio)
    normal_count = total_count - boundary_count

    generator = HL7MockGenerator(
        schema_data=msh,
        count=normal_count,
        boundary_ratio=boundary_ratio
    )

    messages = generator.generate(count=total_count)

    print(f"生成完成: {len(messages)} 条消息")
    print(f"  - 正常案例: {normal_count}")
    print(f"  - 边界案例: {boundary_count}")

    return messages


def main():
    """主函数"""
    print("=" * 60)
    print("批量生成示例")
    print("=" * 60)

    # 示例 1: 批量生成 HL7
    hl7_messages = batch_generate_hl7(count=50, batch_size=10)
    print(f"\nHL7 消息样例:\n{hl7_messages[0][:100]}...")

    # 示例 2: 批量生成 FHIR
    fhir_resources = batch_generate_fhir(count=50, batch_size=10)
    print(f"\nFHIR 资源样例:\n{fhir_resources[0]}")

    # 示例 3: 带边界案例
    mixed_messages = generate_with_boundaries(total_count=100, boundary_ratio=0.1)
    print(f"\n边界案例示例:\n{mixed_messages[99][:100]}...")

    print("\n所有示例执行完成！")


if __name__ == "__main__":
    main()