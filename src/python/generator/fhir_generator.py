"""
FHIR Mock Data Generator
基于 FHIR Schema 和数据分布，生成符合 R4 规范的 FHIR JSON 资源。
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Any, Callable
import random
import string
import uuid
import datetime
from fhir.schema_parser import FHIRSchemaParser, StructureDefinition, ElementDefinition
from distribution.learner import DistributionLearner


@dataclass
class MockGenerator:
    """Mock 数据生成器基类"""
    schema_parser: FHIRSchemaParser
    distribution_learner: Optional[DistributionLearner] = None

    def generate(self) -> Any:
        """生成 mock 数据"""
        raise NotImplementedError


class FHIRMockGenerator(MockGenerator):
    """
    FHIR Mock 资源生成器
    基于 FHIR Schema 和数据分布，生成符合 R4 规范的资源。
    """

    def __init__(self, schema_parser: FHIRSchemaParser,
                 distribution_learner: Optional[DistributionLearner] = None):
        super().__init__(schema_parser, distribution_learner)
        self.generated_ids: Dict[str, List[str]] = {}  # 资源类型 -> ID 列表

    def generate_resource(self, resource_type: str,
                         boundary_ratio: float = 0.0) -> Dict[str, Any]:
        """
        生成 FHIR 资源

        Args:
            resource_type: 资源类型（如 Patient、Observation）
            boundary_ratio: 边界案例比例

        Returns:
            生成的 FHIR 资源字典
        """
        definition = self.schema_parser.get_definition(resource_type)
        if not definition:
            raise ValueError(f"未找到资源类型 {resource_type} 的定义")

        resource = {
            'resourceType': resource_type
        }

        if resource_type not in self.generated_ids:
            self.generated_ids[resource_type] = []

        # 生成 ID
        resource_id = str(uuid.uuid4())
        resource['id'] = resource_id
        self.generated_ids[resource_type].append(resource_id)

        # 生成元数据
        resource['meta'] = {
            'versionId': '1',
            'lastUpdated': datetime.datetime.now().isoformat() + 'Z'
        }

        # 根据资源类型生成不同的字段
        if resource_type == 'Patient':
            self._generate_patient(resource, definition, boundary_ratio)
        elif resource_type == 'Observation':
            self._generate_observation(resource, definition, boundary_ratio)
        elif resource_type == 'Encounter':
            self._generate_encounter(resource, definition, boundary_ratio)

        return resource

    def _generate_patient(self, resource: Dict[str, Any],
                         definition: StructureDefinition,
                         boundary_ratio: float) -> None:
        """生成 Patient 资源"""
        # 生成 name (必填)
        resource['name'] = [self._generate_human_name()]

        # 生成 gender
        resource['gender'] = random.choice(['male', 'female', 'other', 'unknown'])

        # 生成 birthDate
        start_date = datetime.date(1950, 1, 1)
        end_date = datetime.date(2010, 12, 31)
        delta = end_date - start_date
        random_days = random.randint(0, delta.days)
        birth_date = start_date + datetime.timedelta(days=random_days)
        resource['birthDate'] = birth_date.isoformat()

        # 生成 identifier
        resource['identifier'] = [self._generate_identifier()]

        # 可选字段
        if random.random() > 0.3:
            resource['active'] = random.choice([True, False])

        if random.random() > 0.5:
            resource['telecom'] = [self._generate_contact_point()]

        if random.random() > 0.5:
            resource['address'] = [self._generate_address()]

    def _generate_observation(self, resource: Dict[str, Any],
                             definition: StructureDefinition,
                             boundary_ratio: float) -> None:
        """生成 Observation 资源"""
        # status (必填)
        resource['status'] = random.choice([
            'registered', 'preliminary', 'final', 'amended',
            'corrected', 'cancelled', 'entered-in-error', 'unknown'
        ])

        # code (必填)
        resource['code'] = self._generate_codeable_concept()

        # category
        resource['category'] = [self._generate_codeable_concept(category=True)]

        # effectiveDateTime
        effective_date = datetime.datetime.now() - datetime.timedelta(
            days=random.randint(0, 30),
            hours=random.randint(0, 23)
        )
        resource['effectiveDateTime'] = effective_date.isoformat() + 'Z'

        # issued
        resource['issued'] = datetime.datetime.now().isoformat() + 'Z'

        # value (多种类型随机选择)
        value_types = ['valueQuantity', 'valueCodeableConcept', 'valueString']
        value_type = random.choice(value_types)

        if value_type == 'valueQuantity':
            resource['valueQuantity'] = {
                'value': round(random.uniform(3.0, 20.0), 2),
                'unit': 'g/L',
                'system': 'http://unitsofmeasure.org',
                'code': 'g/L'
            }
        elif value_type == 'valueCodeableConcept':
            resource['valueCodeableConcept'] = self._generate_codeable_concept()
        else:
            resource['valueString'] = random.choice(['正常', '偏高', '偏低'])

        # subject (引用 Patient)
        if 'Patient' in self.generated_ids and self.generated_ids['Patient']:
            patient_id = random.choice(self.generated_ids['Patient'])
            resource['subject'] = {
                'reference': f'Patient/{patient_id}'
            }

    def _generate_encounter(self, resource: Dict[str, Any],
                            definition: StructureDefinition,
                            boundary_ratio: float) -> None:
        """生成 Encounter 资源"""
        # status (必填)
        resource['status'] = random.choice([
            'planned', 'arrived', 'triaged', 'in-progress',
            'onleave', 'finished', 'cancelled', 'entered-in-error', 'unknown'
        ])

        # class (必填)
        resource['class'] = {
            'system': 'http://terminology.hl7.org/CodeSystem/v3-ActCode',
            'code': random.choice(['IMP', 'AMB', 'EMER', 'VR', 'OBS']),
            'display': random.choice(['inpatient', 'ambulatory', 'emergency', 'virtual', 'observation'])
        }

        # type
        resource['type'] = [self._generate_codeable_concept()]

        # period
        start_date = datetime.datetime.now() - datetime.timedelta(days=random.randint(0, 30))
        end_date = start_date + datetime.timedelta(hours=random.randint(1, 72))
        resource['period'] = {
            'start': start_date.isoformat() + 'Z',
            'end': end_date.isoformat() + 'Z'
        }

    def _generate_human_name(self) -> Dict[str, Any]:
        """生成 HumanName 类型"""
        surnames = ["王", "李", "张", "刘", "陈", "杨", "赵", "黄", "周", "吴"]
        given_names = ["伟", "芳", "娜", "敏", "静", "丽", "强", "磊", "军", "洋"]
        return {
            'family': random.choice(surnames) + random.choice(given_names),
            'given': [random.choice(given_names)],
            'use': random.choice(['official', 'usual', 'nickname', ''])
        }

    def _generate_identifier(self) -> Dict[str, Any]:
        """生成 Identifier 类型"""
        return {
            'use': random.choice(['official', 'usual', 'temp', 'secondary', '']),
            'type': {
                'coding': [{
                    'system': 'http://terminology.hl7.org/CodeSystem/v2-0203',
                    'code': random.choice(['MR', 'PI', 'SS', 'DL', 'PRN'])
                }]
            },
            'system': f'http://hospital.example.org/identifier/{random.randint(1, 3)}',
            'value': str(random.randint(100000, 999999))
        }

    def _generate_contact_point(self) -> Dict[str, Any]:
        """生成 ContactPoint 类型"""
        return {
            'system': random.choice(['phone', 'email', 'fax', '']),
            'value': f'+86-{random.randint(130, 189)}-{random.randint(10000000, 99999999)}',
            'use': random.choice(['home', 'work', 'mobile', ''])
        }

    def _generate_address(self) -> Dict[str, Any]:
        """生成 Address 类型"""
        cities = ["北京", "上海", "广州", "深圳", "杭州"]
        streets = ["中山路", "人民路", "建设路", "解放路"]
        return {
            'use': random.choice(['home', 'work', 'temp', '']),
            'type': random.choice(['postal', 'physical', 'both', '']),
            'city': random.choice(cities),
            'district': random.choice(streets),
            'postalCode': str(random.randint(100000, 999999)),
            'country': 'CN'
        }

    def _generate_codeable_concept(self, category: bool = False) -> Dict[str, Any]:
        """生成 CodeableConcept 类型"""
        if category:
            codings = [
                {'system': 'http://terminology.hl7.org/CodeSystem/observation-category',
                 'code': 'laboratory', 'display': 'Laboratory'},
                {'system': 'http://terminology.hl7.org/CodeSystem/observation-category',
                 'code': 'vital-signs', 'display': 'Vital Signs'},
                {'system': 'http://terminology.hl7.org/CodeSystem/observation-category',
                 'code': 'imaging', 'display': 'Imaging'}
            ]
            return {
                'coding': [random.choice(codings)],
                'text': random.choice(['实验室检查', '生命体征', '影像检查'])
            }
        else:
            codings = [
                {'system': 'http://loinc.org', 'code': '718-7', 'display': 'Hemoglobin'},
                {'system': 'http://loinc.org', 'code': '789-8', 'display': 'Erythrocyte count'},
                {'system': 'http://loinc.org', 'code': '4544-3', 'display': 'Hematocrit'},
                {'system': 'http://loinc.org', 'code': '777-3', 'display': 'Platelet count'}
            ]
            return {
                'coding': [random.choice(codings)],
                'text': random.choice(['血红蛋白', '红细胞计数', '红细胞压积', '血小板计数'])
            }

    def generate_bundle(self, resource_type: str, count: int,
                        bundle_type: str = "collection",
                        boundary_ratio: float = 0.0) -> Dict[str, Any]:
        """
        生成 FHIR Bundle

        Args:
            resource_type: 资源类型
            count: 资源数量
            bundle_type: Bundle 类型
            boundary_ratio: 边界案例比例

        Returns:
            生成的 Bundle 字典
        """
        bundle = {
            'resourceType': 'Bundle',
            'type': bundle_type,
            'id': str(uuid.uuid4()),
            'meta': {
                'lastUpdated': datetime.datetime.now().isoformat() + 'Z'
            },
            'entry': []
        }

        for i in range(count):
            resource = self.generate_resource(resource_type, boundary_ratio)
            bundle['entry'].append({
                'resource': resource,
                'fullUrl': f'{resource_type}/{resource["id"]}'
            })

        return bundle

    def generate_batch(self, resources: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        生成 Batch Bundle

        Args:
            resources: 资源定义列表，每个 dict 包含 type 和可选的 count

        Returns:
            生成的 Batch Bundle
        """
        bundle = {
            'resourceType': 'Bundle',
            'type': 'batch',
            'id': str(uuid.uuid4()),
            'meta': {
                'lastUpdated': datetime.datetime.now().isoformat() + 'Z'
            },
            'entry': []
        }

        for res_def in resources:
            resource_type = res_def['type']
            count = res_def.get('count', 1)

            for _ in range(count):
                resource = self.generate_resource(resource_type)
                bundle['entry'].append({
                    'resource': resource,
                    'request': {
                        'method': 'POST',
                        'url': resource_type
                    }
                })

        return bundle

    def validate_generated_resource(self, resource: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证生成的 FHIR 资源

        Returns:
            包含验证结果的字典
        """
        return self.schema_parser.validate_resource(resource)


def demo():
    """演示 FHIR Mock 生成器的使用"""
    parser = FHIRSchemaParser()
    generator = FHIRMockGenerator(parser)

    print("=== 生成单个 Patient 资源 ===")
    patient = generator.generate_resource('Patient')
    import json
    print(json.dumps(patient, ensure_ascii=False, indent=2))
    print()

    print("=== 验证 Patient 资源 ===")
    result = generator.validate_generated_resource(patient)
    print(f"验证结果: {'通过' if result['valid'] else '失败'}")
    if result['errors']:
        print(f"错误: {result['errors']}")
    print()

    print("=== 生成单个 Observation 资源 ===")
    observation = generator.generate_resource('Observation')
    print(json.dumps(observation, ensure_ascii=False, indent=2))
    print()

    print("=== 生成 Bundle (3 个 Patient) ===")
    bundle = generator.generate_bundle('Patient', 3)
    print(f"Bundle 类型: {bundle['type']}")
    print(f"包含资源数: {len(bundle['entry'])}")
    for entry in bundle['entry']:
        print(f"  - {entry['resource']['resourceType']}/{entry['resource']['id']}")


if __name__ == '__main__':
    demo()