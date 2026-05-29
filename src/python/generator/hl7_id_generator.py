"""
HL7 消息 MSH-10 Message UUID 生成器
确保每条消息有唯一的 Message Control ID
"""

import uuid
import hashlib
import time
from datetime import datetime
from typing import Optional, List
from dataclasses import dataclass


@dataclass
class MessageIDConfig:
    """Message ID 配置"""
    format: str = "uuid"       # uuid, timestamp, counter, custom
    include_timestamp: bool = True
    prefix: str = "MSG"
    max_length: int = 250


class MessageIDGenerator:
    """MSH-10 Message Control ID 生成器"""

    def __init__(self, config: Optional[MessageIDConfig] = None):
        self.config = config or MessageIDConfig()
        self.counter = 0
        self.generated_ids: set = set()
        self._last_reset_time = time.time()

    def generate(self) -> str:
        """生成唯一的 Message UUID"""
        self.counter += 1

        if self.config.format == "uuid":
            message_id = self._generate_uuid()
        elif self.config.format == "timestamp":
            message_id = self._generate_timestamp()
        elif self.config.format == "counter":
            message_id = self._generate_counter()
        elif self.config.format == "custom":
            message_id = self._generate_custom()
        else:
            message_id = self._generate_uuid()

        # 确保唯一性（处理极低概率的碰撞）
        while message_id in self.generated_ids:
            message_id = self._generate_uuid()

        self.generated_ids.add(message_id)
        return message_id[:self.config.max_length]

    def _generate_uuid(self) -> str:
        """UUID v4 格式（符合 HL7 标准）"""
        return str(uuid.uuid4()).upper()

    def _generate_timestamp(self) -> str:
        """时间戳嵌入格式（可追溯生成时间）"""
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S%f')[:-3]
        if self.config.include_timestamp:
            return f"{self.config.prefix}{timestamp}"
        return timestamp

    def _generate_counter(self) -> str:
        """计数器格式"""
        return f"{self.config.prefix}{self.counter:08d}"

    def _generate_custom(self) -> str:
        """自定义格式：前缀+时间戳+计数器"""
        timestamp = datetime.now().strftime('%m%d%H%M%S')
        return f"{self.config.prefix}{timestamp}{self.counter:04d}"

    def generate_batch(self, count: int) -> List[str]:
        """批量生成 Message UUID"""
        return [self.generate() for _ in range(count)]

    def check_duplicate(self, message_id: str) -> bool:
        """检查 ID 是否重复"""
        return message_id in self.generated_ids

    def reset(self):
        """重置生成器状态"""
        self.counter = 0
        self.generated_ids.clear()
        self._last_reset_time = time.time()

    def get_statistics(self) -> dict:
        """获取生成统计"""
        return {
            'total_generated': len(self.generated_ids),
            'counter': self.counter,
            'format': self.config.format,
        }


class HL7MessageSplitter:
    """HL7 消息分割器"""

    SEGMENT_DELIMITER = '\r'
    FIELD_DELIMITER = '|'
    COMPONENT_DELIMITER = '^'
    REPETITION_DELIMITER = '~'

    def __init__(self, message_id_generator: Optional[MessageIDGenerator] = None):
        self.message_id_generator = message_id_generator or MessageIDGenerator()

    def split_message(self, message_text: str) -> List[dict]:
        """
        分割 HL7 消息为段列表
        返回结构化数据
        """
        segments = []
        lines = message_text.strip().replace('\n', '\r').split('\r')

        for line in lines:
            line = line.strip()
            if not line:
                continue

            if '|' not in line:
                continue

            parts = line.split('|')
            seg_name = parts[0]

            fields = {}
            for i, part in enumerate(parts):
                position = i + 1
                # MSH.1 是字段分隔符（通常是 |），MSH.2 是编码字符
                fields[position] = part

            segments.append({
                'name': seg_name,
                'fields': fields
            })

        return segments

    def join_segments(self, segments: List[dict]) -> str:
        """将段列表合并为 HL7 消息文本"""
        lines = []

        for seg in segments:
            seg_name = seg.get('name', '')
            fields = seg.get('fields', {})

            # 按位置排序字段
            sorted_positions = sorted(fields.keys())
            field_values = [fields[pos] for pos in sorted_positions]

            line = self.FIELD_DELIMITER.join(field_values)
            lines.append(line)

        return self.SEGMENT_DELIMITER.join(lines)

    def update_msh10(self, segments: List[dict]) -> List[dict]:
        """更新 MSH-10（Message Control ID）"""
        for seg in segments:
            if seg['name'] == 'MSH':
                # MSH-10 是第 10 个字段（位置 10）
                new_id = self.message_id_generator.generate()
                seg['fields'][10] = new_id
                break

        return segments

    def reassemble_with_new_id(self, message_text: str) -> str:
        """重新组装消息并分配新的 Message UUID"""
        segments = self.split_message(message_text)
        segments = self.update_msh10(segments)
        return self.join_segments(segments)

    def split_batch(self, messages: List[str]) -> List[List[dict]]:
        """批量分割消息"""
        return [self.split_message(msg) for msg in messages]

    def extract_message_ids(self, message_text: str) -> Optional[str]:
        """从消息中提取现有的 Message ID"""
        segments = self.split_message(message_text)
        for seg in segments:
            if seg['name'] == 'MSH':
                # MSH-10 是第 10 个字段（位置 10）
                return seg['fields'].get(10)
        return None

    def validate_message_structure(self, message_text: str) -> dict:
        """验证消息结构"""
        errors = []
        warnings = []

        segments = self.split_message(message_text)

        if not segments:
            errors.append("消息为空或不包含有效的段")
            return {'valid': False, 'errors': errors, 'warnings': warnings}

        # 检查第一个段是否为 MSH
        if segments[0]['name'] != 'MSH':
            errors.append("第一条记录必须是 MSH 段")

        # 检查 MSH-10 是否存在
        msh_found = False
        for seg in segments:
            if seg['name'] == 'MSH':
                msh_found = True
                if 10 not in seg['fields']:
                    warnings.append("MSH 段缺少 MSH-10（Message Control ID）")
                elif not seg['fields'][10]:
                    warnings.append("MSH-10 为空")
                break

        if not msh_found:
            errors.append("未找到 MSH 段")

        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }


def create_message_splitter(format: str = "uuid") -> HL7MessageSplitter:
    """创建消息分割器"""
    config = MessageIDConfig(format=format)
    id_generator = MessageIDGenerator(config)
    return HL7MessageSplitter(message_id_generator=id_generator)