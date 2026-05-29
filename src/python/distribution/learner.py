"""
Data Distribution Learner
从历史 HL7/FHIR 消息中学习字段值域分布，用于生成逼真的 mock 数据。
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple
from collections import defaultdict
from datetime import datetime, timedelta
import json
import re
import random
import math


@dataclass
class NumericalDistribution:
    """记录数值字段的分布"""
    field_path: str
    mean: float = 0.0
    std_dev: float = 1.0
    min_val: float = 0.0
    max_val: float = 100.0
    sample_count: int = 0

    def generate(self) -> float:
        """生成符合分布的数值"""
        # 使用 Box-Muller 变换生成正态分布随机数
        u1 = random.random()
        u2 = random.random()
        while u1 == 0:
            u1 = random.random()
        z = math.sqrt(-2.0 * math.log(u1)) * math.cos(2.0 * math.pi * u2)
        value = self.mean + z * self.std_dev
        # 限制在范围内
        return max(self.min_val, min(self.max_val, value))

    def to_dict(self) -> Dict[str, Any]:
        return {
            'type': 'numerical',
            'field_path': self.field_path,
            'mean': self.mean,
            'std_dev': self.std_dev,
            'min': self.min_val,
            'max': self.max_val,
            'sample_count': self.sample_count
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'NumericalDistribution':
        dist = cls(field_path=data['field_path'])
        dist.mean = data.get('mean', 0.0)
        dist.std_dev = data.get('std_dev', 1.0)
        dist.min_val = data.get('min', 0.0)
        dist.max_val = data.get('max', 100.0)
        dist.sample_count = data.get('sample_count', 0)
        return dist


@dataclass
class CategoricalDistribution:
    """记录枚举字段的分布"""
    field_path: str
    values: Dict[str, int] = field(default_factory=dict)  # 值 -> 频次
    total_count: int = 0

    def add_value(self, value: str):
        """添加一个观测值"""
        self.values[value] = self.values.get(value, 0) + 1
        self.total_count += 1

    def get_frequency(self, value: str) -> float:
        """获取值的频率"""
        if self.total_count == 0:
            return 0.0
        return self.values.get(value, 0) / self.total_count

    def generate(self) -> str:
        """根据频率分布生成值"""
        if not self.values:
            return ""
        # 加权随机选择
        items = list(self.values.items())
        weights = [count for _, count in items]
        return random.choices([v for v, _ in items], weights=weights, k=1)[0]

    def get_top_values(self, n: int = 10) -> List[Tuple[str, float]]:
        """获取最常见的 n 个值"""
        sorted_values = sorted(self.values.items(), key=lambda x: x[1], reverse=True)
        return [(v, self.get_frequency(v)) for v, _ in sorted_values[:n]]

    def to_dict(self) -> Dict[str, Any]:
        return {
            'type': 'categorical',
            'field_path': self.field_path,
            'values': self.values,
            'total_count': self.total_count
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'CategoricalDistribution':
        dist = cls(field_path=data['field_path'])
        dist.values = data.get('values', {})
        dist.total_count = data.get('total_count', 0)
        return dist


@dataclass
class TemporalDistribution:
    """记录日期时间字段的分布"""
    field_path: str
    format_pattern: str = "%Y%m%d%H%M%S"
    hour_distribution: Dict[int, int] = field(default_factory=dict)  # 小时 -> 频次
    day_of_week_distribution: Dict[int, int] = field(default_factory=dict)  # 星期 -> 频次
    sample_count: int = 0

    def add_datetime(self, dt_str: str):
        """添加一个日期时间观测值"""
        if not dt_str:
            return
        self.sample_count += 1

        # 清理字符串
        dt_str = dt_str.strip()

        # 根据字符串特征选择格式
        if len(dt_str) >= 14 and dt_str[8:10].isdigit():  # YYYYMMDDHHMMSS
            fmt = "%Y%m%d%H%M%S"
            parse_str = dt_str[:14]
            self.format_pattern = "%Y%m%d%H%M%S"
        elif '-' in dt_str and ':' in dt_str:  # YYYY-MM-DD HH:MM:SS
            fmt = "%Y-%m-%d %H:%M:%S"
            parse_str = dt_str[:19]
            self.format_pattern = "%Y-%m-%d %H:%M:%S"
        elif '-' in dt_str:  # YYYY-MM-DD
            fmt = "%Y-%m-%d"
            parse_str = dt_str[:10]
            self.format_pattern = "%Y-%m-%d"
        elif '/' in dt_str and ':' in dt_str:  # YYYY/MM/DD HH:MM:SS
            fmt = "%Y/%m/%d %H:%M:%S"
            parse_str = dt_str[:19]
            self.format_pattern = "%Y/%m/%d %H:%M:%S"
        elif '/' in dt_str:  # YYYY/MM/DD
            fmt = "%Y/%m/%d"
            parse_str = dt_str[:10]
            self.format_pattern = "%Y/%m/%d"
        elif len(dt_str) == 8:  # YYYYMMDD
            fmt = "%Y%m%d"
            parse_str = dt_str[:8]
            self.format_pattern = "%Y%m%d"
        else:
            return

        try:
            dt = datetime.strptime(parse_str, fmt)
            hour = dt.hour
            dow = dt.weekday()

            self.hour_distribution[hour] = self.hour_distribution.get(hour, 0) + 1
            self.day_of_week_distribution[dow] = self.day_of_week_distribution.get(dow, 0) + 1
        except (ValueError, TypeError):
            pass

    def generate(self) -> str:
        """根据分布生成日期时间"""
        # 默认时间（参考时间点）
        base = datetime(2024, 1, 1, 12, 0, 0)

        # 根据小时分布选择小时
        if self.hour_distribution:
            hours = list(self.hour_distribution.keys())
            weights = list(self.hour_distribution.values())
            hour = random.choices(hours, weights=weights, k=1)[0]
        else:
            hour = 12

        # 根据星期分布选择星期
        if self.day_of_week_distribution:
            days = list(self.day_of_week_distribution.keys())
            weights = list(self.day_of_week_distribution.values())
            day = random.choices(days, weights=weights, k=1)[0]
        else:
            day = 0

        # 生成日期时间
        dt = base + timedelta(days=day, hours=hour)
        return dt.strftime(self.format_pattern)

    def to_dict(self) -> Dict[str, Any]:
        return {
            'type': 'temporal',
            'field_path': self.field_path,
            'format_pattern': self.format_pattern,
            'hour_distribution': self.hour_distribution,
            'day_of_week_distribution': self.day_of_week_distribution,
            'sample_count': self.sample_count
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'TemporalDistribution':
        dist = cls(field_path=data['field_path'])
        dist.format_pattern = data.get('format_pattern', "%Y%m%d%H%M%S")
        dist.hour_distribution = data.get('hour_distribution', {})
        dist.day_of_week_distribution = data.get('day_of_week_distribution', {})
        dist.sample_count = data.get('sample_count', 0)
        return dist


@dataclass
class ReferenceMapper:
    """记录 ID 引用关系（如 PatientID -> PatientID 映射）"""
    references: Dict[str, Dict[str, str]] = field(default_factory=dict)  # source_type -> {source_id -> target_id}

    def add_reference(self, source_type: str, source_id: str, target_id: str):
        """添加一个引用关系"""
        if source_type not in self.references:
            self.references[source_type] = {}
        self.references[source_type][source_id] = target_id

    def get_reference(self, source_type: str, source_id: str) -> Optional[str]:
        """获取引用目标"""
        return self.references.get(source_type, {}).get(source_id)

    def get_all_ids(self, resource_type: str) -> List[str]:
        """获取特定类型的所有 ID"""
        return list(self.references.get(resource_type, {}).values())

    def generate_id(self, resource_type: str) -> str:
        """为特定资源类型生成新 ID"""
        import uuid
        return str(uuid.uuid4())

    def to_dict(self) -> Dict[str, Any]:
        return {
            'references': self.references
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ReferenceMapper':
        mapper = cls()
        mapper.references = data.get('references', {})
        return mapper


class DistributionLearner:
    """
    从消息样本中学习分布
    """

    def __init__(self):
        self.numerical_distributions: Dict[str, NumericalDistribution] = {}
        self.categorical_distributions: Dict[str, CategoricalDistribution] = {}
        self.temporal_distributions: Dict[str, TemporalDistribution] = {}
        self.reference_mappers: Dict[str, ReferenceMapper] = {}

    def learn_from_hl7_message(self, message_text: str) -> None:
        """从 HL7 消息学习分布"""
        from hl7.schema_parser import HL7SchemaParser

        parser = HL7SchemaParser()
        segments = HL7SchemaParser.parse_hl7_message(message_text)

        for seg in segments:
            seg_name = seg['name']
            fields = seg['fields']

            for pos, value in fields.items():
                if not value:
                    continue

                field_path = f"{seg_name}.{pos}"

                # 判断字段类型并学习
                if seg_name == 'MSH':
                    if pos == 7:  # DateTimeOfMessage
                        self._learn_temporal(field_path, value)
                    elif pos == 10:  # MessageControlID
                        self._learn_categorical(field_path, value)
                elif seg_name == 'PID':
                    if pos == 7:  # DateOfBirth
                        self._learn_temporal(field_path, value)
                    elif pos == 8:  # AdministrativeSex
                        self._learn_categorical(field_path, value)
                    elif pos == 3:  # PatientIdentifierList
                        self._learn_categorical(field_path, value)
                elif seg_name == 'OBX':
                    if pos == 5:  # ObservationValue - 可能是数值
                        if self._is_numeric(value):
                            self._learn_numerical(field_path, value)
                        else:
                            self._learn_categorical(field_path, value)
                    elif pos == 11:  # ObservationResultStatus
                        self._learn_categorical(field_path, value)

    def learn_from_fhir_resource(self, resource: Dict[str, Any]) -> None:
        """从 FHIR Resource 学习分布"""
        resource_type = resource.get('resourceType', 'Unknown')

        for key, value in resource.items():
            if value is None:
                continue

            field_path = f"{resource_type}.{key}"

            # 根据字段名判断类型
            if any(t in key.lower() for t in ['date', 'time', 'birth', 'created', 'issued']):
                self._learn_temporal(field_path, str(value))
            elif any(t in key.lower() for t in ['id', 'identifier']):
                self._learn_categorical(field_path, str(value))
            elif isinstance(value, bool):
                self._learn_categorical(field_path, str(value))
            elif isinstance(value, (int, float)):
                self._learn_numerical(field_path, str(value))
            elif isinstance(value, str):
                if self._is_numeric(value):
                    self._learn_numerical(field_path, value)
                else:
                    self._learn_categorical(field_path, value)
            elif isinstance(value, list):
                for item in value:
                    if isinstance(item, dict):
                        self.learn_from_fhir_resource(item)
                    else:
                        self._learn_categorical(field_path, str(item))
            elif isinstance(value, dict):
                # 递归处理嵌套对象
                self._learn_from_fhir_element(field_path, value)

    def _learn_from_fhir_element(self, base_path: str, element: Dict[str, Any]) -> None:
        """处理 FHIR 元素的嵌套字段"""
        for key, value in element.items():
            if value is None:
                continue

            field_path = f"{base_path}.{key}"

            if isinstance(value, bool):
                self._learn_categorical(field_path, str(value))
            elif isinstance(value, (int, float)):
                self._learn_numerical(field_path, str(value))
            elif isinstance(value, str):
                if self._is_numeric(value):
                    self._learn_numerical(field_path, value)
                else:
                    self._learn_categorical(field_path, value)
            elif isinstance(value, list):
                for item in value:
                    if isinstance(item, dict):
                        self._learn_from_fhir_element(field_path, item)
                    else:
                        self._learn_categorical(field_path, str(item))
            elif isinstance(value, dict):
                self._learn_from_fhir_element(field_path, value)

    def _learn_numerical(self, field_path: str, value: str) -> None:
        """学习数值分布"""
        try:
            num_value = float(value)
        except (ValueError, TypeError):
            return

        if field_path not in self.numerical_distributions:
            self.numerical_distributions[field_path] = NumericalDistribution(field_path=field_path)

        dist = self.numerical_distributions[field_path]
        dist.sample_count += 1

        # 在线更新均值和标准差
        old_mean = dist.mean
        dist.mean = (old_mean * (dist.sample_count - 1) + num_value) / dist.sample_count
        if dist.sample_count > 1:
            dist.std_dev = math.sqrt(
                (dist.std_dev ** 2 * (dist.sample_count - 2) +
                 (num_value - old_mean) ** 2) / (dist.sample_count - 1)
            )

        # 更新范围
        dist.min_val = min(dist.min_val, num_value)
        dist.max_val = max(dist.max_val, num_value)

    def _learn_categorical(self, field_path: str, value: str) -> None:
        """学习枚举分布"""
        if field_path not in self.categorical_distributions:
            self.categorical_distributions[field_path] = CategoricalDistribution(field_path=field_path)

        self.categorical_distributions[field_path].add_value(str(value))

    def _learn_temporal(self, field_path: str, value: str) -> None:
        """学习时间分布"""
        if field_path not in self.temporal_distributions:
            self.temporal_distributions[field_path] = TemporalDistribution(field_path=field_path)

        self.temporal_distributions[field_path].add_datetime(str(value))

    def _is_numeric(self, value: str) -> bool:
        """判断是否为数值"""
        try:
            float(value)
            return True
        except (ValueError, TypeError):
            return False

    def generate(self, field_path: str) -> Any:
        """为指定字段生成值"""
        # 优先使用已有分布
        if field_path in self.categorical_distributions:
            return self.categorical_distributions[field_path].generate()
        elif field_path in self.numerical_distributions:
            return self.numerical_distributions[field_path].generate()
        elif field_path in self.temporal_distributions:
            return self.temporal_distributions[field_path].generate()
        return None

    def serialize(self) -> Dict[str, Any]:
        """序列化分布数据"""
        return {
            'numerical': {k: v.to_dict() for k, v in self.numerical_distributions.items()},
            'categorical': {k: v.to_dict() for k, v in self.categorical_distributions.items()},
            'temporal': {k: v.to_dict() for k, v in self.temporal_distributions.items()},
            'references': {k: v.to_dict() for k, v in self.reference_mappers.items()}
        }

    def deserialize(self, data: Dict[str, Any]) -> None:
        """反序列化分布数据"""
        self.numerical_distributions = {
            k: NumericalDistribution.from_dict(v) for k, v in data.get('numerical', {}).items()
        }
        self.categorical_distributions = {
            k: CategoricalDistribution.from_dict(v) for k, v in data.get('categorical', {}).items()
        }
        self.temporal_distributions = {
            k: TemporalDistribution.from_dict(v) for k, v in data.get('temporal', {}).items()
        }
        self.reference_mappers = {
            k: ReferenceMapper.from_dict(v) for k, v in data.get('references', {}).items()
        }

    def save_to_file(self, file_path: str) -> None:
        """保存分布数据到文件"""
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(self.serialize(), f, ensure_ascii=False, indent=2)

    @classmethod
    def load_from_file(cls, file_path: str) -> 'DistributionLearner':
        """从文件加载分布数据"""
        learner = cls()
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        learner.deserialize(data)
        return learner