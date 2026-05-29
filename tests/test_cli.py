"""
CLI Tests
"""

import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / 'src' / 'python'))

from click.testing import CliRunner
from cli import cli


class TestCLI:
    """CLI 测试"""

    def setup_method(self):
        """设置测试"""
        self.runner = CliRunner()

    def test_cli_help(self):
        """测试 CLI 帮助信息"""
        result = self.runner.invoke(cli, ['--help'])
        assert result.exit_code == 0
        assert 'Generate' in result.output or 'Usage' in result.output

    def test_cli_info(self):
        """测试 info 子命令"""
        result = self.runner.invoke(cli, ['info'])
        assert result.exit_code == 0

    def test_cli_schema_list(self):
        """测试 schema 子命令列表"""
        result = self.runner.invoke(cli, ['schema'])
        assert result.exit_code == 0

    def test_cli_generate_missing_schema(self):
        """测试 generate 子命令（缺少 schema 参数）"""
        result = self.runner.invoke(cli, ['generate', '--count', '5'])
        # 应该给出错误或显示帮助
        assert result.exit_code in [0, 1]


if __name__ == '__main__':
    pytest.main([__file__, '-v'])