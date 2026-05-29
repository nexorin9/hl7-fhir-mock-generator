"""
自定义异常类
"""

from typing import Optional, Any, List


class GeneratorError(Exception):
    """生成器基础异常"""
    def __init__(self, message: str, details: Optional[Any] = None):
        super().__init__(message)
        self.message = message
        self.details = details


class SchemaError(GeneratorError):
    """Schema 解析或验证错误"""
    pass


class ValidationError(GeneratorError):
    """数据验证错误"""
    def __init__(self, message: str, errors: Optional[List[str]] = None):
        super().__init__(message)
        self.errors = errors or []


class ConfigError(GeneratorError):
    """配置错误"""
    pass


class GenerationError(GeneratorError):
    """数据生成错误"""
    pass


class TemplateError(GeneratorError):
    """模板解析或渲染错误"""
    pass


class DistributionError(GeneratorError):
    """数据分布学习错误"""
    pass


class ReferenceError(GeneratorError):
    """引用解析错误"""
    pass


def format_error(exc: Exception, include_traceback: bool = False) -> str:
    """友好格式化错误信息"""
    lines = [f"错误: {exc.message if hasattr(exc, 'message') else str(exc)}"]

    if hasattr(exc, 'details') and exc.details:
        lines.append(f"详情: {exc.details}")

    if hasattr(exc, 'errors') and exc.errors:
        lines.append("具体错误:")
        for err in exc.errors:
            lines.append(f"  - {err}")

    if include_traceback:
        import traceback
        lines.append("\n堆栈跟踪:")
        lines.append(traceback.format_exc())

    return "\n".join(lines)


def to_json_error_response(exc: Exception) -> dict:
    """转换为 JSON 错误响应（用于 Web 模式）"""
    response = {
        "success": False,
        "error": {
            "type": exc.__class__.__name__,
            "message": exc.message if hasattr(exc, 'message') else str(exc)
        }
    }

    if hasattr(exc, 'details') and exc.details:
        response["error"]["details"] = str(exc.details)

    if hasattr(exc, 'errors') and exc.errors:
        response["error"]["errors"] = exc.errors

    return response