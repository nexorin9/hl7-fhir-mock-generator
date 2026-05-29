"""
HL7/FHIR Mock Data Generator CLI
使用 click 实现的命令行接口，支持 generate、schema、distribution、validate 等子命令。
"""

import click
import json
import sys
from pathlib import Path

# 添加 src 目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from hl7.schema_parser import HL7SchemaParser
from fhir.schema_parser import FHIRSchemaParser
from generator.hl7_generator import HL7MockGenerator
from generator.fhir_generator import FHIRMockGenerator
from distribution.learner import DistributionLearner
from config.config_parser import ConfigLoader


@click.group()
@click.version_option(version="0.1.0")
def cli():
    """HL7/FHIR Mock Data Generator - 生成模拟测试数据"""
    pass


@cli.command()
@click.option("--schema", "-s", type=click.Path(exists=True), help="Schema 文件路径 (HL7/FHIR)")
@click.option("--output", "-o", type=click.Path(), default="output.txt", help="输出文件路径")
@click.option("--count", "-c", type=int, default=1, help="生成消息数量")
@click.option("--type", "-t", default="ADT^A01", help="HL7 消息类型 (如 ADT^A01, ORU^R01)")
@click.option("--boundary-ratio", "-b", type=float, default=0.0, help="边界案例比例 (0.0-1.0)")
@click.option("--distribution", "-d", type=click.Path(exists=True), help="分布数据文件路径")
@click.option("--config", "-C", type=click.Path(exists=True), help="配置文件路径")
def generate(schema, output, count, type, boundary_ratio, distribution, config):
    """生成 Mock HL7/FHIR 消息"""
    try:
        # 确定 Schema 类型
        schema_path = Path(schema) if schema else None
        if schema_path and schema_path.suffix == ".json":
            # 检查是否为 FHIR Schema
            with open(schema_path, 'r', encoding='utf-8') as f:
                schema_content = json.load(f)
                if "resourceType" in schema_content or "type" in schema_content and schema_content.get("type") == "object":
                    # 可能是 FHIR
                    if "$schema" in schema_content or "properties" in schema_content:
                        click.echo("检测到 FHIR Schema")
                        _generate_fhir(schema_path, output, count, type, boundary_ratio, distribution)
                        return

        # 默认使用 HL7
        click.echo("使用 HL7 v2.x 模式生成消息...")
        _generate_hl7(schema_path, output, count, type, boundary_ratio, distribution)

    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        sys.exit(1)


def _generate_hl7(schema_path, output, count, msg_type, boundary_ratio, distribution_path):
    """生成 HL7 消息"""
    parser = HL7SchemaParser()

    # 加载自定义 Schema
    if schema_path:
        try:
            parser.load_segment_from_file(str(schema_path))
            click.echo(f"已加载 Schema: {schema_path}")
        except Exception as e:
            click.echo(f"加载 Schema 失败: {e}", err=True)

    # 加载分布数据
    learner = None
    if distribution_path:
        try:
            learner = DistributionLearner()
            learner.load_from_file(str(distribution_path))
            click.echo(f"已加载分布数据: {distribution_path}")
        except Exception as e:
            click.echo(f"加载分布数据失败: {e}", err=True)

    # 生成消息
    generator = HL7MockGenerator(parser, learner)
    messages = generator.generate_batch(count, msg_type, boundary_ratio)

    # 输出到文件
    output_path = Path(output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w', encoding='utf-8') as f:
        for i, msg in enumerate(messages, 1):
            f.write(f"=== 消息 {i} ===\n")
            f.write(msg)
            f.write("\n\n")

    click.echo(f"成功生成 {count} 条消息，输出到: {output}")
    click.echo(f"边界案例比例: {boundary_ratio * 100:.1f}%")


def _generate_fhir(schema_path, output, count, resource_type, boundary_ratio, distribution_path):
    """生成 FHIR 资源"""
    parser = FHIRSchemaParser()

    # 加载自定义 Schema
    if schema_path:
        try:
            parser.load_profile_from_file(str(schema_path))
            click.echo(f"已加载 FHIR Profile: {schema_path}")
        except Exception as e:
            click.echo(f"加载 FHIR Profile 失败: {e}", err=True)

    # 生成资源
    generator = FHIRMockGenerator(parser)
    resources = generator.generate_batch(count, resource_type, boundary_ratio)

    # 输出到文件
    output_path = Path(output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w', encoding='utf-8') as f:
        for i, resource in enumerate(resources, 1):
            f.write(f"=== {resource_type} {i} ===\n")
            f.write(json.dumps(resource, ensure_ascii=False, indent=2))
            f.write("\n\n")

    click.echo(f"成功生成 {count} 个 {resource_type} 资源，输出到: {output}")


@cli.command()
@click.option("--schema", "-s", type=click.Path(exists=True), help="Schema 文件路径")
@click.option("--segment", "--seg", help="显示指定段定义")
def schema(schema, segment):
    """显示 Schema 定义"""
    try:
        hl7_parser = HL7SchemaParser()
        fhir_parser = FHIRSchemaParser()

        if schema:
            # 加载外部 Schema
            schema_path = Path(schema)
            if schema_path.suffix == ".json":
                with open(schema_path, 'r', encoding='utf-8') as f:
                    content = json.load(f)
                    if "resourceType" in content:
                        fhir_parser.load_profile_from_file(str(schema_path))
                        _display_fhir_schema(fhir_parser, segment)
                    else:
                        hl7_parser.load_segment_from_file(str(schema_path))
                        _display_hl7_schema(hl7_parser, segment)
            else:
                click.echo("不支持的 Schema 格式", err=True)
        else:
            # 显示内置 Schema
            _display_hl7_schema(hl7_parser, segment)

    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        sys.exit(1)


def _display_hl7_schema(parser, segment_name):
    """显示 HL7 Schema"""
    if segment_name:
        seg = parser.get_segment(segment_name.upper())
        if seg:
            click.echo(f"\n=== {seg.name} ({seg.description}) ===")
            click.echo(f"{'位置':<6} {'名称':<35} {'类型':<8} {'长度':<6} {'必填':<6} {'枚举值'}")
            click.echo("-" * 100)
            for f in seg.fields:
                enum_str = ",".join(f.enum_values[:5]) if f.enum_values else ""
                if len(f.enum_values) > 5:
                    enum_str += "..."
                click.echo(f"{f.position:<6} {f.name:<35} {f.data_type:<8} {f.length:<6} {'是' if f.required else '否':<6} {enum_str}")
        else:
            click.echo(f"未找到段: {segment_name}")
    else:
        # 显示所有段
        for seg in parser.get_all_segments():
            click.echo(f"{seg.name}: {seg.description}")


def _display_fhir_schema(parser, resource_type):
    """显示 FHIR Schema"""
    if resource_type:
        profile = parser.get_profile(resource_type)
        if profile:
            click.echo(f"\n=== {resource_type} ===")
            click.echo(f"类型: {profile.resource_type}")
            click.echo("\n元素:")
            for elem in profile.elements[:20]:
                click.echo(f"  {elem.path}: {elem.type_} (min={elem.min}, max={elem.max})")
        else:
            click.echo(f"未找到 Profile: {resource_type}")
    else:
        # 显示已加载的 Profile
        click.echo("已加载的 FHIR Profile:")
        for name in parser.profiles.keys():
            click.echo(f"  - {name}")


@cli.command()
@click.option("--input", "-i", type=click.Path(exists=True), required=True, help="输入消息文件")
@click.option("--output", "-o", type=click.Path(), help="输出分布文件")
def distribution(input, output):
    """从历史消息学习数据分布"""
    try:
        learner = DistributionLearner()

        input_path = Path(input)
        if input_path.suffix == ".json":
            # FHIR JSON
            learner.learn_from_fhir(str(input_path))
        else:
            # HL7 文本
            learner.learn_from_hl7(str(input_path))

        click.echo(f"已从 {input} 学习数据分布")

        # 保存分布
        output_path = output or "distribution.json"
        learner.save_to_file(output_path)
        click.echo(f"分布数据已保存到: {output_path}")

        # 显示统计
        stats = learner.get_statistics()
        click.echo("\n统计摘要:")
        click.echo(f"  数值字段: {stats.get('numerical', 0)}")
        click.echo(f"  枚举字段: {stats.get('categorical', 0)}")
        click.echo(f"  时间字段: {stats.get('temporal', 0)}")

    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option("--message", "-m", type=click.Path(exists=True), required=True, help="要验证的消息文件")
def validate(message):
    """验证消息是否符合 Schema"""
    try:
        message_path = Path(message)

        with open(message_path, 'r', encoding='utf-8') as f:
            message_text = f.read()

        # 确定消息类型
        if message_path.suffix == ".json":
            # FHIR JSON
            data = json.loads(message_text)
            if "resourceType" in data:
                click.echo("验证 FHIR 资源...")
                fhir_parser = FHIRSchemaParser()
                generator = FHIRMockGenerator(fhir_parser)
                result = generator.validate_resource(data)
            else:
                click.echo("无效的 FHIR JSON", err=True)
                sys.exit(1)
        else:
            # HL7 文本
            click.echo("验证 HL7 消息...")
            parser = HL7SchemaParser()
            segments = HL7SchemaParser.parse_hl7_message(message_text)
            result = parser.validate_message(segments)

        # 显示结果
        if result.get('valid', False):
            click.echo(click.style("✓ 消息验证通过", fg="green"))
        else:
            click.echo(click.style("✗ 消息验证失败", fg="red"))

        if result.get('errors'):
            click.echo("\n错误:")
            for err in result['errors']:
                click.echo(f"  - {err}")

        if result.get('warnings'):
            click.echo("\n警告:")
            for warn in result['warnings']:
                click.echo(f"  - {warn}")

    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option("--config", "-C", type=click.Path(exists=True), help="配置文件路径")
def info(config):
    """显示配置信息"""
    if config:
        loader = ConfigLoader()
        cfg = loader.load_from_file(config)
        click.echo(f"配置文件: {config}")
        click.echo(json.dumps(cfg, indent=2, ensure_ascii=False))
    else:
        click.echo("HL7/FHIR Mock Data Generator")
        click.echo(f"版本: 0.1.0")
        click.echo(f"Python: {sys.version}")


if __name__ == "__main__":
    cli()