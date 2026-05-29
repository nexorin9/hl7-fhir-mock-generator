"""
HL7 Mock Message Generator
基于 HL7 Schema 和数据分布，生成符合业务语义的标准 HL7 v2.x 消息。
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple
import random
import string
import uuid
import datetime
from hl7.schema_parser import HL7SchemaParser, SegmentDef, FieldDef
from distribution.learner import DistributionLearner


@dataclass
class MockGenerator:
    """Mock 数据生成器基类"""
    schema_parser: HL7SchemaParser
    distribution_learner: Optional[DistributionLearner] = None

    def generate(self) -> Any:
        """生成 mock 数据"""
        raise NotImplementedError


class HL7MockGenerator(MockGenerator):
    """
    HL7 Mock 消息生成器
    基于 HL7 Schema 和数据分布，生成符合标准的消息。
    """

    def __init__(self, schema_parser: HL7SchemaParser,
                 distribution_learner: Optional[DistributionLearner] = None):
        super().__init__(schema_parser, distribution_learner)
        self.generated_ids: Dict[str, int] = {}  # 用于跟踪生成的 ID 连续性
        self.patient_ids: List[str] = []  # 存储生成的 Patient ID
        self.encounter_ids: List[str] = []  # 存储生成的 Encounter ID

    def generate_message(self, message_type: str = "ADT^A01",
                        boundary_ratio: float = 0.0) -> str:
        """
        生成完整的 HL7 消息

        Args:
            message_type: 消息类型（如 ADT^A01, ORU^R01 等）
            boundary_ratio: 边界案例比例（0.0 - 1.0）

        Returns:
            生成的 HL7 消息字符串
        """
        segments = []

        # 生成 MSH 段
        msh_segment = self._generate_msh(message_type)
        segments.append(("MSH", msh_segment))

        # 根据消息类型生成不同的段
        if message_type.startswith("ADT"):
            segments.extend(self._generate_adt_segments(boundary_ratio))
        elif message_type.startswith("ORU"):
            segments.extend(self._generate_oru_segments(boundary_ratio))
        elif message_type.startswith("OMG"):
            segments.extend(self._generate_order_segments(boundary_ratio))

        # 组装消息
        return self._assemble_message(segments)

    def _generate_msh(self, message_type: str) -> Dict[int, str]:
        """生成 MSH 段"""
        msh = self.schema_parser.get_segment("MSH")
        fields = {}

        # MSH.1: Field Separator
        fields[1] = "|"

        # MSH.2: Encoding Characters
        fields[2] = "^~\\&"

        # MSH.3: Sending Application
        fields[3] = self._generate_hd("HIS", "Hospital Information System")

        # MSH.4: Sending Facility
        fields[4] = self._generate_hd("HOST", "Main Hospital")

        # MSH.5: Receiving Application
        fields[5] = self._generate_hd("CIS", "Clinical Information System")

        # MSH.6: Receiving Facility
        fields[6] = self._generate_hd("LAB", "Laboratory")

        # MSH.7: Date/Time of Message
        fields[7] = datetime.datetime.now().strftime("%Y%m%d%H%MSS")

        # MSH.8: Security (optional)
        # fields[8] = ""

        # MSH.9: Message Type
        type_parts = message_type.split("^")
        msg_type = type_parts[1] if len(type_parts) > 1 else ''
        fields[9] = type_parts[0] + "^" + msg_type

        # MSH.10: Message Control ID (UUID)
        fields[10] = str(uuid.uuid4())

        # MSH.11: Processing ID
        fields[11] = "P"  # Production

        # MSH.12: Version ID
        fields[12] = "2.5"

        return fields

    def _generate_hd(self, namespace_id: str, facility_name: str = "") -> str:
        """生成 HD (Hierarchic Designator) 组件"""
        return f"{namespace_id}^{facility_name}" if facility_name else namespace_id

    def _generate_adt_segments(self, boundary_ratio: float) -> List[Tuple[str, Dict[int, str]]]:
        """生成 ADT 消息的段"""
        segments = []

        # 生成 PID 段
        pid_fields = self._generate_pid(boundary_ratio)
        segments.append(("PID", pid_fields))

        # 生成 PV1 段
        pv1_fields = self._generate_pv1(boundary_ratio)
        segments.append(("PV1", pv1_fields))

        # 可选：生成 NK1 (Next of Kin)
        if random.random() > 0.5:
            nk1_fields = self._generate_nk1()
            segments.append(("NK1", nk1_fields))

        # 可选：生成 AL1 (Allergy)
        if random.random() > 0.7:
            al1_fields = self._generate_al1()
            segments.append(("AL1", al1_fields))

        return segments

    def _generate_oru_segments(self, boundary_ratio: float) -> List[Tuple[str, Dict[int, str]]]:
        """生成 ORU (Observation Result) 消息的段"""
        segments = []

        # 生成 PID 段
        pid_fields = self._generate_pid(boundary_ratio)
        segments.append(("PID", pid_fields))

        # 生成 PV1 段
        pv1_fields = self._generate_pv1(boundary_ratio)
        segments.append(("PV1", pv1_fields))

        # 生成 ORC 段
        orc_fields = self._generate_orc()
        segments.append(("ORC", orc_fields))

        # 生成 OBR 段
        obr_fields = self._generate_obr()
        segments.append(("OBR", obr_fields))

        # 生成多个 OBX 段
        obx_count = random.randint(1, 5)
        for i in range(obx_count):
            obx_fields = self._generate_obx(i + 1)
            segments.append(("OBX", obx_fields))

        return segments

    def _generate_order_segments(self, boundary_ratio: float) -> List[Tuple[str, Dict[int, str]]]:
        """生成医嘱消息的段"""
        segments = []

        # 生成 PID 段
        pid_fields = self._generate_pid(boundary_ratio)
        segments.append(("PID", pid_fields))

        # 生成 PV1 段
        pv1_fields = self._generate_pv1(boundary_ratio)
        segments.append(("PV1", pv1_fields))

        # 生成 ORC 段
        orc_fields = self._generate_orc()
        segments.append(("ORC", orc_fields))

        # 生成 OBR 段
        obr_fields = self._generate_obr()
        segments.append(("OBR", obr_fields))

        return segments

    def _generate_pid(self, boundary_ratio: float) -> Dict[int, str]:
        """生成 PID 段"""
        pid = self.schema_parser.get_segment("PID")
        fields = {}

        # 生成唯一患者 ID
        patient_id = f"P{random.randint(100000, 999999)}"
        self.patient_ids.append(patient_id)

        # PID.1: Set ID PID
        fields[1] = "1"

        # PID.3: Patient Identifier List (required, repeatable)
        fields[3] = patient_id

        # PID.5: Patient Name (required, repeatable)
        fields[5] = self._generate_pn()

        # PID.7: Date of Birth
        fields[7] = self._generate_birth_date()

        # PID.8: Administrative Sex
        fields[8] = random.choice(['M', 'F', 'O', 'U'])

        # PID.11: Patient Address
        fields[11] = self._generate_address()

        return fields

    def _generate_pn(self) -> str:
        """生成人名 (XPN 格式)"""
        surnames = ["王", "李", "张", "刘", "陈", "杨", "赵", "黄", "周", "吴",
                    "徐", "孙", "胡", "朱", "高", "林", "何", "郭", "马", "罗"]
        given_names = ["伟", "芳", "娜", "敏", "静", "丽", "强", "磊", "军", "洋",
                       "勇", "艳", "杰", "涛", "明", "超", "秀英", "华", "红", "玉"]
        surname = random.choice(surnames)
        given_name = random.choice(given_names)
        role = random.choice(['', 'L'])
        return surname + "^" + given_name + "^" + random.choice(['张', '']) + "^" + "^" + role

    def _generate_birth_date(self) -> str:
        """生成出生日期"""
        start_date = datetime.datetime(1950, 1, 1)
        end_date = datetime.datetime(2010, 12, 31)
        delta = end_date - start_date
        random_days = random.randint(0, delta.days)
        birth_date = start_date + datetime.timedelta(days=random_days)
        return birth_date.strftime("%Y%m%d")

    def _generate_address(self) -> str:
        """生成地址 (XAD 格式)"""
        cities = ["北京", "上海", "广州", "深圳", "杭州", "南京", "武汉", "成都", "西安", "重庆"]
        streets = ["中山路", "人民路", "建设路", "解放路", "和平路", "胜利路", "朝阳路", "幸福路"]
        city = random.choice(cities)
        street = random.choice(streets)
        street_number = random.randint(1, 999)
        province = random.choice(['', 'Province'])
        zipcode = random.randint(100000, 999999)
        country = random.choice(['', 'CH'])
        country = random.choice(['', 'CH'])
        return street + str(street_number) + "^" + city + "^" + province + "^" + str(zipcode) + "^" + country

    def _generate_pv1(self, boundary_ratio: float) -> Dict[int, str]:
        """生成 PV1 段"""
        pv1 = self.schema_parser.get_segment("PV1")
        fields = {}

        # PV1.2: Patient Class (required)
        fields[2] = random.choice(['E', 'I', 'O', 'P', 'R', 'B'])

        # PV1.3: Assigned Patient Location
        floor = random.randint(1, 10)
        room = random.randint(1, 50)
        bed = random.choice(['A', 'B', 'C', ''])
        location_type = random.choice(['ICU', '普通病房', '特需病房'])
        fields[3] = str(floor) + "^" + str(room) + "^" + bed + "^" + location_type

        # PV1.7: Attending Doctor
        fields[7] = self._generate_xcn()

        # PV1.19: Visit Number
        visit_id = f"V{random.randint(100000, 999999)}"
        self.encounter_ids.append(visit_id)
        fields[19] = visit_id

        # PV1.44: Admit DateTime
        admit_date = datetime.datetime.now() - datetime.timedelta(days=random.randint(0, 30))
        fields[44] = admit_date.strftime("%Y%m%d%H%MSS")

        return fields

    def _generate_xcn(self) -> str:
        """生成 XCN (Extended Composite ID Number) 格式的人名"""
        doctor_names = ["赵医生", "钱医生", "孙医生", "李医生", "周医生"]
        name = random.choice(doctor_names)
        role = random.choice(['Attending', 'Consulting'])
        dept_code = random.choice(['001', '002', '003'])
        return "^" + name + "^" + str(random.randint(1000, 9999)) + "^" + dept_code + "^" + "^" + role

    def _generate_orc(self) -> Dict[int, str]:
        """生成 ORC 段"""
        orc = self.schema_parser.get_segment("ORC")
        fields = {}

        # ORC.1: Order Control (required)
        fields[1] = random.choice(['AF', 'CH', 'OC', 'RE', 'RQ'])

        # ORC.2: Placer Order Number
        fields[2] = f"PO{(uuid.uuid4().hex[:12]).upper()}"

        # ORC.3: Filler Order Number
        fields[3] = f"FO{(uuid.uuid4().hex[:12]).upper()}"

        # ORC.9: Date/Time of Transaction
        fields[9] = datetime.datetime.now().strftime("%Y%m%d%H%MSS")

        return fields

    def _generate_obr(self) -> Dict[int, str]:
        """生成 OBR 段"""
        obr = self.schema_parser.get_segment("OBR")
        fields = {}

        # OBR.4: Universal Service ID (required)
        fields[4] = random.choice([
            "CBC^血常规",
            "BMP^生化全项",
            "LFT^肝功能",
            "CRE^肾功能",
            "UA^尿常规",
            "HBA1C^糖化血红蛋白"
        ])

        # OBR.7: Observation Date/Time
        fields[7] = datetime.datetime.now().strftime("%Y%m%d%H%MSS")

        return fields

    def _generate_obx(self, set_id: int) -> Dict[int, str]:
        """生成 OBX 段"""
        obx = self.schema_parser.get_segment("OBX")
        fields = {}

        # OBX.1: Set ID OBX
        fields[1] = str(set_id)

        # OBX.2: Value Type
        fields[2] = random.choice(['ST', 'NM', 'CE'])

        # OBX.3: Observation Identifier
        test_items = [
            "WBC^白细胞",
            "RBC^红细胞",
            "HGB^血红蛋白",
            "HCT^红细胞压积",
            "PLT^血小板",
            "MCV^平均红细胞体积"
        ]
        fields[3] = random.choice(test_items)

        # OBX.5: Observation Value
        if fields[2] == 'NM':
            # 数值型
            fields[5] = str(round(random.uniform(3.0, 20.0), 2))
        else:
            # 文本型
            fields[5] = random.choice(["正常", "偏高", "偏低", "异常"])

        # OBX.6: Units
        units_map = {
            "WBC^白细胞": "10^9/L",
            "RBC^红细胞": "10^12/L",
            "HGB^血红蛋白": "g/L",
            "HCT^红细胞压积": "%",
            "PLT^血小板": "10^9/L",
            "MCV^平均红细胞体积": "fL"
        }
        obs_id = fields[3].split("^")[0]
        fields[6] = units_map.get(obs_id, "")

        # OBX.7: Reference Range
        fields[7] = random.choice(["", "3.5-9.5", "4.0-10.0", "120-160", "36-50"])

        # OBX.11: Observation Result Status
        fields[11] = random.choice(['F', 'C', 'P', 'X'])

        return fields

    def _generate_nk1(self) -> Dict[int, str]:
        """生成 NK1 段 (Next of Kin)"""
        nk1 = self.schema_parser.get_segment("NK1")
        fields = {}

        # NK1.2: Name
        fields[2] = self._generate_pn()

        # NK1.3: Relationship
        relationships = ["Spouse", "Parent", "Child", "Sibling", "Other"]
        fields[3] = random.choice(relationships)

        # NK1.4: Address
        fields[4] = self._generate_address()

        # NK1.5: Phone Number
        phone = f"1{random.randint(3, 9)}{random.randint(10000000, 99999999)}"
        fields[5] = phone

        return fields

    def _generate_al1(self) -> Dict[int, str]:
        """生成 AL1 段 (Patient Allergy)"""
        al1 = self.schema_parser.get_segment("AL1")
        fields = {}

        # AL1.2: Allergy Type
        fields[2] = random.choice(['DA', 'FA', 'NKA', 'PA'])

        # AL1.4: Allergy Description (required)
        allergies = ["青霉素", "头孢", "阿司匹林", "花生", "海鲜", "芒果"]
        fields[4] = random.choice(allergies)

        # AL1.5: Allergy Severity
        fields[5] = random.choice(['M', 'N', 'S'])

        return fields

    def _inject_boundary_cases(self, segment_name: str,
                              fields: Dict[int, str],
                              field_def: FieldDef,
                              boundary_ratio: float) -> Dict[int, str]:
        """
        注入边界案例

        根据 boundary_ratio 决定是否注入边界错误
        """
        if random.random() > boundary_ratio:
            return fields

        boundary_type = random.choice([
            'missing_required',
            'enum_overflow',
            'length_overflow',
            'type_mismatch'
        ])

        if boundary_type == 'missing_required' and field_def.required:
            # 删除必填字段
            if field_def.position in fields:
                del fields[field_def.position]

        elif boundary_type == 'enum_overflow' and field_def.enum_values:
            # 使用超出枚举范围的值
            fields[field_def.position] = "INVALID_ENUM_VALUE"

        elif boundary_type == 'length_overflow':
            # 生成超过最大长度的值
            fields[field_def.position] = "X" * (field_def.length + 10)

        elif boundary_type == 'type_mismatch':
            # 数据类型错误（数值字段放入字符串）
            if field_def.data_type == 'NM':
                fields[field_def.position] = "NotANumber"

        return fields

    def _assemble_message(self, segments: List[Tuple[str, Dict[int, str]]]) -> str:
        """
        将段列表组装为完整的 HL7 消息字符串
        """
        lines = []
        for seg_name, fields in segments:
            field_parts = []
            for pos in range(1, max(fields.keys()) + 2):
                if pos in fields:
                    field_parts.append(fields[pos])
                else:
                    field_parts.append("")
            line = f"{seg_name}|" + "|".join(field_parts)
            lines.append(line)

        return "\n".join(lines)

    def generate_batch(self, count: int, message_type: str = "ADT^A01",
                      boundary_ratio: float = 0.0) -> List[str]:
        """
        批量生成 HL7 消息

        Args:
            count: 生成数量
            message_type: 消息类型
            boundary_ratio: 边界案例比例

        Returns:
            消息字符串列表
        """
        messages = []
        for _ in range(count):
            msg = self.generate_message(message_type, boundary_ratio)
            messages.append(msg)
        return messages

    def validate_generated_message(self, message_text: str) -> Dict[str, Any]:
        """
        验证生成的 HL7 消息

        Returns:
            包含验证结果的字典
        """
        parser = HL7SchemaParser()
        segments = HL7SchemaParser.parse_hl7_message(message_text)
        segment_data = []

        for seg in segments:
            seg_data = {
                'name': seg['name'],
                'fields': {}
            }
            for pos, value in seg['fields'].items():
                seg_data['fields'][pos] = value
            segment_data.append(seg_data)

        return parser.validate_message(segment_data)


def demo():
    """演示 HL7 Mock 生成器的使用"""
    parser = HL7SchemaParser()
    generator = HL7MockGenerator(parser)

    print("=== 生成单条 ADT^A01 消息 ===")
    message = generator.generate_message("ADT^A01")
    print(message)
    print()

    print("=== 验证生成的消息 ===")
    result = generator.validate_generated_message(message)
    print(f"验证结果: {'通过' if result['valid'] else '失败'}")
    if result['errors']:
        print(f"错误: {result['errors']}")
    if result['warnings']:
        print(f"警告: {result['warnings']}")
    print()

    print("=== 批量生成 3 条消息 ===")
    messages = generator.generate_batch(3, "ORU^R01")
    for i, msg in enumerate(messages, 1):
        print(f"\n--- 消息 {i} ---")
        print(msg)


if __name__ == '__main__':
    demo()