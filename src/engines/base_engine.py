"""
OCR引擎基类
定义所有OCR引擎的统一接口
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Tuple, Any, Dict, Optional
import numpy as np
import cv2
import logging


@dataclass
class OCRResult:
    """OCR识别结果数据结构"""
    text: str                                    # 识别的文本
    confidence: float                            # 置信度 (0-1)
    bbox: Tuple[int, int, int, int]             # 边界框坐标 (x1, y1, x2, y2)
    page_num: int = 0                           # 页面编号
    engine_used: str = ""                       # 使用的引擎名称


@dataclass
class TextBlock:
    """文本块数据结构"""
    text: str                                   # 文本内容
    bbox: Tuple[int, int, int, int]            # 边界框
    confidence: float                           # 置信度
    font_size: float = 0                       # 字体大小（估计）
    is_title: bool = False                     # 是否为标题


@dataclass
class LayoutInfo:
    """页面布局信息"""
    text_blocks: List[TextBlock]               # 文本块列表
    tables: List[Any] = None                   # 表格信息
    images: List[Any] = None                   # 图像信息
    page_width: int = 0                        # 页面宽度
    page_height: int = 0                       # 页面高度


class OCREngineBase(ABC):
    """OCR引擎基类"""

    def __init__(self, config: Dict[str, Any]):
        """
        初始化OCR引擎

        Args:
            config: 引擎配置字典
        """
        self.config = config
        self.logger = logging.getLogger(self.__class__.__name__)
        self.is_initialized = False

    @abstractmethod
    def initialize(self) -> bool:
        """
        初始化引擎

        Returns:
            bool: 初始化是否成功
        """
        pass

    @abstractmethod
    def recognize(self, image: np.ndarray) -> List[OCRResult]:
        """
        识别图像中的文本

        Args:
            image: 输入图像 (numpy数组)

        Returns:
            List[OCRResult]: 识别结果列表
        """
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """
        检查引擎是否可用

        Returns:
            bool: 引擎是否可用
        """
        pass

    def get_engine_name(self) -> str:
        """
        获取引擎名称

        Returns:
            str: 引擎名称
        """
        return self.__class__.__name__.replace('Engine', '').lower()

    def preprocess_image(self, image: np.ndarray) -> np.ndarray:
        """
        通用图像预处理

        Args:
            image: 输入图像

        Returns:
            np.ndarray: 预处理后的图像
        """
        try:
            # 如果是彩色图像，转换为灰度图
            if len(image.shape) == 3:
                image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

            # 去噪
            if self.config.get('denoise', True):
                image = cv2.medianBlur(image, 3)

            # 增强对比度
            if self.config.get('contrast_enhance', True):
                clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
                image = clahe.apply(image)

            # 二值化（可选）
            if self.config.get('binarize', False):
                _, image = cv2.threshold(image, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

            return image

        except Exception as e:
            self.logger.warning(f"图像预处理失败: {e}")
            return image

    def post_process_results(self, results: List[OCRResult]) -> List[OCRResult]:
        """
        后处理OCR结果

        Args:
            results: 原始OCR结果

        Returns:
            List[OCRResult]: 处理后的结果
        """
        if not results:
            return results

        processed_results = []

        for result in results:
            # 过滤低置信度结果
            min_confidence = self.config.get('min_confidence', 0.1)
            if result.confidence < min_confidence:
                continue

            # 过滤过短的文本
            min_text_length = self.config.get('min_text_length', 1)
            if len(result.text.strip()) < min_text_length:
                continue

            # 文本清理
            cleaned_text = self._clean_text(result.text)
            if not cleaned_text:
                continue

            # 创建处理后的结果
            processed_result = OCRResult(
                text=cleaned_text,
                confidence=result.confidence,
                bbox=result.bbox,
                page_num=result.page_num,
                engine_used=self.get_engine_name()
            )

            processed_results.append(processed_result)

        return processed_results

    def _clean_text(self, text: str) -> str:
        """
        清理识别的文本

        Args:
            text: 原始文本

        Returns:
            str: 清理后的文本
        """
        if not text:
            return ""

        # 移除多余的空白字符
        cleaned = ' '.join(text.split())

        # 移除特殊字符（可配置）
        if self.config.get('remove_special_chars', False):
            import re
            cleaned = re.sub(r'[^\w\s\u4e00-\u9fff]', '', cleaned)

        return cleaned.strip()

    def estimate_layout(self, results: List[OCRResult], image_shape: Tuple[int, int]) -> LayoutInfo:
        """
        估计页面布局

        Args:
            results: OCR识别结果
            image_shape: 图像尺寸 (height, width)

        Returns:
            LayoutInfo: 布局信息
        """
        text_blocks = []

        for result in results:
            # 估计字体大小
            bbox = result.bbox
            font_size = (bbox[3] - bbox[1])  # 高度作为字体大小的估计

            # 判断是否为标题（基于字体大小和位置）
            is_title = (font_size > self.config.get('title_font_threshold', 20) and
                       bbox[1] < image_shape[0] * 0.3)  # 在页面上部30%区域

            text_block = TextBlock(
                text=result.text,
                bbox=result.bbox,
                confidence=result.confidence,
                font_size=font_size,
                is_title=is_title
            )

            text_blocks.append(text_block)

        # 按照阅读顺序排序（从上到下，从左到右）
        text_blocks.sort(key=lambda block: (block.bbox[1], block.bbox[0]))

        return LayoutInfo(
            text_blocks=text_blocks,
            page_width=image_shape[1],
            page_height=image_shape[0]
        )

    def get_supported_languages(self) -> List[str]:
        """
        获取支持的语言列表

        Returns:
            List[str]: 支持的语言代码列表
        """
        return ['ch', 'en']  # 默认支持中英文

    def cleanup(self) -> None:
        """清理资源"""
        pass

    def __enter__(self):
        """上下文管理器入口"""
        if not self.is_initialized:
            self.initialize()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器退出"""
        self.cleanup()


class DummyEngine(OCREngineBase):
    """
    虚拟引擎，用于测试和演示
    """

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)

    def initialize(self) -> bool:
        """初始化虚拟引擎"""
        self.logger.info("初始化虚拟OCR引擎")
        self.is_initialized = True
        return True

    def recognize(self, image: np.ndarray) -> List[OCRResult]:
        """虚拟识别，返回测试结果"""
        import time
        # 模拟处理时间
        time.sleep(0.1)

        # 返回模拟结果
        height, width = image.shape[:2]

        results = [
            OCRResult(
                text="这是一个测试文本",
                confidence=0.95,
                bbox=(10, 10, width//2, 50),
                engine_used="dummy"
            ),
            OCRResult(
                text="Dummy OCR Engine Test",
                confidence=0.90,
                bbox=(10, 60, width//2, 100),
                engine_used="dummy"
            )
        ]

        return self.post_process_results(results)

    def is_available(self) -> bool:
        """虚拟引擎总是可用"""
        return True


if __name__ == "__main__":
    # 测试虚拟引擎
    import numpy as np

    config = {
        'denoise': True,
        'contrast_enhance': True,
        'min_confidence': 0.5
    }

    # 创建测试图像
    test_image = np.ones((200, 400, 3), dtype=np.uint8) * 255

    # 测试虚拟引擎
    with DummyEngine(config) as engine:
        results = engine.recognize(test_image)

        print(f"识别结果数量: {len(results)}")
        for result in results:
            print(f"文本: {result.text}")
            print(f"置信度: {result.confidence}")
            print(f"边界框: {result.bbox}")
            print("---")

    print("OCR引擎基类测试完成")