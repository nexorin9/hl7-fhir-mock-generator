#!/bin/bash
# API 服务器启动脚本

cd "$(dirname "$0")/.."

# 使用 Python 启动 API 服务
python -m uvicorn src.python.api:app --host 0.0.0.0 --port 8000 --reload

# 或者直接运行
# python src/python/api.py