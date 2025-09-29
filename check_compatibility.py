#!/usr/bin/env python3
"""
Python版本兼容性检查脚本
检查当前Python环境是否支持OCR Assistant
"""

import sys
import platform

def check_python_version():
    """检查Python版本"""
    version = sys.version_info
    version_str = f"{version.major}.{version.minor}.{version.micro}"

    print(f"当前Python版本: {version_str}")
    print(f"系统平台: {platform.system()} {platform.release()}")

    # 检查最低版本要求
    if version < (3, 8):
        print("❌ Python版本过低！")
        print("最低要求: Python 3.8")
        print("推荐版本: Python 3.9-3.11")
        return False
    elif version < (3, 9):
        print("⚠️  Python版本可用，但建议升级")
        print("推荐版本: Python 3.9-3.11")
        return True
    elif version >= (3, 12):
        print("⚠️  Python版本较新，某些依赖可能需要更新")
        return True
    else:
        print("✅ Python版本兼容！")
        return True

def check_required_modules():
    """检查必需的内置模块"""
    required_modules = [
        'dataclasses',
        'pathlib',
        'typing',
        'logging',
        'abc',
        're',
        'os',
        'sys'
    ]

    print("\n检查内置模块:")
    all_available = True

    for module in required_modules:
        try:
            __import__(module)
            print(f"✅ {module}")
        except ImportError:
            print(f"❌ {module}")
            all_available = False

    return all_available

def check_optional_dependencies():
    """检查可选依赖的可用性"""
    optional_deps = {
        'numpy': 'numpy',
        'cv2': 'opencv-python',
        'PIL': 'Pillow',
        'yaml': 'PyYAML',
        'click': 'click',
        'fitz': 'PyMuPDF',
        'pdf2image': 'pdf2image',
        'docx': 'python-docx'
    }

    print("\n检查外部依赖:")
    available_deps = []

    for import_name, package_name in optional_deps.items():
        try:
            __import__(import_name)
            print(f"✅ {package_name}")
            available_deps.append(package_name)
        except ImportError:
            print(f"⚠️  {package_name} - 未安装")

    return available_deps

def check_ocr_engines():
    """检查OCR引擎可用性"""
    ocr_engines = {
        'paddleocr': 'PaddleOCR',
        'pytesseract': 'Tesseract',
        'easyocr': 'EasyOCR'
    }

    print("\n检查OCR引擎:")
    available_engines = []

    for import_name, engine_name in ocr_engines.items():
        try:
            if import_name == 'pytesseract':
                import pytesseract
                # 额外检查tesseract系统依赖
                try:
                    pytesseract.get_tesseract_version()
                    print(f"✅ {engine_name}")
                    available_engines.append(engine_name)
                except:
                    print(f"⚠️  {engine_name} - Python包已安装，但系统依赖缺失")
            else:
                __import__(import_name)
                print(f"✅ {engine_name}")
                available_engines.append(engine_name)
        except ImportError:
            print(f"⚠️  {engine_name} - 未安装")

    return available_engines

def main():
    """主检查函数"""
    print("=" * 60)
    print("OCR Assistant Python环境兼容性检查")
    print("=" * 60)

    # 检查Python版本
    version_ok = check_python_version()

    # 检查内置模块
    modules_ok = check_required_modules()

    # 检查外部依赖
    available_deps = check_optional_dependencies()

    # 检查OCR引擎
    available_engines = check_ocr_engines()

    # 总结
    print("\n" + "=" * 60)
    print("兼容性检查结果:")
    print("=" * 60)

    if version_ok and modules_ok:
        print("✅ Python环境兼容")
    else:
        print("❌ Python环境不兼容")

    print(f"📦 可用依赖包: {len(available_deps)}/8")
    print(f"🔧 可用OCR引擎: {len(available_engines)}/3")

    if len(available_engines) == 0:
        print("\n⚠️  警告：没有可用的OCR引擎")
        print("请安装至少一个OCR引擎:")
        print("  pip install paddleocr  # 推荐")
        print("  pip install pytesseract")
        print("  pip install easyocr")

    if len(available_deps) < 6:
        print(f"\n💡 建议安装缺失的依赖:")
        print("  pip install -r requirements.txt")

    print("\n🚀 如果所有检查通过，可以运行:")
    print("  python main.py --help")

if __name__ == '__main__':
    main()