"""
FHIR Bundle 生成示例
演示如何生成包含多个关联资源的 FHIR Bundle
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / 'src' / 'python'))

from fhir.schema_parser import FHIRSchemaParser
from generator.fhir_generator import FHIRMockGenerator
from generator.reference_resolver import ReferenceResolver, BundleReferenceResolver


def generate_patient_bundle():
    """生成患者 Bundle（Patient + Encounter + Observations）"""
    print("=" * 60)
    print("FHIR Bundle 生成示例")
    print("=" * 60)

    parser = FHIRSchemaParser()

    # 加载 Schema
    patient_schema = parser.get_definition('Patient')
    encounter_schema = parser.get_definition('Encounter')
    observation_schema = parser.get_definition('Observation')

    # 创建 Bundle 级别引用解析器
    bundle_resolver = BundleReferenceResolver()

    # 生成 Patient
    patient_generator = FHIRMockGenerator(schema_data=patient_schema)
    patients = patient_generator.generate(count=1)
    patient = patients[0]

    # 注册 Patient，获取一致 ID
    patient_id = bundle_resolver.register_resource("Patient", patient)

    # 生成 Encounter（引用 Patient）
    encounter_generator = FHIRMockGenerator(schema_data=encounter_schema)
    encounters = encounter_generator.generate(count=1)
    encounter = encounters[0]

    # 注册 Encounter，引用 Patient
    encounter_id = bundle_resolver.register_resource("Encounter", encounter)
    bundle_resolver.add_reference(
        source_type="Encounter",
        source_id=encounter_id,
        target_type="Patient",
        target_id=patient_id,
        path="subject"
    )

    # 生成 Observations（引用 Patient 和 Encounter）
    obs_generator = FHIRMockGenerator(schema_data=observation_schema)
    observations = obs_generator.generate(count=3)

    for obs in observations:
        obs_id = bundle_resolver.register_resource("Observation", obs)
        bundle_resolver.add_reference(
            source_type="Observation",
            source_id=obs_id,
            target_type="Patient",
            target_id=patient_id,
            path="subject"
        )
        bundle_resolver.add_reference(
            source_type="Observation",
            source_id=obs_id,
            target_type="Encounter",
            target_id=encounter_id,
            path="encounter"
        )

    # 生成 Bundle
    bundle = bundle_resolver.generate_bundle(bundle_type="collection")

    print(f"\nBundle 类型: {bundle['type']}")
    print(f"包含资源数: {len(bundle['entry'])}")

    # 打印资源引用关系
    print("\n资源引用关系:")
    for entry in bundle['entry']:
        resource = entry['resource']
        print(f"  {resource['resourceType']}/{resource['id']}")

    # 验证引用一致性
    errors = bundle_resolver.validate_references()
    if errors:
        print(f"\n发现 {len(errors)} 个引用错误:")
        for err in errors:
            print(f"  - {err}")
    else:
        print("\n所有引用验证通过！")

    return bundle


def generate_lab_report_bundle():
    """生成检验报告 Bundle"""
    print("\n" + "=" * 60)
    print("检验报告 Bundle 生成示例")
    print("=" * 60)

    bundle_resolver = BundleReferenceResolver()

    # 生成 Patient
    parser = FHIRSchemaParser()
    patient_generator = FHIRMockGenerator(
        schema_data=parser.get_definition('Patient')
    )
    patient = patient_generator.generate(count=1)[0]
    patient_id = bundle_resolver.register_resource("Patient", patient)

    # 生成 Practitioner
    practitioner_generator = FHIRMockGenerator(
        schema_data=parser.get_definition('Observation')  # reusing for simplicity
    )
    practitioner = practitioner_generator.generate(count=1)[0]
    practitioner['resourceType'] = 'Practitioner'
    practitioner_id = bundle_resolver.register_resource("Practitioner", practitioner)

    # 生成 Observation (检验结果)
    obs_generator = FHIRMockGenerator(
        schema_data=parser.get_definition('Observation')
    )
    observations = obs_generator.generate(count=5)

    for obs in observations:
        obs_id = bundle_resolver.register_resource("Observation", obs)
        bundle_resolver.add_reference(
            source_type="Observation",
            source_id=obs_id,
            target_type="Patient",
            target_id=patient_id,
            path="subject"
        )

    # 生成 Bundle
    bundle = bundle_resolver.generate_bundle(bundle_type="document")

    print(f"\nBundle 类型: {bundle['type']}")
    print(f"包含资源数: {len(bundle['entry'])}")

    # 导出 DOT 图用于调试
    dot_graph = bundle_resolver.export_dot_graph()
    print(f"\n引用图 (DOT 格式):\n{dot_graph[:500]}...")

    return bundle


def main():
    """主函数"""
    patient_bundle = generate_patient_bundle()
    lab_report_bundle = generate_lab_report_bundle()

    print("\n" + "=" * 60)
    print("所有示例执行完成！")
    print("=" * 60)


if __name__ == "__main__":
    main()