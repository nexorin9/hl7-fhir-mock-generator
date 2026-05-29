"""
Tests for HL7 Mock Generator
"""

import sys
sys.path.insert(0, 'src/python')

from generator.hl7_generator import HL7MockGenerator, HL7SchemaParser


def test_hl7_generator_basic():
    """测试基本生成功能"""
    parser = HL7SchemaParser()
    generator = HL7MockGenerator(parser)

    msg = generator.generate_message("ADT^A01")
    assert msg.startswith("MSH"), "消息应以 MSH 段开始"
    assert "PID" in msg, "消息应包含 PID 段"
    assert "PV1" in msg, "消息应包含 PV1 段"
    print("test_hl7_generator_basic PASSED")


def test_hl7_generator_batch():
    """测试批量生成"""
    parser = HL7SchemaParser()
    generator = HL7MockGenerator(parser)

    messages = generator.generate_batch(3, "ORU^R01")
    assert len(messages) == 3, "应生成 3 条消息"
    for msg in messages:
        assert "MSH" in msg, "每条消息应包含 MSH 段"
        assert "OBX" in msg, "ORU 消息应包含 OBX 段"
    print("test_hl7_generator_batch PASSED")


def test_hl7_generator_message_types():
    """测试不同消息类型"""
    parser = HL7SchemaParser()
    generator = HL7MockGenerator(parser)

    # ADT 消息
    adt_msg = generator.generate_message("ADT^A01")
    assert "ADT^A01" in adt_msg or "ADT" in adt_msg

    # ORU 消息
    oru_msg = generator.generate_message("ORU^R01")
    assert "ORU^R01" in oru_msg or "ORU" in oru_msg
    assert "OBX" in oru_msg, "ORU 消息应包含 OBX 段"

    print("test_hl7_generator_message_types PASSED")


def test_hl7_segments():
    """测试各段生成"""
    parser = HL7SchemaParser()
    generator = HL7MockGenerator(parser)

    msg = generator.generate_message("ADT^A01")
    lines = msg.split('\n')

    # 验证 MSH 段
    assert any('MSH' in line for line in lines), "应有 MSH 段"
    # 验证 PID 段
    assert any('PID' in line for line in lines), "应有 PID 段"
    # 验证 PV1 段
    assert any('PV1' in line for line in lines), "应有 PV1 段"

    print("test_hl7_segments PASSED")


def test_boundary_injection():
    """测试边界案例注入"""
    parser = HL7SchemaParser()
    generator = HL7MockGenerator(parser)

    # 生成带边界案例的消息
    msg = generator.generate_message("ADT^A01", boundary_ratio=0.1)
    assert msg is not None
    print("test_boundary_injection PASSED")


def test_validate_message():
    """测试消息验证"""
    parser = HL7SchemaParser()
    generator = HL7MockGenerator(parser)

    msg = generator.generate_message("ADT^A01")
    result = generator.validate_generated_message(msg)

    # 基本验证结果结构
    assert 'valid' in result
    assert 'errors' in result
    assert 'warnings' in result
    print("test_validate_message PASSED")


if __name__ == '__main__':
    test_hl7_generator_basic()
    test_hl7_generator_batch()
    test_hl7_generator_message_types()
    test_hl7_segments()
    test_boundary_injection()
    test_validate_message()
    print("\n=== All tests passed ===")