"""
允许通过 python -m src.python.cli 运行 CLI（从 src/python 目录执行）
"""

import sys
from pathlib import Path

# 添加 src/python 目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from cli import cli

if __name__ == "__main__":
    cli()