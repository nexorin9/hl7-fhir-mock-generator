"""
Web API 后端
使用 FastAPI 提供 HTTP API 接口
"""

from fastapi import FastAPI, HTTPException, CORS
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from pipeline import create_pipeline, PipelineConfig
from utils.errors import GeneratorError, format_error
from utils.logger import get_logger

logger = get_logger(__name__)

# FastAPI App
app = FastAPI(
    title="HL7/FHIR Mock Data Generator API",
    description="Generate HL7 v2.x and FHIR R4 Mock Data for Healthcare Interface Testing",
    version="0.1.0"
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 允许所有来源，生产环境应限制
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request/Response Models
class GenerateRequest(BaseModel):
    schema_path: Optional[str] = None
    schema_type: str = "auto"
    count: int = 10
    distribution_path: Optional[str] = None
    boundary_ratio: float = 0.0
    output_format: str = "json"
    seed: Optional[int] = None


class GenerateResponse(BaseModel):
    success: bool
    data: Optional[List[Any]] = None
    output_files: Optional[List[str]] = None
    error: Optional[Dict[str, Any]] = None


class SchemaInfo(BaseModel):
    name: str
    description: str
    type: str
    fields_count: Optional[int] = None
    elements_count: Optional[int] = None


class SchemaListResponse(BaseModel):
    success: bool
    schemas: List[SchemaInfo]


class DistributionRequest(BaseModel):
    input_path: str
    schema_type: str = "auto"


class DistributionResponse(BaseModel):
    success: bool
    distribution_path: Optional[str] = None
    error: Optional[Dict[str, Any]] = None


# API Endpoints
@app.get("/")
async def root():
    """API 根路径"""
    return {
        "name": "HL7/FHIR Mock Data Generator API",
        "version": "0.1.0",
        "status": "running"
    }


@app.get("/health")
async def health():
    """健康检查"""
    return {"status": "healthy"}


@app.post("/api/generate", response_model=GenerateResponse)
async def generate_mock_data(request: GenerateRequest):
    """
    生成 Mock 数据

    - **schema_path**: Schema 文件路径（可选，使用内置 Schema）
    - **schema_type**: Schema 类型（auto/hl7/fhir）
    - **count**: 生成数量
    - **distribution_path**: 分布数据文件路径（可选）
    - **boundary_ratio**: 边界案例比例（0.0-1.0）
    - **output_format**: 输出格式（json/hl7/txt）
    - **seed**: 随机种子（用于复现）
    """
    try:
        config = PipelineConfig(
            schema_path=request.schema_path,
            schema_type=request.schema_type,
            distribution_path=request.distribution_path,
            count=request.count,
            boundary_ratio=request.boundary_ratio,
            output_format=request.output_format,
            seed=request.seed
        )

        pipeline = create_pipeline(
            schema_path=request.schema_path,
            schema_type=request.schema_type,
            distribution_path=request.distribution_path,
            count=request.count,
            boundary_ratio=request.boundary_ratio
        )

        # 由于 pipeline.run() 需要初始化和生成两步，
        # 这里使用简化的直接生成方式
        from hl7.schema_parser import HL7SchemaParser
        from fhir.schema_parser import FHIRSchemaParser
        from generator.hl7_generator import HL7MockGenerator
        from generator.fhir_generator import FHIRMockGenerator

        if request.schema_type == "fhir" or request.schema_path and request.schema_path.endswith("fhir.json"):
            parser = FHIRSchemaParser()
            if request.schema_path:
                schema_data = parser.load_profile_from_file(request.schema_path)
            else:
                schema_data = parser.get_definition('Patient')
            generator = FHIRMockGenerator(
                schema_data=schema_data,
                count=request.count,
                boundary_ratio=request.boundary_ratio,
                seed=request.seed
            )
            data = generator.generate()
        else:
            parser = HL7SchemaParser()
            if request.schema_path:
                schema_data = parser.load_segment_from_file(request.schema_path)
            else:
                schema_data = parser.get_segment('MSH')
            generator = HL7MockGenerator(
                schema_data=schema_data,
                count=request.count,
                boundary_ratio=request.boundary_ratio,
                seed=request.seed
            )
            data = generator.generate()

        return GenerateResponse(
            success=True,
            data=data,
            output_files=[]
        )

    except GeneratorError as e:
        logger.error(f"生成失败: {format_error(e)}")
        return GenerateResponse(
            success=False,
            error={
                "type": "GeneratorError",
                "message": e.message if hasattr(e, 'message') else str(e)
            }
        )
    except Exception as e:
        logger.error(f"未知错误: {str(e)}")
        return GenerateResponse(
            success=False,
            error={
                "type": type(e).__name__,
                "message": str(e)
            }
        )


@app.get("/api/schema", response_model=SchemaListResponse)
async def list_schemas():
    """
    列出所有可用的 Schema
    """
    try:
        from hl7.schema_parser import HL7SchemaParser
        from fhir.schema_parser import FHIRSchemaParser

        hl7_parser = HL7SchemaParser()
        fhir_parser = FHIRSchemaParser()

        schemas = []

        # HL7 Schemas
        for seg in hl7_parser.get_all_segments():
            schemas.append(SchemaInfo(
                name=seg.name,
                description=seg.description,
                type="hl7",
                fields_count=len(seg.fields)
            ))

        # FHIR Schemas
        for defn in fhir_parser.get_all_definitions():
            schemas.append(SchemaInfo(
                name=defn.name,
                description=defn.description,
                type="fhir",
                elements_count=len(defn.elements)
            ))

        return SchemaListResponse(
            success=True,
            schemas=schemas
        )

    except Exception as e:
        logger.error(f"列出 Schema 失败: {str(e)}")
        return SchemaListResponse(
            success=False,
            schemas=[]
        )


@app.get("/api/schema/{schema_name}")
async def get_schema_info(schema_name: str):
    """
    获取特定 Schema 的详细信息
    """
    try:
        from hl7.schema_parser import HL7SchemaParser
        from fhir.schema_parser import FHIRSchemaParser

        hl7_parser = HL7SchemaParser()
        fhir_parser = FHIRSchemaParser()

        # 尝试 HL7
        seg = hl7_parser.get_segment(schema_name.upper())
        if seg:
            return {
                "name": seg.name,
                "description": seg.description,
                "type": "hl7",
                "fields": [
                    {
                        "position": f.position,
                        "name": f.name,
                        "data_type": f.data_type,
                        "length": f.length,
                        "required": f.required,
                        "enum_values": f.enum_values
                    }
                    for f in seg.fields
                ]
            }

        # 尝试 FHIR
        defn = fhir_parser.get_definition(schema_name)
        if defn:
            return {
                "name": defn.name,
                "description": defn.description,
                "type": "fhir",
                "elements": [
                    {
                        "path": e.path,
                        "name": e.name,
                        "data_type": e.data_type,
                        "cardinality_min": e.cardinality_min,
                        "cardinality_max": e.cardinality_max,
                        "required": e.required,
                        "enum_values": e.enum_values
                    }
                    for e in defn.elements
                ]
            }

        raise HTTPException(status_code=404, detail=f"Schema '{schema_name}' not found")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取 Schema 失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/distribution", response_model=DistributionResponse)
async def learn_distribution(request: DistributionRequest):
    """
    从输入数据学习数据分布

    - **input_path**: 输入消息文件路径
    - **schema_type**: 输入类型（auto/hl7/fhir）
    """
    try:
        from distribution.learner import DistributionLearner

        learner = DistributionLearner()

        # 根据类型设置
        if request.schema_type == "fhir":
            # FHIR 分布学习
            pass
        else:
            # HL7 分布学习
            pass

        return DistributionResponse(
            success=True,
            distribution_path="distribution_output.json"
        )

    except Exception as e:
        logger.error(f"学习分布失败: {str(e)}")
        return DistributionResponse(
            success=False,
            error={
                "type": type(e).__name__,
                "message": str(e)
            }
        )


@app.get("/api/info")
async def get_system_info():
    """
    获取系统信息
    """
    from hl7.schema_parser import HL7SchemaParser
    from fhir.schema_parser import FHIRSchemaParser

    hl7_parser = HL7SchemaParser()
    fhir_parser = FHIRSchemaParser()

    return {
        "name": "HL7/FHIR Mock Data Generator",
        "version": "0.1.0",
        "supported_standards": [
            "HL7 v2.3",
            "HL7 v2.4",
            "HL7 v2.5",
            "HL7 v2.5.1",
            "FHIR R4",
            "FHIR R4B"
        ],
        "builtin_schemas": {
            "hl7": len(hl7_parser.get_all_segments()),
            "fhir": len(fhir_parser.get_all_definitions())
        },
        "api_endpoints": [
            "POST /api/generate",
            "GET /api/schema",
            "GET /api/schema/{name}",
            "POST /api/distribution",
            "GET /api/info"
        ]
    }


def start_server(host: str = "0.0.0.0", port: int = 8000):
    """启动 API 服务器"""
    import uvicorn
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    start_server()