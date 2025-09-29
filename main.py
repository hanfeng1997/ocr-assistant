#!/usr/bin/env python3
"""
OCR Assistant 主程序入口
本地化PDF文档OCR转换工具
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.ui.cli import cli

def main():
    """主程序入口"""
    try:
        # 确保必要的目录存在
        for directory in ['temp', 'output', 'logs']:
            Path(directory).mkdir(exist_ok=True)

        # 启动命令行界面
        cli()

    except KeyboardInterrupt:
        print("\n程序被用户中断")
        sys.exit(0)
    except Exception as e:
        print(f"程序执行出错: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()