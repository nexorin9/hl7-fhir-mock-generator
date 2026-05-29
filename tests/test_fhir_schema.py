"""
FHIR Schema Parser Tests
测试 FHIR R4/R4B JSON Schema 解析器
"""

import pytest
import json
import sys
import os

# Add src/python to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src', 'python'))

from fhir.schema_parser import FHIRSchemaParser, ElementDefinition, StructureDefinition


class TestFHIRSchemaParser:
    """FHIRSchemaParser 测试类"""

    def setup_method(self):
        """每个测试方法前设置"""
        self.parser = FHIRSchemaParser()

    def test_patient_definition_loaded(self):
        """测试 Patient 定义是否正确加载"""
        patient = self.parser.get_definition('Patient')
        assert patient is not None
        assert patient.resource_type == 'Patient'
        assert patient.name == 'Patient'
        # Patient 有 25 个内置元素
        assert len(patient.elements) >= 20

    def test_observation_definition_loaded(self):
        """测试 Observation 定义是否正确加载"""
        obs = self.parser.get_definition('Observation')
        assert obs is not None
        assert obs.resource_type == 'Observation'
        assert obs.name == 'Observation'

    def test_encounter_definition_loaded(self):
        """测试 Encounter 定义是否正确加载"""
        enc = self.parser.get_definition('Encounter')
        assert enc is not None
        assert enc.resource_type == 'Encounter'

    def test_get_all_definitions(self):
        """测试获取所有已加载的定义"""
        defs = self.parser.get_all_definitions()
        assert len(defs) >= 3  # Patient, Observation, Encounter
        resource_types = [d.resource_type for d in defs]
        assert 'Patient' in resource_types
        assert 'Observation' in resource_types

    def test_patient_required_elements(self):
        """测试 Patient 的必填元素"""
        patient = self.parser.get_definition('Patient')
        required = patient.get_required_elements()
        # name 是必填的
        required_names = [e.name for e in required]
        assert 'name' in required_names

    def test_observation_required_elements(self):
        """测试 Observation 的必填元素"""
        obs = self.parser.get_definition('Observation')
        required = obs.get_required_elements()
        required_names = [e.name for e in required]
        assert 'status' in required_names
        assert 'code' in required_names

    def test_validate_valid_patient(self):
        """测试验证有效的 Patient 资源"""
        valid_patient = {
            'resourceType': 'Patient',
            'name': [{'family': '张三', 'given': ['李']}],
            'gender': 'male'
        }
        result = self.parser.validate_resource(valid_patient)
        assert result['valid'] is True
        assert len(result['errors']) == 0

    def test_validate_missing_required_field(self):
        """测试验证缺失必填字段的资源"""
        invalid_patient = {
            'resourceType': 'Patient',
            'gender': 'male'
            # 缺少必填的 name 字段
        }
        result = self.parser.validate_resource(invalid_patient)
        assert result['valid'] is False
        assert len(result['errors']) > 0

    def test_get_data_type_info(self):
        """测试获取数据类型信息"""
        info = self.parser.get_data_type_info('string')
        assert info['base'] == 'string'

        info = self.parser.get_data_type_info('integer')
        assert info['base'] == 'integer'
        assert 'min' in info

        info = self.parser.get_data_type_info('HumanName')
        assert info['type'] == 'complex'

    def test_parse_element_path(self):
        """测试解析字段路径"""
        path = self.parser.parse_element_path('Patient.name.given')
        assert path == ['Patient', 'name', 'given']

    def test_resolve_path(self):
        """测试根据路径获取值"""
        resource = {
            'resourceType': 'Patient',
            'name': [{'family': '张三', 'given': ['李', '王']}],
            'gender': 'male'
        }
        value = self.parser.resolve_path(resource, 'Patient.gender')
        assert value == 'male'

        value = self.parser.resolve_path(resource, 'Patient.name')
        assert isinstance(value, list)

    def test_element_is_repeatable(self):
        """测试元素是否可重复"""
        patient = self.parser.get_definition('Patient')
        name_elem = patient.get_element('Patient.name')
        assert name_elem is not None
        assert name_elem.is_repeatable() is True

    def test_load_profile_from_dict(self):
        """测试从字典加载自定义 Profile"""
        custom_profile = {
            'resourceType': 'CustomResource',
            'name': 'CustomResource',
            'snapshot': {
                'element': [
                    {
                        'id': 'CustomResource.id',
                        'path': 'CustomResource.id',
                        'type': [{'code': 'id'}]
                    },
                    {
                        'id': 'CustomResource.name',
                        'path': 'CustomResource.name',
                        'type': [{'code': 'string'}],
                        'min': 1,
                        'max': '1'
                    }
                ]
            }
        }
        defn = self.parser.load_profile_from_json(custom_profile)
        assert defn.resource_type == 'CustomResource'
        assert len(defn.elements) >= 2


class TestElementDefinition:
    """ElementDefinition 测试类"""

    def test_is_repeatable_single(self):
        """测试单次出现的元素"""
        elem = ElementDefinition(path='Test.a', name='a', data_type='string', cardinality_max=1)
        assert elem.is_repeatable() is False

    def test_is_repeatable_multiple(self):
        """测试多次出现的元素"""
        elem = ElementDefinition(path='Test.a', name='a', data_type='string', cardinality_max=3)
        assert elem.is_repeatable() is True

    def test_is_repeatable_unlimited(self):
        """测试无限制出现的元素"""
        elem = ElementDefinition(path='Test.a', name='a', data_type='string', cardinality_max=-1)
        assert elem.is_repeatable() is True


class TestStructureDefinition:
    """StructureDefinition 测试类"""

    def test_get_required_elements(self):
        """测试获取必填元素"""
        elements = [
            ElementDefinition(path='Test.a', name='a', data_type='string', required=True),
            ElementDefinition(path='Test.b', name='b', data_type='string', required=False),
            ElementDefinition(path='Test.c', name='c', data_type='string', required=True),
        ]
        defn = StructureDefinition(resource_type='Test', name='Test', elements=elements)
        required = defn.get_required_elements()
        assert len(required) == 2
        required_names = [e.name for e in required]
        assert 'a' in required_names
        assert 'c' in required_names

    def test_get_elements_by_type(self):
        """测试根据类型获取元素"""
        elements = [
            ElementDefinition(path='Test.a', name='a', data_type='string'),
            ElementDefinition(path='Test.b', name='b', data_type='integer'),
            ElementDefinition(path='Test.c', name='c', data_type='string'),
        ]
        defn = StructureDefinition(resource_type='Test', name='Test', elements=elements)
        string_elems = defn.get_elements_by_type('string')
        assert len(string_elems) == 2


if __name__ == '__main__':
    pytest.main([__file__, '-v'])