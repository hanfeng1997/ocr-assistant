#!/usr/bin/env python3
"""
OCR Assistant 基础功能测试
测试核心模块是否正常工作
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_config_manager():
    """测试配置管理器"""
    print("测试配置管理器...")
    try:
        from src.utils.config_manager import ConfigManager

        config = ConfigManager()
        print(f"✓ 配置管理器初始化成功")
        print(f"  默认OCR引擎: {config.get('ocr.default_engine')}")
        print(f"  可用引擎: {config.get_available_engines()}")

        errors = config.validate_config()
        if errors:
            print(f"  配置验证错误: {errors}")
        else:
            print(f"  ✓ 配置验证通过")
        return True
    except Exception as e:
        print(f"✗ 配置管理器测试失败: {e}")
        return False

def test_ocr_engines():
    """测试OCR引擎"""
    print("\n测试OCR引擎...")

    try:
        from src.engines.base_engine import DummyEngine

        # 测试虚拟引擎
        config = {'denoise': True, 'min_confidence': 0.5}
        with DummyEngine(config) as engine:
            import numpy as np
            test_image = np.ones((200, 400, 3), dtype=np.uint8) * 255

            results = engine.recognize(test_image)
            print(f"✓ 虚拟引擎测试成功，识别到 {len(results)} 个结果")

            for result in results:
                print(f"  文本: '{result.text}', 置信度: {result.confidence}")

        return True
    except Exception as e:
        print(f"✗ OCR引擎测试失败: {e}")
        return False

def test_pdf_processor():
    """测试PDF处理器"""
    print("\n测试PDF处理器...")

    try:
        from src.core.pdf_processor import PDFProcessor, PYMUPDF_AVAILABLE, PDF2IMAGE_AVAILABLE

        print(f"  PyMuPDF 可用: {PYMUPDF_AVAILABLE}")
        print(f"  pdf2image 可用: {PDF2IMAGE_AVAILABLE}")

        if PYMUPDF_AVAILABLE or PDF2IMAGE_AVAILABLE:
            config = {
                'temp_dir': './temp',
                'dpi': 300,
                'auto_rotate': True,
                'denoise': True,
                'contrast_enhance': True
            }

            processor = PDFProcessor(config)
            print("✓ PDF处理器初始化成功")
            return True
        else:
            print("⚠ PDF处理库不可用，需要安装 PyMuPDF 或 pdf2image")
            return False

    except Exception as e:
        print(f"✗ PDF处理器测试失败: {e}")
        return False

def test_word_generator():
    """测试Word生成器"""
    print("\n测试Word生成器...")

    try:
        from src.core.word_generator import WordGenerator, PYTHON_DOCX_AVAILABLE

        print(f"  python-docx 可用: {PYTHON_DOCX_AVAILABLE}")

        if PYTHON_DOCX_AVAILABLE:
            config = {'preserve_layout': True, 'add_title': True}
            generator = WordGenerator(config)
            print("✓ Word生成器初始化成功")
            return True
        else:
            print("⚠ python-docx 不可用，需要安装 python-docx")
            return False

    except Exception as e:
        print(f"✗ Word生成器测试失败: {e}")
        return False

def test_project_structure():
    """测试项目结构"""
    print("\n测试项目结构...")

    required_files = [
        'main.py',
        'config.yaml',
        'requirements.txt',
        'README.md',
        'src/core/controller.py',
        'src/engines/base_engine.py',
        'src/utils/config_manager.py',
        'src/ui/cli.py'
    ]

    missing_files = []
    for file_path in required_files:
        if not Path(file_path).exists():
            missing_files.append(file_path)

    if missing_files:
        print(f"✗ 缺少文件: {missing_files}")
        return False
    else:
        print("✓ 项目结构完整")
        return True

def main():
    """主测试函数"""
    print("=" * 50)
    print("OCR Assistant 基础功能测试")
    print("=" * 50)

    tests = [
        test_project_structure,
        test_config_manager,
        test_ocr_engines,
        test_pdf_processor,
        test_word_generator,
    ]

    passed = 0
    total = len(tests)

    for test in tests:
        if test():
            passed += 1

    print("\n" + "=" * 50)
    print(f"测试结果: {passed}/{total} 通过")

    if passed == total:
        print("✓ 所有基础功能测试通过！")
        print("\n下一步:")
        print("1. 安装依赖: pip install -r requirements.txt")
        print("2. 运行程序: python main.py --help")
        print("3. 测试转换: python main.py convert <PDF文件>")
    else:
        print("⚠ 部分测试未通过，请检查依赖安装")

    print("=" * 50)

if __name__ == '__main__':
    main()