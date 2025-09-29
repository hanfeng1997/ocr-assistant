"""
Word文档生成模块
负责将OCR识别结果转换为Word文档
"""

import logging
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
import re

try:
    from docx import Document
    from docx.shared import Inches, Pt, RGBColor
    from docx.enum.style import WD_STYLE_TYPE
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.shared import OxmlElement, qn
    PYTHON_DOCX_AVAILABLE = True
except ImportError:
    PYTHON_DOCX_AVAILABLE = False

from ..engines.base_engine import OCRResult, TextBlock, LayoutInfo


class WordGenerator:
    """Word文档生成器"""

    def __init__(self, config: Dict[str, Any]):
        """
        初始化Word生成器

        Args:
            config: 配置字典
        """
        self.config = config
        self.logger = logging.getLogger(self.__class__.__name__)

        if not PYTHON_DOCX_AVAILABLE:
            raise ImportError("python-docx未安装，请运行: pip install python-docx")

        self.doc = None
        self._init_document()

    def _init_document(self) -> None:
        """初始化文档"""
        self.doc = Document()

        # 设置文档样式
        self._setup_styles()

        # 设置页面边距
        self._setup_page_margins()

    def _setup_styles(self) -> None:
        """设置文档样式"""
        try:
            styles = self.doc.styles

            # 创建标题样式
            if 'OCR Title' not in [style.name for style in styles]:
                title_style = styles.add_style('OCR Title', WD_STYLE_TYPE.PARAGRAPH)
                title_font = title_style.font
                title_font.name = 'Arial'
                title_font.size = Pt(16)
                title_font.bold = True
                title_font.color.rgb = RGBColor(0, 0, 0)

            # 创建正文样式
            if 'OCR Body' not in [style.name for style in styles]:
                body_style = styles.add_style('OCR Body', WD_STYLE_TYPE.PARAGRAPH)
                body_font = body_style.font
                body_font.name = 'Arial'
                body_font.size = Pt(12)
                body_font.color.rgb = RGBColor(0, 0, 0)

            # 创建表格样式
            if 'OCR Table' not in [style.name for style in styles]:
                table_style = styles.add_style('OCR Table', WD_STYLE_TYPE.PARAGRAPH)
                table_font = table_style.font
                table_font.name = 'Arial'
                table_font.size = Pt(10)
                table_font.color.rgb = RGBColor(0, 0, 0)

        except Exception as e:
            self.logger.warning(f"设置文档样式失败: {e}")

    def _setup_page_margins(self) -> None:
        """设置页面边距"""
        try:
            sections = self.doc.sections
            for section in sections:
                section.top_margin = Inches(1)
                section.bottom_margin = Inches(1)
                section.left_margin = Inches(1)
                section.right_margin = Inches(1)

        except Exception as e:
            self.logger.warning(f"设置页面边距失败: {e}")

    def create_document_from_results(self, all_results: Dict[int, List[OCRResult]]) -> None:
        """
        从OCR结果创建文档

        Args:
            all_results: 按页面分组的OCR结果 {page_num: [OCRResult, ...]}
        """
        self.logger.info(f"开始生成Word文档，共 {len(all_results)} 页")

        # 添加文档标题
        if self.config.get('add_title', True):
            title = self.doc.add_paragraph('OCR识别结果', style='OCR Title')
            title.alignment = WD_ALIGN_PARAGRAPH.CENTER

        # 按页面处理
        for page_num in sorted(all_results.keys()):
            results = all_results[page_num]

            if not results:
                continue

            # 添加页面标题
            if len(all_results) > 1:  # 多页文档才添加页面标题
                page_title = self.doc.add_paragraph(f'第 {page_num} 页', style='OCR Title')
                page_title.alignment = WD_ALIGN_PARAGRAPH.LEFT

            # 处理该页面的识别结果
            self._process_page_results(results, page_num)

            # 页面之间添加分页符（除了最后一页）
            if page_num < max(all_results.keys()):
                self.doc.add_page_break()

        self.logger.info("Word文档生成完成")

    def _process_page_results(self, results: List[OCRResult], page_num: int) -> None:
        """
        处理单页的OCR结果

        Args:
            results: OCR识别结果列表
            page_num: 页面编号
        """
        if not results:
            return

        # 如果启用了布局保持，尝试保持原始布局
        if self.config.get('preserve_layout', True):
            self._add_results_with_layout(results)
        else:
            self._add_results_sequentially(results)

    def _add_results_with_layout(self, results: List[OCRResult]) -> None:
        """
        按布局添加结果（尝试保持原始排版）

        Args:
            results: OCR识别结果列表
        """
        try:
            # 按Y坐标排序（从上到下）
            sorted_results = sorted(results, key=lambda r: r.bbox[1])

            # 检测行和列
            lines = self._group_results_into_lines(sorted_results)

            for line in lines:
                if len(line) == 1:
                    # 单个文本块，直接添加为段落
                    self._add_text_paragraph(line[0].text)
                else:
                    # 多个文本块在同一行，可能是表格或多列文本
                    self._add_multi_column_text(line)

        except Exception as e:
            self.logger.warning(f"按布局添加文本失败，使用顺序添加: {e}")
            self._add_results_sequentially(results)

    def _group_results_into_lines(self, results: List[OCRResult]) -> List[List[OCRResult]]:
        """
        将结果按行分组

        Args:
            results: 排序后的OCR结果

        Returns:
            List[List[OCRResult]]: 按行分组的结果
        """
        if not results:
            return []

        lines = []
        current_line = [results[0]]
        line_threshold = 20  # 行间距阈值

        for i in range(1, len(results)):
            current_result = results[i]
            prev_result = results[i-1]

            # 检查是否在同一行（Y坐标差值小于阈值）
            y_diff = abs(current_result.bbox[1] - prev_result.bbox[1])

            if y_diff <= line_threshold:
                # 同一行，按X坐标排序插入
                self._insert_in_line(current_line, current_result)
            else:
                # 新行
                lines.append(current_line)
                current_line = [current_result]

        # 添加最后一行
        if current_line:
            lines.append(current_line)

        return lines

    def _insert_in_line(self, line: List[OCRResult], result: OCRResult) -> None:
        """
        将结果按X坐标插入到行中的正确位置

        Args:
            line: 当前行的结果列表
            result: 要插入的结果
        """
        inserted = False
        for i, existing in enumerate(line):
            if result.bbox[0] < existing.bbox[0]:  # X坐标比较
                line.insert(i, result)
                inserted = True
                break

        if not inserted:
            line.append(result)

    def _add_multi_column_text(self, line_results: List[OCRResult]) -> None:
        """
        添加多列文本（可能是表格）

        Args:
            line_results: 同一行的多个结果
        """
        try:
            # 如果文本块数量较少且间距较大，可能是表格
            if len(line_results) <= 5 and self._looks_like_table_row(line_results):
                self._add_table_row(line_results)
            else:
                # 否则作为普通多列文本处理
                combined_text = "  ".join(result.text.strip() for result in line_results)
                self._add_text_paragraph(combined_text)

        except Exception as e:
            self.logger.warning(f"添加多列文本失败: {e}")
            # 备用方案：简单连接
            combined_text = " ".join(result.text.strip() for result in line_results)
            self._add_text_paragraph(combined_text)

    def _looks_like_table_row(self, line_results: List[OCRResult]) -> bool:
        """
        判断是否看起来像表格行

        Args:
            line_results: 同一行的结果

        Returns:
            bool: 是否像表格行
        """
        if len(line_results) < 2:
            return False

        # 检查列间距是否相对均匀
        gaps = []
        for i in range(len(line_results) - 1):
            gap = line_results[i+1].bbox[0] - line_results[i].bbox[2]
            gaps.append(gap)

        if not gaps:
            return False

        # 如果最小间距大于50像素，可能是表格
        min_gap = min(gaps)
        return min_gap > 50

    def _add_table_row(self, line_results: List[OCRResult]) -> None:
        """
        添加表格行

        Args:
            line_results: 表格行的结果
        """
        try:
            # 简单实现：创建单行表格
            table = self.doc.add_table(rows=1, cols=len(line_results))
            table.style = 'Table Grid'

            for i, result in enumerate(line_results):
                cell = table.cell(0, i)
                cell.text = result.text.strip()

                # 设置单元格字体
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.font.size = Pt(10)

        except Exception as e:
            self.logger.warning(f"添加表格行失败: {e}")
            # 备用方案
            combined_text = " | ".join(result.text.strip() for result in line_results)
            self._add_text_paragraph(combined_text)

    def _add_results_sequentially(self, results: List[OCRResult]) -> None:
        """
        顺序添加结果（忽略布局）

        Args:
            results: OCR识别结果列表
        """
        # 按阅读顺序排序（从上到下，从左到右）
        sorted_results = sorted(results, key=lambda r: (r.bbox[1], r.bbox[0]))

        for result in sorted_results:
            text = result.text.strip()
            if text:
                self._add_text_paragraph(text)

    def _add_text_paragraph(self, text: str, style: str = 'OCR Body') -> None:
        """
        添加文本段落

        Args:
            text: 文本内容
            style: 段落样式
        """
        if not text.strip():
            return

        try:
            # 清理文本
            cleaned_text = self._clean_text(text)

            if cleaned_text:
                paragraph = self.doc.add_paragraph(cleaned_text, style=style)

                # 根据文本特征判断是否为标题
                if self._is_title_text(cleaned_text):
                    paragraph.style = 'OCR Title'
                    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

        except Exception as e:
            self.logger.warning(f"添加段落失败: {e}")

    def _clean_text(self, text: str) -> str:
        """
        清理文本

        Args:
            text: 原始文本

        Returns:
            str: 清理后的文本
        """
        if not text:
            return ""

        # 移除多余的空白字符
        cleaned = re.sub(r'\s+', ' ', text.strip())

        # 移除特殊字符（可配置）
        if self.config.get('remove_special_chars', False):
            cleaned = re.sub(r'[^\w\s\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]', '', cleaned)

        return cleaned

    def _is_title_text(self, text: str) -> bool:
        """
        判断文本是否为标题

        Args:
            text: 文本内容

        Returns:
            bool: 是否为标题
        """
        # 简单的标题判断规则
        if len(text) > 100:  # 太长不是标题
            return False

        # 检查是否包含标题关键词
        title_keywords = ['第', '章', '节', '部分', '标题', 'Chapter', 'Section', 'Title']
        if any(keyword in text for keyword in title_keywords):
            return True

        # 检查是否全大写（英文）
        if text.isupper() and len(text) > 2:
            return True

        # 检查是否居中（通过前后空格判断）
        if text.strip() != text and text.strip():
            leading_spaces = len(text) - len(text.lstrip())
            trailing_spaces = len(text) - len(text.rstrip())
            if leading_spaces > 5 and trailing_spaces > 5:
                return True

        return False

    def add_metadata(self, metadata: Dict[str, Any]) -> None:
        """
        添加文档元数据

        Args:
            metadata: 元数据字典
        """
        try:
            core_props = self.doc.core_properties

            if 'title' in metadata:
                core_props.title = str(metadata['title'])

            if 'author' in metadata:
                core_props.author = str(metadata['author'])

            if 'subject' in metadata:
                core_props.subject = str(metadata['subject'])

            if 'comments' in metadata:
                core_props.comments = str(metadata['comments'])

            # 默认元数据
            core_props.author = core_props.author or "OCR Assistant"
            core_props.comments = core_props.comments or "由OCR Assistant生成"

        except Exception as e:
            self.logger.warning(f"添加元数据失败: {e}")

    def add_header_footer(self, header_text: str = None, footer_text: str = None) -> None:
        """
        添加页眉页脚

        Args:
            header_text: 页眉文本
            footer_text: 页脚文本
        """
        try:
            section = self.doc.sections[0]

            # 添加页眉
            if header_text:
                header = section.header
                header_para = header.paragraphs[0]
                header_para.text = header_text
                header_para.alignment = WD_ALIGN_PARAGRAPH.CENTER

            # 添加页脚
            if footer_text:
                footer = section.footer
                footer_para = footer.paragraphs[0]
                footer_para.text = footer_text
                footer_para.alignment = WD_ALIGN_PARAGRAPH.CENTER

        except Exception as e:
            self.logger.warning(f"添加页眉页脚失败: {e}")

    def save_document(self, output_path: str) -> bool:
        """
        保存文档

        Args:
            output_path: 输出文件路径

        Returns:
            bool: 保存是否成功
        """
        try:
            output_path = Path(output_path)

            # 确保输出目录存在
            output_path.parent.mkdir(parents=True, exist_ok=True)

            # 保存文档
            self.doc.save(str(output_path))

            self.logger.info(f"Word文档已保存: {output_path}")
            return True

        except Exception as e:
            self.logger.error(f"保存Word文档失败: {e}")
            return False

    def get_document_stats(self) -> Dict[str, Any]:
        """
        获取文档统计信息

        Returns:
            Dict[str, Any]: 文档统计信息
        """
        try:
            stats = {
                'paragraphs': len(self.doc.paragraphs),
                'tables': len(self.doc.tables),
                'total_text_length': 0,
                'word_count': 0
            }

            # 计算文本统计
            full_text = []
            for paragraph in self.doc.paragraphs:
                text = paragraph.text.strip()
                if text:
                    full_text.append(text)

            combined_text = ' '.join(full_text)
            stats['total_text_length'] = len(combined_text)
            stats['word_count'] = len(combined_text.split())

            return stats

        except Exception as e:
            self.logger.warning(f"获取文档统计失败: {e}")
            return {}


if __name__ == "__main__":
    # 测试Word生成器
    import numpy as np

    # 测试配置
    config = {
        'preserve_layout': True,
        'add_title': True,
        'remove_special_chars': False
    }

    # 创建测试OCR结果
    test_results = {
        1: [
            OCRResult(
                text="测试文档标题",
                confidence=0.95,
                bbox=(100, 50, 300, 80),
                page_num=1,
                engine_used="test"
            ),
            OCRResult(
                text="这是第一段文本内容，用于测试Word文档生成功能。",
                confidence=0.90,
                bbox=(50, 120, 400, 150),
                page_num=1,
                engine_used="test"
            ),
            OCRResult(
                text="这是第二段文本内容。",
                confidence=0.88,
                bbox=(50, 180, 400, 210),
                page_num=1,
                engine_used="test"
            ),
            OCRResult(
                text="表格数据1",
                confidence=0.92,
                bbox=(50, 250, 150, 280),
                page_num=1,
                engine_used="test"
            ),
            OCRResult(
                text="表格数据2",
                confidence=0.91,
                bbox=(200, 250, 300, 280),
                page_num=1,
                engine_used="test"
            ),
            OCRResult(
                text="表格数据3",
                confidence=0.89,
                bbox=(350, 250, 450, 280),
                page_num=1,
                engine_used="test"
            )
        ]
    }

    if PYTHON_DOCX_AVAILABLE:
        # 创建生成器
        generator = WordGenerator(config)

        # 生成文档
        generator.create_document_from_results(test_results)

        # 添加元数据
        generator.add_metadata({
            'title': 'OCR测试文档',
            'author': 'OCR Assistant',
            'subject': 'OCR识别结果'
        })

        # 保存文档
        output_path = "./output/test_document.docx"
        if generator.save_document(output_path):
            print(f"测试文档已生成: {output_path}")

            # 显示统计信息
            stats = generator.get_document_stats()
            print(f"文档统计: {stats}")
        else:
            print("文档生成失败")
    else:
        print("python-docx不可用，请安装: pip install python-docx")