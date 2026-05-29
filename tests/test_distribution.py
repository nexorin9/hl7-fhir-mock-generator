"""
测试数据分布学习器
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src', 'python'))

import pytest
import json
from distribution import (
    DistributionLearner,
    NumericalDistribution,
    CategoricalDistribution,
    TemporalDistribution,
    ReferenceMapper
)


class TestNumericalDistribution:
    """测试数值分布"""

    def test_generate_in_range(self):
        """生成的值应在范围内"""
        dist = NumericalDistribution(field_path='test.num')
        dist.mean = 50.0
        dist.std_dev = 10.0
        dist.min_val = 0.0
        dist.max_val = 100.0
        dist.sample_count = 100

        for _ in range(100):
            value = dist.generate()
            assert 0.0 <= value <= 100.0

    def test_serialization(self):
        """测试序列化/反序列化"""
        dist = NumericalDistribution(field_path='test.num')
        dist.mean = 25.0
        dist.std_dev = 5.0
        dist.min_val = 10.0
        dist.max_val = 40.0
        dist.sample_count = 50

        data = dist.to_dict()
        restored = NumericalDistribution.from_dict(data)

        assert restored.field_path == 'test.num'
        assert restored.mean == 25.0
        assert restored.std_dev == 5.0
        assert restored.min_val == 10.0
        assert restored.max_val == 40.0


class TestCategoricalDistribution:
    """测试枚举分布"""

    def test_add_value(self):
        """添加值后频次正确"""
        dist = CategoricalDistribution(field_path='test.cat')
        dist.add_value('A')
        dist.add_value('A')
        dist.add_value('B')

        assert dist.values['A'] == 2
        assert dist.values['B'] == 1
        assert dist.total_count == 3

    def test_frequency(self):
        """频率计算正确"""
        dist = CategoricalDistribution(field_path='test.cat')
        dist.add_value('A')
        dist.add_value('A')
        dist.add_value('B')

        assert dist.get_frequency('A') == pytest.approx(2/3, rel=0.01)
        assert dist.get_frequency('B') == pytest.approx(1/3, rel=0.01)
        assert dist.get_frequency('C') == 0.0

    def test_generate_respects_distribution(self):
        """生成值应符合分布"""
        dist = CategoricalDistribution(field_path='test.cat')
        for _ in range(100):
            dist.add_value('A')
        for _ in range(1):
            dist.add_value('B')

        # 多次生成，A 应该比 B 常见得多
        results = [dist.generate() for _ in range(100)]
        a_count = results.count('A')
        assert a_count > 80  # 至少 80% 应该是 A

    def test_serialization(self):
        """测试序列化/反序列化"""
        dist = CategoricalDistribution(field_path='test.cat')
        dist.add_value('X')
        dist.add_value('Y')

        data = dist.to_dict()
        restored = CategoricalDistribution.from_dict(data)

        assert restored.field_path == 'test.cat'
        assert restored.values['X'] == 1
        assert restored.values['Y'] == 1


class TestTemporalDistribution:
    """测试时间分布"""

    def test_add_datetime(self):
        """添加日期时间后分布正确"""
        dist = TemporalDistribution(field_path='test.dt')

        # 添加一些测试数据
        dist.add_datetime('20240115100000')  # 2024-01-15 10:00:00
        dist.add_datetime('20240115140000')  # 2024-01-15 14:00:00
        dist.add_datetime('20240116100000')  # 2024-01-16 10:00:00

        assert dist.sample_count == 3
        assert 10 in dist.hour_distribution
        assert 14 in dist.hour_distribution

    def test_serialization(self):
        """测试序列化/反序列化"""
        dist = TemporalDistribution(field_path='test.dt')
        dist.add_datetime('20240115100000')
        dist.format_pattern = '%Y%m%d%H%M%S'

        data = dist.to_dict()
        restored = TemporalDistribution.from_dict(data)

        assert restored.field_path == 'test.dt'
        assert restored.format_pattern == '%Y%m%d%H%M%S'
        assert restored.sample_count == 1


class TestReferenceMapper:
    """测试引用映射器"""

    def test_add_and_get_reference(self):
        """添加和获取引用"""
        mapper = ReferenceMapper()
        mapper.add_reference('Patient', 'p1', 'patient-001')
        mapper.add_reference('Observation', 'o1', 'obs-001')

        assert mapper.get_reference('Patient', 'p1') == 'patient-001'
        assert mapper.get_reference('Observation', 'o1') == 'obs-001'
        assert mapper.get_reference('Patient', 'o1') is None

    def test_get_all_ids(self):
        """获取所有 ID"""
        mapper = ReferenceMapper()
        mapper.add_reference('Patient', 'p1', 'patient-001')
        mapper.add_reference('Patient', 'p2', 'patient-002')

        ids = mapper.get_all_ids('Patient')
        assert len(ids) == 2
        assert 'patient-001' in ids
        assert 'patient-002' in ids

    def test_serialization(self):
        """测试序列化/反序列化"""
        mapper = ReferenceMapper()
        mapper.add_reference('Patient', 'p1', 'patient-001')

        data = mapper.to_dict()
        restored = ReferenceMapper.from_dict(data)

        assert restored.get_reference('Patient', 'p1') == 'patient-001'


class TestDistributionLearner:
    """测试分布学习器"""

    def test_learn_from_hl7_message(self):
        """从 HL7 消息学习分布"""
        learner = DistributionLearner()

        # 模拟 HL7 消息
        message = (
            "MSH|^~\\&|HIS|HOSP|LIS|LAB|20240115123000||ORU^R01|MSG001|P|2.5\r"
            "PID|1||12345^^^HOSP^MR||Smith^John||19800515|M"
        )

        learner.learn_from_hl7_message(message)

        # 检查是否学习了时间分布
        assert len(learner.temporal_distributions) > 0

        # 检查是否学习了枚举分布
        assert len(learner.categorical_distributions) > 0

    def test_learn_from_fhir_resource(self):
        """从 FHIR Resource 学习分布"""
        learner = DistributionLearner()

        # 模拟 FHIR Patient 资源
        patient = {
            'resourceType': 'Patient',
            'id': 'patient-001',
            'gender': 'male',
            'birthDate': '1980-05-15'
        }

        learner.learn_from_fhir_resource(patient)

        # 检查是否学习了枚举分布
        assert len(learner.categorical_distributions) > 0

    def test_serialize_deserialize(self):
        """测试序列化/反序列化"""
        learner = DistributionLearner()

        # 添加一些测试数据
        cat_dist = CategoricalDistribution(field_path='test.gender')
        cat_dist.add_value('male')
        cat_dist.add_value('female')
        learner.categorical_distributions['gender'] = cat_dist

        # 序列化
        data = learner.serialize()
        json_str = json.dumps(data)

        # 反序列化
        restored_learner = DistributionLearner()
        restored_learner.deserialize(json.loads(json_str))

        assert 'gender' in restored_learner.categorical_distributions
        assert restored_learner.categorical_distributions['gender'].values['male'] == 1
        assert restored_learner.categorical_distributions['gender'].values['female'] == 1

    def test_generate(self):
        """测试生成功能"""
        learner = DistributionLearner()

        # 添加分布数据
        cat_dist = CategoricalDistribution(field_path='gender')
        cat_dist.add_value('male')
        learner.categorical_distributions['gender'] = cat_dist

        # 生成值
        generated = learner.generate('gender')
        assert generated == 'male'


if __name__ == '__main__':
    pytest.main([__file__, '-v'])