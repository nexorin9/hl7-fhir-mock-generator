"""
FHIR R4 JSON Schema Parser
实现 FHIR R4/R4B JSON Schema 解析器，提取 Resource/Profile 中的字段定义、数据类型、约束条件。
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
import json
import re


@dataclass
class ElementDefinition:
    """表示单个字段定义"""
    path: str  # 字段路径（如 Patient.name.given）
    name: str  # 字段名称
    data_type: str  # 数据类型（如 string、integer、CodeableConcept）
    cardinality_min: int = 0  # 最小出现次数
    cardinality_max: int = 1  # 最大出现次数（-1 表示无限）
    required: bool = False  # 是否必填
    enum_values: List[str] = field(default_factory=list)  # 枚举值列表
    pattern: Optional[str] = None  # 正则模式
    min_value: Optional[Any] = None  # 最小值（用于 numeric 类型）
    max_value: Optional[Any] = None  # 最大值
    max_length: Optional[int] = None  # 最大长度
    description: Optional[str] = None  # 字段描述

    def is_repeatable(self) -> bool:
        return self.cardinality_max == -1 or self.cardinality_max > 1


@dataclass
class StructureDefinition:
    """表示 FHIR Resource 或 Profile 定义"""
    resource_type: str  # 资源类型（如 Patient、Observation）
    name: str  # 定义名称
    description: str = ""  # 描述
    elements: List[ElementDefinition] = field(default_factory=list)  # 元素列表

    def get_element(self, path: str) -> Optional[ElementDefinition]:
        """根据路径获取元素定义"""
        for e in self.elements:
            if e.path == path or e.path.endswith(path.split('.')[-1]):
                if '.' in path:
                    if path.endswith('.' + e.name) or e.path.endswith(path):
                        return e
                else:
                    if e.name == path:
                        return e
        return None

    def get_required_elements(self) -> List[ElementDefinition]:
        """获取所有必填元素"""
        return [e for e in self.elements if e.required]

    def get_elements_by_type(self, data_type: str) -> List[ElementDefinition]:
        """获取指定类型的所有元素"""
        return [e for e in self.elements if e.data_type == data_type]


class FHIRSchemaParser:
    """FHIR R4/R4B JSON Schema 解析器"""

    # FHIR 内置数据类型映射
    BUILTIN_TYPES = {
        'string': {'base': 'string', 'max_length': None},
        'integer': {'base': 'integer', 'min': -2147483648, 'max': 2147483647},
        'integer64': {'base': 'integer', 'min': -9223372036854775808, 'max': 9223372036854775807},
        'unsignedInt': {'base': 'integer', 'min': 0, 'max': 4294967295},
        'positiveInt': {'base': 'integer', 'min': 1, 'max': 2147483647},
        'decimal': {'base': 'decimal', 'precision': None},
        'boolean': {'base': 'boolean'},
        'base64Binary': {'base': 'base64Binary'},
        'instant': {'base': 'instant'},
        'date': {'base': 'date'},
        'dateTime': {'base': 'dateTime'},
        'time': {'base': 'time'},
        'decimal': {'base': 'decimal'},
        'uri': {'base': 'uri', 'max_length': 1000000},
        'url': {'base': 'url'},
        'canonical': {'base': 'canonical'},
        'uuid': {'base': 'uuid'},
        'oid': {'base': 'oid'},
        'id': {'base': 'id', 'max_length': 64},
        'markdown': {'base': 'markdown'},
        'xtype': {'base': 'xtype'},
        'code': {'base': 'code', 'max_length': 100},
        'string': {'base': 'string'},
        'http://hl7.org/fhirpath/System.String': {'base': 'string'},
    }

    # 复杂类型映射
    COMPLEX_TYPES = {
        'HumanName': ['family', 'given', 'prefix', 'suffix', 'period'],
        'Address': ['line', 'city', 'district', 'state', 'postalCode', 'country', 'type', 'use', 'period'],
        'ContactPoint': ['system', 'value', 'use', 'rank', 'period'],
        'Identifier': ['use', 'type', 'system', 'value', 'period'],
        'CodeableConcept': ['coding', 'text'],
        'Coding': ['system', 'version', 'code', 'display', 'userSelected'],
        'Quantity': ['value', 'unit', 'system', 'code'],
        'Annotation': ['authorReference', 'authorString', 'time', 'text'],
        'Attachment': ['contentType', 'language', 'data', 'url', 'size', 'hash', 'title', 'creation'],
        'Ratio': ['numerator', 'denominator'],
        'Period': ['start', 'end'],
        'Range': ['low', 'high'],
        'SimpleQuantity': ['value', 'unit', 'system', 'code'],
        'Distance': ['value', 'unit', 'system', 'code'],
        'Count': ['value', 'unit', 'system', 'code'],
        'Duration': ['value', 'unit', 'system', 'code'],
        'Age': ['value', 'unit', 'system', 'code'],
        'Speed': ['value', 'unit', 'system', 'code'],
        'Reference': ['reference', 'type', 'identifier', 'display'],
        'Narrative': ['status', 'div'],
        'Resource': ['id', 'metadata', 'implicitRules', 'language'],
        'DomainResource': ['text', 'contained', 'extension', 'modifierExtension'],
    }

    # 常见 FHIR Resource 内置元素
    BUILTIN_RESOURCES = {
        'Patient': {
            'resourceType': 'Patient',
            'name': 'Patient',
            'description': 'Patient Resource',
            'elements': [
                ElementDefinition(path='Patient.id', name='id', data_type='id', cardinality_min=0, cardinality_max=1, required=False, max_length=64),
                ElementDefinition(path='Patient.meta', name='meta', data_type='Meta', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Patient.implicitRules', name='implicitRules', data_type='uri', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Patient.language', name='language', data_type='code', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Patient.text', name='text', data_type='Narrative', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Patient.contained', name='contained', data_type='Resource', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Patient.extension', name='extension', data_type='Extension', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Patient.modifierExtension', name='modifierExtension', data_type='Extension', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Patient.identifier', name='identifier', data_type='Identifier', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Patient.active', name='active', data_type='boolean', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Patient.name', name='name', data_type='HumanName', cardinality_min=0, cardinality_max=-1, required=True),
                ElementDefinition(path='Patient.telecom', name='telecom', data_type='ContactPoint', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Patient.gender', name='gender', data_type='code', cardinality_min=0, cardinality_max=1, required=False,
                                  enum_values=['male', 'female', 'other', 'unknown']),
                ElementDefinition(path='Patient.birthDate', name='birthDate', data_type='date', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Patient.deceasedBoolean', name='deceasedBoolean', data_type='boolean', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Patient.deceasedDateTime', name='deceasedDateTime', data_type='dateTime', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Patient.address', name='address', data_type='Address', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Patient.maritalStatus', name='maritalStatus', data_type='CodeableConcept', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Patient.multipleBirthBoolean', name='multipleBirthBoolean', data_type='boolean', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Patient.multipleBirthInteger', name='multipleBirthInteger', data_type='integer', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Patient.photo', name='photo', data_type='Attachment', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Patient.contact', name='contact', data_type='BackboneElement', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Patient.communication', name='communication', data_type='BackboneElement', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Patient.generalPractitioner', name='generalPractitioner', data_type='Reference', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Patient.managingOrganization', name='managingOrganization', data_type='Reference', cardinality_min=0, cardinality_max=1, required=False),
            ]
        },
        'Observation': {
            'resourceType': 'Observation',
            'name': 'Observation',
            'description': 'Observation Resource',
            'elements': [
                ElementDefinition(path='Observation.id', name='id', data_type='id', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Observation.meta', name='meta', data_type='Meta', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Observation.language', name='language', data_type='code', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Observation.text', name='text', data_type='Narrative', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Observation.contained', name='contained', data_type='Resource', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Observation.extension', name='extension', data_type='Extension', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Observation.modifierExtension', name='modifierExtension', data_type='Extension', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Observation.identifier', name='identifier', data_type='Identifier', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Observation.basedOn', name='basedOn', data_type='Reference', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Observation.partOf', name='partOf', data_type='Reference', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Observation.status', name='status', data_type='code', cardinality_min=1, cardinality_max=1, required=True,
                                  enum_values=['registered', 'preliminary', 'final', 'amended', 'corrected', 'cancelled', 'entered-in-error', 'unknown']),
                ElementDefinition(path='Observation.category', name='category', data_type='CodeableConcept', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Observation.code', name='code', data_type='CodeableConcept', cardinality_min=1, cardinality_max=1, required=True),
                ElementDefinition(path='Observation.subject', name='subject', data_type='Reference', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Observation.focus', name='focus', data_type='Reference', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Observation.encounter', name='encounter', data_type='Reference', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Observation.effectiveDateTime', name='effectiveDateTime', data_type='dateTime', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Observation.effectivePeriod', name='effectivePeriod', data_type='Period', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Observation.issued', name='issued', data_type='instant', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Observation.performer', name='performer', data_type='Reference', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Observation.valueQuantity', name='valueQuantity', data_type='Quantity', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Observation.valueCodeableConcept', name='valueCodeableConcept', data_type='CodeableConcept', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Observation.valueString', name='valueString', data_type='string', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Observation.valueBoolean', name='valueBoolean', data_type='boolean', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Observation.valueInteger', name='valueInteger', data_type='integer', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Observation.valueRange', name='valueRange', data_type='Range', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Observation.valueRatio', name='valueRatio', data_type='Ratio', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Observation.valueSampledData', name='valueSampledData', data_type='SampledData', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Observation.valueTime', name='valueTime', data_type='time', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Observation.valueDateTime', name='valueDateTime', data_type='dateTime', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Observation.valuePeriod', name='valuePeriod', data_type='Period', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Observation.dataAbsentReason', name='dataAbsentReason', data_type='CodeableConcept', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Observation.interpretation', name='interpretation', data_type='CodeableConcept', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Observation.note', name='note', data_type='Annotation', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Observation.bodySite', name='bodySite', data_type='CodeableConcept', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Observation.method', name='method', data_type='CodeableConcept', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Observation.specimen', name='specimen', data_type='Reference', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Observation.device', name='device', data_type='Reference', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Observation.referenceRange', name='referenceRange', data_type='BackboneElement', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Observation.hasMember', name='hasMember', data_type='Reference', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Observation.component', name='component', data_type='BackboneElement', cardinality_min=0, cardinality_max=-1, required=False),
            ]
        },
        'Encounter': {
            'resourceType': 'Encounter',
            'name': 'Encounter',
            'description': 'Encounter Resource',
            'elements': [
                ElementDefinition(path='Encounter.id', name='id', data_type='id', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Encounter.meta', name='meta', data_type='Meta', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Encounter.language', name='language', data_type='code', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Encounter.text', name='text', data_type='Narrative', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Encounter.contained', name='contained', data_type='Resource', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Encounter.extension', name='extension', data_type='Extension', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Encounter.modifierExtension', name='modifierExtension', data_type='Extension', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Encounter.identifier', name='identifier', data_type='Identifier', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Encounter.status', name='status', data_type='code', cardinality_min=1, cardinality_max=1, required=True,
                                  enum_values=['planned', 'arrived', 'triaged', 'in-progress', 'onleave', 'finished', 'cancelled', 'entered-in-error', 'unknown']),
                ElementDefinition(path='Encounter.statusHistory', name='statusHistory', data_type='BackboneElement', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Encounter.class', name='class', data_type='Coding', cardinality_min=1, cardinality_max=1, required=True),
                ElementDefinition(path='Encounter.type', name='type', data_type='CodeableConcept', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Encounter.serviceType', name='serviceType', data_type='CodeableConcept', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Encounter.priority', name='priority', data_type='CodeableConcept', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Encounter.subject', name='subject', data_type='Reference', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Encounter.patient', name='patient', data_type='Reference', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Encounter.episodeOfCare', name='episodeOfCare', data_type='Reference', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Encounter.basedOn', name='basedOn', data_type='Reference', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Encounter.participant', name='participant', data_type='BackboneElement', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Encounter.appointment', name='appointment', data_type='Reference', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Encounter.period', name='period', data_type='Period', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Encounter.length', name='length', data_type='Duration', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Encounter.reasonCode', name='reasonCode', data_type='CodeableConcept', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Encounter.reasonReference', name='reasonReference', data_type='Reference', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Encounter.diagnosis', name='diagnosis', data_type='BackboneElement', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Encounter.hospitalization', name='hospitalization', data_type='BackboneElement', cardinality_min=0, cardinality_max=1, required=False),
                ElementDefinition(path='Encounter.location', name='location', data_type='BackboneElement', cardinality_min=0, cardinality_max=-1, required=False),
                ElementDefinition(path='Encounter.serviceProvider', name='serviceProvider', data_type='Reference', cardinality_min=0, cardinality_max=1, required=False),
            ]
        }
    }

    def __init__(self):
        self.definitions: Dict[str, StructureDefinition] = {}
        self._load_builtin_definitions()

    def _load_builtin_definitions(self):
        """加载内置资源定义"""
        for res_type, res_data in self.BUILTIN_RESOURCES.items():
            elements = []
            for e in res_data.get('elements', []):
                elements.append(ElementDefinition(
                    path=e.path,
                    name=e.name,
                    data_type=e.data_type,
                    cardinality_min=e.cardinality_min,
                    cardinality_max=e.cardinality_max,
                    required=e.required,
                    enum_values=e.enum_values,
                    pattern=e.pattern,
                    min_value=e.min_value,
                    max_value=e.max_value,
                    max_length=e.max_length,
                    description=e.description
                ))
            self.definitions[res_type] = StructureDefinition(
                resource_type=res_data['resourceType'],
                name=res_data['name'],
                description=res_data.get('description', ''),
                elements=elements
            )

    def get_definition(self, resource_type: str) -> Optional[StructureDefinition]:
        """获取资源定义"""
        return self.definitions.get(resource_type)

    def get_all_definitions(self) -> List[StructureDefinition]:
        """获取所有已加载的资源定义"""
        return list(self.definitions.values())

    def load_profile_from_json(self, json_data: Dict[str, Any]) -> StructureDefinition:
        """从 JSON 数据加载 Profile 定义"""
        elements = []

        # 解析 StructureDefinition 中的 snapshot.element
        snapshot_elements = json_data.get('snapshot', {}).get('element', [])
        differential_elements = json_data.get('differential', {}).get('element', [])

        # 优先使用 snapshot，如果不存在则使用 differential
        target_elements = snapshot_elements if snapshot_elements else differential_elements

        for elem_data in target_elements:
            # 跳过资源本身的根元素
            if elem_data.get('id', '').endswith(elem_data.get('path', '').split('/')[-1]):
                if '.' not in elem_data.get('path', ''):
                    continue

            path = elem_data.get('path', '')
            name = path.split('.')[-1] if '.' in path else path

            # 解析基数
            cardinality_min = 0
            cardinality_max = 1
            if 'min' in elem_data:
                cardinality_min = int(elem_data.get('min', 0))
            if 'max' in elem_data:
                max_str = elem_data.get('max', '1')
                cardinality_max = -1 if max_str == '*' else int(max_str)

            # 解析数据类型
            data_type = 'string'
            type_info = elem_data.get('type', [])
            if type_info:
                if isinstance(type_info, list):
                    first_type = type_info[0]
                    if isinstance(first_type, dict):
                        data_type = first_type.get('code', 'string')
                    else:
                        data_type = str(first_type)
                elif isinstance(type_info, dict):
                    data_type = type_info.get('code', 'string')
                elif isinstance(type_info, str):
                    data_type = type_info

            # 解析枚举值
            enum_values = []
            for binding in elem_data.get('binding', []):
                if 'valueSet' in binding:
                    enum_values.append(binding['valueSet'])

            # 解析约束
            required = cardinality_min > 0

            elements.append(ElementDefinition(
                path=path,
                name=name,
                data_type=data_type,
                cardinality_min=cardinality_min,
                cardinality_max=cardinality_max,
                required=required,
                enum_values=enum_values,
                pattern=elem_data.get('pattern'),
                min_value=elem_data.get('minValue'),
                max_value=elem_data.get('maxValue'),
                max_length=elem_data.get('maxLength'),
                description=elem_data.get('short', '')
            ))

        resource_type = json_data.get('resourceType', json_data.get('type', 'Unknown'))
        definition = StructureDefinition(
            resource_type=resource_type,
            name=json_data.get('name', resource_type),
            description=json_data.get('description', ''),
            elements=elements
        )
        self.definitions[resource_type] = definition
        return definition

    def load_profile_from_file(self, file_path: str) -> StructureDefinition:
        """从 JSON 文件加载 Profile"""
        with open(file_path, 'r', encoding='utf-8') as f:
            json_data = json.load(f)
        return self.load_profile_from_json(json_data)

    def validate_resource(self, resource: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证 FHIR 资源是否符合 Schema
        返回验证结果
        """
        errors = []
        warnings = []

        resource_type = resource.get('resourceType', 'Unknown')
        definition = self.get_definition(resource_type)

        if not definition:
            warnings.append(f"未找到资源类型 {resource_type} 的定义，跳过验证")
            return {'valid': True, 'errors': errors, 'warnings': warnings}

        # 检查必填元素
        for elem in definition.elements:
            if elem.required:
                # 检查路径对应的值是否存在
                path_parts = elem.path.split('.')[1:]  # 去掉资源类型前缀
                current = resource
                found = False

                for part in path_parts:
                    if part in current:
                        current = current[part]
                        found = True
                    elif isinstance(current, list) and len(current) > 0:
                        # 处理数组
                        if any(part in item for item in current if isinstance(item, dict)):
                            found = True
                            break
                        else:
                            current = current[0] if len(current) > 0 else None
                    else:
                        found = False
                        break

                if not found or current is None:
                    errors.append(f"必填元素 {elem.path} 缺失")

        # 检查基数约束
        for elem in definition.elements:
            path_parts = elem.path.split('.')[1:]
            current = resource

            for part in path_parts:
                if part in current:
                    current = current[part]
                else:
                    current = None
                    break

            if current is not None:
                if isinstance(current, list):
                    count = len(current)
                    if elem.cardinality_max != -1 and count > elem.cardinality_max:
                        warnings.append(
                            f"元素 {elem.path} 出现次数 {count} 超过最大基数 {elem.cardinality_max}"
                        )
                    if count < elem.cardinality_min:
                        errors.append(
                            f"元素 {elem.path} 出现次数 {count} 少于最小基数 {elem.cardinality_min}"
                        )

        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }

    def get_data_type_info(self, data_type: str) -> Dict[str, Any]:
        """获取数据类型信息"""
        if data_type in self.BUILTIN_TYPES:
            return self.BUILTIN_TYPES[data_type]
        if data_type in self.COMPLEX_TYPES:
            return {'type': 'complex', 'fields': self.COMPLEX_TYPES[data_type]}
        if data_type.startswith('Reference'):
            return {'type': 'reference', 'target_types': []}
        return {'type': 'unknown'}

    def parse_element_path(self, path: str) -> List[str]:
        """解析字段路径（如 Patient.name.given -> ['Patient', 'name', 'given']）"""
        return path.split('.')

    def resolve_path(self, resource: Dict[str, Any], path: str) -> Any:
        """根据路径获取资源中的值"""
        path_parts = self.parse_element_path(path)
        current = resource

        for part in path_parts[1:]:  # 跳过资源类型
            if isinstance(current, dict) and part in current:
                current = current[part]
            else:
                return None

        return current


if __name__ == '__main__':
    # 测试代码
    parser = FHIRSchemaParser()

    # 获取 Patient 资源定义
    patient = parser.get_definition('Patient')
    print(f"Patient 资源: {patient.name}")
    print(f"  描述: {patient.description}")
    print(f"  元素数: {len(patient.elements)}")
    for e in patient.elements[:5]:
        print(f"    {e.path}: {e.data_type} (min={e.cardinality_min}, max={e.cardinality_max}, required={e.required})")

    # 测试资源验证
    sample_patient = {
        'resourceType': 'Patient',
        'name': [{'family': '张三', 'given': ['李']}],
        'gender': 'male'
    }
    result = parser.validate_resource(sample_patient)
    print(f"\n验证结果: valid={result['valid']}")
    if result['errors']:
        print(f"  错误: {result['errors']}")
    if result['warnings']:
        print(f"  警告: {result['warnings']}")