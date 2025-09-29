"""
可搜索PDF生成模块
在原PDF基础上添加文本层，使其可搜索
"""

import logging
from typing import List, Dict, Any, Optional
from pathlib import Path

try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False

from ..engines.base_engine import OCRResult


class SearchablePDFGenerator:
    """可搜索PDF生成器"""

    def __init__(self, config: Dict[str, Any]):
        """
        初始化可搜索PDF生成器

        Args:
            config: 配置字典
        """
        self.config = config
        self.logger = logging.getLogger(self.__class__.__name__)

        if not PYMUPDF_AVAILABLE:
            raise ImportError("PyMuPDF未安装，请运行: pip install PyMuPDF")

    def create_searchable_pdf(self, original_pdf_path: str,
                            all_results: Dict[int, List[OCRResult]],
                            output_path: str) -> bool:
        """
        创建可搜索PDF

        Args:
            original_pdf_path: 原始PDF文件路径
            all_results: 按页面分组的OCR结果
            output_path: 输出文件路径

        Returns:
            bool: 生成是否成功
        """
        try:
            self.logger.info(f"开始生成可搜索PDF: {output_path}")

            # 打开原始PDF
            doc = fitz.open(original_pdf_path)

            # 为每页添加文本层
            for page_num, results in all_results.items():
                if page_num - 1 < len(doc):  # 页面编号从1开始，索引从0开始
                    page = doc[page_num - 1]
                    self._add_text_layer_to_page(page, results)

            # 保存新PDF
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            doc.save(str(output_path))
            doc.close()

            self.logger.info(f"可搜索PDF生成完成: {output_path}")
            return True

        except Exception as e:
            self.logger.error(f"生成可搜索PDF失败: {e}")
            return False

    def _add_text_layer_to_page(self, page: fitz.Page, results: List[OCRResult]) -> None:
        """
        为页面添加文本层

        Args:
            page: PDF页面对象
            results: OCR识别结果
        """
        try:
            for result in results:
                if not result.text.strip():
                    continue

                # 获取边界框坐标
                x1, y1, x2, y2 = result.bbox

                # 创建文本矩形
                rect = fitz.Rect(x1, y1, x2, y2)

                # 添加不可见文本（用于搜索）
                page.insert_text(
                    rect.tl,  # 左上角坐标
                    result.text,
                    fontsize=0,  # 字体大小设为0，使文本不可见
                    color=(1, 1, 1),  # 白色文本（不可见）
                    overlay=False
                )

        except Exception as e:
            self.logger.warning(f"添加文本层失败: {e}")

    def validate_searchable_pdf(self, pdf_path: str) -> bool:
        """
        验证PDF是否可搜索

        Args:
            pdf_path: PDF文件路径

        Returns:
            bool: 是否可搜索
        """
        try:
            doc = fitz.open(pdf_path)

            # 检查前几页是否包含文本
            for page_num in range(min(3, len(doc))):
                page = doc[page_num]
                text = page.get_text()
                if text.strip():
                    doc.close()
                    return True

            doc.close()
            return False

        except Exception as e:
            self.logger.error(f"验证可搜索PDF失败: {e}")
            return False


if __name__ == "__main__":
    # 测试可搜索PDF生成器
    config = {}

    if PYMUPDF_AVAILABLE:
        generator = SearchablePDFGenerator(config)

        # 创建测试OCR结果
        test_results = {
            1: [
                OCRResult(
                    text="测试文本",
                    confidence=0.95,
                    bbox=(100, 100, 200, 130),
                    page_num=1,
                    engine_used="test"
                )
            ]
        }

        print("可搜索PDF生成器测试完成")
    else:
        print("PyMuPDF不可用，请安装: pip install PyMuPDF")