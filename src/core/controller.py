"""
主控制器
协调各个模块，提供统一的OCR处理接口
"""

import logging
import time
from typing import Dict, List, Optional, Any, Iterator, Tuple
from pathlib import Path
import traceback

from .pdf_processor import PDFProcessor
from .ocr_engine import OCREngineManager
from .word_generator import WordGenerator
from .searchable_pdf import SearchablePDFGenerator
from ..engines.base_engine import OCRResult
from ..utils.config_manager import ConfigManager


class OCRController:
    """OCR主控制器"""

    def __init__(self, config_path: Optional[str] = None):
        """
        初始化OCR控制器

        Args:
            config_path: 配置文件路径
        """
        # 加载配置
        self.config = ConfigManager(config_path)
        self.logger = logging.getLogger(self.__class__.__name__)

        # 初始化各个组件
        self.pdf_processor = None
        self.ocr_manager = None
        self.word_generator = None
        self.searchable_pdf_generator = None

        self._initialize_components()

    def _initialize_components(self) -> None:
        """初始化各个组件"""
        try:
            # 初始化PDF处理器
            pdf_config = {
                **self.config.get_image_config(),
                **self.config.get_output_config()
            }
            self.pdf_processor = PDFProcessor(pdf_config)

            # 初始化OCR引擎管理器
            self.ocr_manager = OCREngineManager(self.config)

            # 初始化Word生成器
            word_config = self.config.get_output_config()
            self.word_generator = WordGenerator(word_config)

            # 初始化可搜索PDF生成器
            pdf_gen_config = self.config.get_output_config()
            self.searchable_pdf_generator = SearchablePDFGenerator(pdf_gen_config)

            self.logger.info("OCR控制器初始化完成")

        except Exception as e:
            self.logger.error(f"初始化OCR控制器失败: {e}")
            raise

    def initialize_ocr_engines(self) -> Dict[str, bool]:
        """
        初始化OCR引擎

        Returns:
            Dict[str, bool]: 各引擎初始化结果
        """
        if self.ocr_manager is None:
            raise RuntimeError("OCR管理器未初始化")

        return self.ocr_manager.initialize_engines()

    def get_available_engines(self) -> List[str]:
        """
        获取可用的OCR引擎列表

        Returns:
            List[str]: 可用引擎名称列表
        """
        if self.ocr_manager is None:
            return []

        return self.ocr_manager.get_available_engines()

    def set_ocr_engine(self, engine_name: str) -> bool:
        """
        设置当前OCR引擎

        Args:
            engine_name: 引擎名称

        Returns:
            bool: 设置是否成功
        """
        if self.ocr_manager is None:
            return False

        return self.ocr_manager.set_engine(engine_name)

    def convert_to_word(self, pdf_path: str, output_path: str = None,
                       ocr_engine: str = None, progress_callback=None) -> bool:
        """
        将PDF转换为Word文档

        Args:
            pdf_path: 输入PDF文件路径
            output_path: 输出Word文件路径
            ocr_engine: 指定OCR引擎
            progress_callback: 进度回调函数

        Returns:
            bool: 转换是否成功
        """
        try:
            self.logger.info(f"开始转换PDF到Word: {pdf_path}")

            # 验证输入文件
            if not self.pdf_processor.validate_pdf(pdf_path):
                return False

            # 设置OCR引擎
            if ocr_engine and not self.set_ocr_engine(ocr_engine):
                self.logger.warning(f"无法设置OCR引擎 {ocr_engine}，使用默认引擎")

            # 生成输出路径
            if output_path is None:
                pdf_name = Path(pdf_path).stem
                output_dir = Path(self.config.get('output.output_dir', './output'))
                output_path = output_dir / f"{pdf_name}.docx"

            # 执行OCR识别
            all_results = self._process_pdf_pages(pdf_path, progress_callback)

            if not all_results:
                self.logger.error("OCR识别失败，没有获得结果")
                return False

            # 生成Word文档
            self.word_generator.create_document_from_results(all_results)

            # 添加元数据
            metadata = {
                'title': Path(pdf_path).stem,
                'author': 'OCR Assistant',
                'subject': 'OCR识别结果',
                'comments': f'由OCR Assistant从 {pdf_path} 转换'
            }
            self.word_generator.add_metadata(metadata)

            # 保存文档
            if self.word_generator.save_document(output_path):
                self.logger.info(f"Word文档转换完成: {output_path}")
                return True
            else:
                return False

        except Exception as e:
            self.logger.error(f"转换PDF到Word失败: {e}")
            self.logger.debug(traceback.format_exc())
            return False

    def convert_to_searchable_pdf(self, pdf_path: str, output_path: str = None,
                                ocr_engine: str = None, progress_callback=None) -> bool:
        """
        将PDF转换为可搜索PDF

        Args:
            pdf_path: 输入PDF文件路径
            output_path: 输出PDF文件路径
            ocr_engine: 指定OCR引擎
            progress_callback: 进度回调函数

        Returns:
            bool: 转换是否成功
        """
        try:
            self.logger.info(f"开始转换PDF到可搜索PDF: {pdf_path}")

            # 验证输入文件
            if not self.pdf_processor.validate_pdf(pdf_path):
                return False

            # 设置OCR引擎
            if ocr_engine and not self.set_ocr_engine(ocr_engine):
                self.logger.warning(f"无法设置OCR引擎 {ocr_engine}，使用默认引擎")

            # 生成输出路径
            if output_path is None:
                pdf_name = Path(pdf_path).stem
                output_dir = Path(self.config.get('output.output_dir', './output'))
                output_path = output_dir / f"{pdf_name}_searchable.pdf"

            # 执行OCR识别
            all_results = self._process_pdf_pages(pdf_path, progress_callback)

            if not all_results:
                self.logger.error("OCR识别失败，没有获得结果")
                return False

            # 生成可搜索PDF
            if self.searchable_pdf_generator.create_searchable_pdf(
                pdf_path, all_results, output_path
            ):
                self.logger.info(f"可搜索PDF转换完成: {output_path}")
                return True
            else:
                return False

        except Exception as e:
            self.logger.error(f"转换PDF到可搜索PDF失败: {e}")
            self.logger.debug(traceback.format_exc())
            return False

    def _process_pdf_pages(self, pdf_path: str, progress_callback=None) -> Dict[int, List[OCRResult]]:
        """
        处理PDF页面并执行OCR识别

        Args:
            pdf_path: PDF文件路径
            progress_callback: 进度回调函数

        Returns:
            Dict[int, List[OCRResult]]: 按页面分组的OCR结果
        """
        all_results = {}
        total_pages = self.pdf_processor.get_page_count(pdf_path)

        self.logger.info(f"开始处理PDF，共 {total_pages} 页")

        try:
            for page_num, image in self.pdf_processor.extract_images(pdf_path):
                try:
                    # 预处理图像
                    processed_image = self.pdf_processor.preprocess_image(image)

                    # OCR识别
                    results = self.ocr_manager.recognize_with_fallback(processed_image, page_num)

                    if results:
                        all_results[page_num] = results
                        self.logger.info(f"页面 {page_num} 识别完成，识别到 {len(results)} 个文本块")
                    else:
                        self.logger.warning(f"页面 {page_num} 未识别到文本")

                    # 调用进度回调
                    if progress_callback:
                        progress = (page_num / total_pages) * 100
                        progress_callback(page_num, total_pages, progress)

                except Exception as e:
                    self.logger.error(f"处理页面 {page_num} 失败: {e}")
                    continue

        except Exception as e:
            self.logger.error(f"处理PDF页面失败: {e}")

        return all_results

    def batch_process(self, input_files: List[str], output_format: str = "docx",
                     ocr_engine: str = None, output_dir: str = None) -> Dict[str, bool]:
        """
        批量处理多个PDF文件

        Args:
            input_files: 输入文件列表
            output_format: 输出格式 ("docx" 或 "searchable-pdf")
            ocr_engine: 指定OCR引擎
            output_dir: 输出目录

        Returns:
            Dict[str, bool]: 各文件处理结果
        """
        results = {}

        self.logger.info(f"开始批量处理 {len(input_files)} 个文件")

        for input_file in input_files:
            try:
                file_name = Path(input_file).stem

                if output_dir:
                    if output_format == "docx":
                        output_path = Path(output_dir) / f"{file_name}.docx"
                    else:
                        output_path = Path(output_dir) / f"{file_name}_searchable.pdf"
                else:
                    output_path = None

                # 执行转换
                if output_format == "docx":
                    success = self.convert_to_word(input_file, str(output_path), ocr_engine)
                else:
                    success = self.convert_to_searchable_pdf(input_file, str(output_path), ocr_engine)

                results[input_file] = success

                if success:
                    self.logger.info(f"文件 {input_file} 处理成功")
                else:
                    self.logger.error(f"文件 {input_file} 处理失败")

            except Exception as e:
                self.logger.error(f"处理文件 {input_file} 时出错: {e}")
                results[input_file] = False

        return results

    def get_ocr_engines_info(self) -> Dict[str, Dict[str, Any]]:
        """
        获取OCR引擎信息

        Returns:
            Dict[str, Dict[str, Any]]: 引擎信息
        """
        if self.ocr_manager is None:
            return {}

        return self.ocr_manager.get_all_engines_info()

    def cleanup(self) -> None:
        """清理资源"""
        try:
            if self.ocr_manager:
                self.ocr_manager.cleanup()

            if self.pdf_processor:
                self.pdf_processor.cleanup_temp_files()

            self.logger.info("OCR控制器资源清理完成")

        except Exception as e:
            self.logger.warning(f"清理资源时出错: {e}")

    def __enter__(self):
        """上下文管理器入口"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器退出"""
        self.cleanup()


if __name__ == "__main__":
    # 测试OCR控制器
    import sys

    if len(sys.argv) > 1:
        pdf_path = sys.argv[1]

        with OCRController() as controller:
            # 初始化OCR引擎
            init_results = controller.initialize_ocr_engines()
            print("OCR引擎初始化结果:")
            for engine, success in init_results.items():
                status = "✓" if success else "✗"
                print(f"  {status} {engine}")

            if any(init_results.values()):
                # 测试转换
                print(f"\n转换PDF到Word: {pdf_path}")
                success = controller.convert_to_word(pdf_path)
                print(f"转换结果: {'成功' if success else '失败'}")
            else:
                print("没有可用的OCR引擎")
    else:
        print("用法: python controller.py <PDF文件路径>")