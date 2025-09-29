"""
OCR引擎管理器
负责管理多个OCR引擎，提供统一的接口和智能切换功能
"""

import logging
from typing import Dict, List, Optional, Any, Type
import numpy as np

from ..engines.base_engine import OCREngineBase, OCRResult
from ..engines.paddleocr_engine import PaddleOCREngine
from ..engines.tesseract_engine import TesseractEngine
from ..engines.easyocr_engine import EasyOCREngine
from ..utils.config_manager import ConfigManager


class OCREngineManager:
    """OCR引擎管理器"""

    # 引擎类映射
    ENGINE_CLASSES: Dict[str, Type[OCREngineBase]] = {
        'paddleocr': PaddleOCREngine,
        'tesseract': TesseractEngine,
        'easyocr': EasyOCREngine,
    }

    def __init__(self, config: ConfigManager):
        """
        初始化OCR引擎管理器

        Args:
            config: 配置管理器实例
        """
        self.config = config
        self.logger = logging.getLogger(self.__class__.__name__)
        self.engines: Dict[str, OCREngineBase] = {}
        self.current_engine: Optional[OCREngineBase] = None
        self.current_engine_name: str = ""

    def initialize_engines(self) -> Dict[str, bool]:
        """
        初始化所有启用的引擎

        Returns:
            Dict[str, bool]: 各引擎初始化结果
        """
        results = {}
        ocr_config = self.config.get_ocr_config()
        engines_config = ocr_config.get('engines', {})

        self.logger.info("开始初始化OCR引擎...")

        for engine_name, engine_config in engines_config.items():
            # 检查引擎是否启用
            if not engine_config.get('enabled', False):
                self.logger.info(f"引擎 {engine_name} 未启用，跳过")
                results[engine_name] = False
                continue

            # 检查引擎类是否存在
            if engine_name not in self.ENGINE_CLASSES:
                self.logger.warning(f"未知的引擎类型: {engine_name}")
                results[engine_name] = False
                continue

            try:
                # 创建引擎实例
                engine_class = self.ENGINE_CLASSES[engine_name]
                engine = engine_class(engine_config)

                # 检查引擎是否可用
                if not engine.is_available():
                    self.logger.warning(f"引擎 {engine_name} 不可用（可能缺少依赖）")
                    results[engine_name] = False
                    continue

                # 初始化引擎
                if engine.initialize():
                    self.engines[engine_name] = engine
                    results[engine_name] = True
                    self.logger.info(f"引擎 {engine_name} 初始化成功")
                else:
                    results[engine_name] = False
                    self.logger.error(f"引擎 {engine_name} 初始化失败")

            except Exception as e:
                results[engine_name] = False
                self.logger.error(f"初始化引擎 {engine_name} 时出错: {e}")

        # 设置默认引擎
        self._set_default_engine()

        return results

    def _set_default_engine(self) -> None:
        """设置默认引擎"""
        default_engine = self.config.get('ocr.default_engine', 'paddleocr')

        if default_engine in self.engines:
            self.current_engine = self.engines[default_engine]
            self.current_engine_name = default_engine
            self.logger.info(f"设置默认引擎: {default_engine}")
        elif self.engines:
            # 如果默认引擎不可用，使用第一个可用引擎
            engine_name = next(iter(self.engines.keys()))
            self.current_engine = self.engines[engine_name]
            self.current_engine_name = engine_name
            self.logger.info(f"默认引擎不可用，使用备用引擎: {engine_name}")
        else:
            self.current_engine = None
            self.current_engine_name = ""
            self.logger.warning("没有可用的OCR引擎")

    def set_engine(self, engine_name: str) -> bool:
        """
        切换OCR引擎

        Args:
            engine_name: 引擎名称

        Returns:
            bool: 切换是否成功
        """
        if engine_name in self.engines:
            self.current_engine = self.engines[engine_name]
            self.current_engine_name = engine_name
            self.logger.info(f"切换到引擎: {engine_name}")
            return True
        else:
            self.logger.error(f"引擎 {engine_name} 不可用")
            return False

    def get_available_engines(self) -> List[str]:
        """
        获取可用引擎列表

        Returns:
            List[str]: 可用引擎名称列表
        """
        return list(self.engines.keys())

    def get_current_engine(self) -> Optional[str]:
        """
        获取当前引擎名称

        Returns:
            Optional[str]: 当前引擎名称
        """
        return self.current_engine_name if self.current_engine else None

    def recognize(self, image: np.ndarray, page_num: int = 0) -> List[OCRResult]:
        """
        使用当前引擎识别图像

        Args:
            image: 输入图像
            page_num: 页面编号

        Returns:
            List[OCRResult]: 识别结果列表
        """
        if self.current_engine is None:
            raise RuntimeError("没有可用的OCR引擎")

        try:
            results = self.current_engine.recognize(image)

            # 设置页面编号
            for result in results:
                result.page_num = page_num
                result.engine_used = self.current_engine_name

            return results

        except Exception as e:
            self.logger.error(f"OCR识别失败: {e}")
            return []

    def recognize_with_fallback(self, image: np.ndarray, page_num: int = 0) -> List[OCRResult]:
        """
        带回退机制的识别

        Args:
            image: 输入图像
            page_num: 页面编号

        Returns:
            List[OCRResult]: 识别结果列表
        """
        strategy = self.config.get('ocr.selection_strategy', {})
        mode = strategy.get('mode', 'single')

        if mode == 'fallback':
            return self._recognize_with_fallback_strategy(image, page_num, strategy)
        elif mode == 'ensemble':
            return self._recognize_with_ensemble_strategy(image, page_num, strategy)
        else:
            # 单引擎模式
            return self.recognize(image, page_num)

    def _recognize_with_fallback_strategy(self, image: np.ndarray, page_num: int,
                                        strategy: Dict[str, Any]) -> List[OCRResult]:
        """
        回退策略识别

        Args:
            image: 输入图像
            page_num: 页面编号
            strategy: 策略配置

        Returns:
            List[OCRResult]: 识别结果列表
        """
        threshold = strategy.get('confidence_threshold', 0.8)
        primary_engine = strategy.get('primary', self.current_engine_name)
        fallback_engines = strategy.get('fallback', [])

        # 尝试主引擎
        if primary_engine in self.engines:
            try:
                self.logger.debug(f"尝试主引擎: {primary_engine}")
                original_engine = self.current_engine_name
                self.set_engine(primary_engine)

                results = self.recognize(image, page_num)

                if results:
                    avg_confidence = sum(r.confidence for r in results) / len(results)
                    self.logger.debug(f"主引擎置信度: {avg_confidence:.3f}")

                    if avg_confidence >= threshold:
                        self.logger.info(f"主引擎 {primary_engine} 识别成功")
                        return results

                # 恢复原引擎
                if original_engine:
                    self.set_engine(original_engine)

            except Exception as e:
                self.logger.warning(f"主引擎 {primary_engine} 识别失败: {e}")

        # 尝试备用引擎
        for engine_name in fallback_engines:
            if engine_name in self.engines:
                try:
                    self.logger.debug(f"尝试备用引擎: {engine_name}")
                    original_engine = self.current_engine_name
                    self.set_engine(engine_name)

                    results = self.recognize(image, page_num)

                    if results:
                        self.logger.info(f"备用引擎 {engine_name} 识别成功")
                        return results

                    # 恢复原引擎
                    if original_engine:
                        self.set_engine(original_engine)

                except Exception as e:
                    self.logger.warning(f"备用引擎 {engine_name} 识别失败: {e}")
                    continue

        # 所有引擎都失败，返回空结果
        self.logger.warning("所有OCR引擎都无法识别图像")
        return []

    def _recognize_with_ensemble_strategy(self, image: np.ndarray, page_num: int,
                                        strategy: Dict[str, Any]) -> List[OCRResult]:
        """
        集成策略识别（多引擎结果融合）

        Args:
            image: 输入图像
            page_num: 页面编号
            strategy: 策略配置

        Returns:
            List[OCRResult]: 融合后的识别结果列表
        """
        all_results = {}
        available_engines = self.get_available_engines()

        # 收集所有引擎的结果
        for engine_name in available_engines:
            try:
                original_engine = self.current_engine_name
                self.set_engine(engine_name)

                results = self.recognize(image, page_num)
                all_results[engine_name] = results

                # 恢复原引擎
                if original_engine:
                    self.set_engine(original_engine)

            except Exception as e:
                self.logger.warning(f"引擎 {engine_name} 集成识别失败: {e}")
                continue

        # 融合结果（简单实现：选择置信度最高的结果）
        if not all_results:
            return []

        # 找到置信度最高的引擎结果
        best_engine = None
        best_avg_confidence = 0

        for engine_name, results in all_results.items():
            if results:
                avg_confidence = sum(r.confidence for r in results) / len(results)
                if avg_confidence > best_avg_confidence:
                    best_avg_confidence = avg_confidence
                    best_engine = engine_name

        if best_engine:
            self.logger.info(f"集成策略选择引擎: {best_engine} (置信度: {best_avg_confidence:.3f})")
            return all_results[best_engine]

        return []

    def get_engine_info(self, engine_name: str) -> Dict[str, Any]:
        """
        获取引擎信息

        Args:
            engine_name: 引擎名称

        Returns:
            Dict[str, Any]: 引擎信息
        """
        if engine_name not in self.engines:
            return {}

        engine = self.engines[engine_name]

        return {
            'name': engine_name,
            'class': engine.__class__.__name__,
            'available': engine.is_available(),
            'initialized': engine.is_initialized,
            'supported_languages': engine.get_supported_languages(),
            'config': engine.config
        }

    def get_all_engines_info(self) -> Dict[str, Dict[str, Any]]:
        """
        获取所有引擎信息

        Returns:
            Dict[str, Dict[str, Any]]: 所有引擎信息
        """
        info = {}
        for engine_name in self.engines:
            info[engine_name] = self.get_engine_info(engine_name)

        return info

    def benchmark_engines(self, test_image: np.ndarray) -> Dict[str, Dict[str, Any]]:
        """
        对所有引擎进行基准测试

        Args:
            test_image: 测试图像

        Returns:
            Dict[str, Dict[str, Any]]: 基准测试结果
        """
        import time

        benchmark_results = {}
        original_engine = self.current_engine_name

        for engine_name in self.engines:
            try:
                self.set_engine(engine_name)

                # 测量识别时间
                start_time = time.time()
                results = self.recognize(test_image)
                end_time = time.time()

                # 计算统计信息
                processing_time = end_time - start_time
                result_count = len(results)
                avg_confidence = sum(r.confidence for r in results) / len(results) if results else 0
                total_text_length = sum(len(r.text) for r in results)

                benchmark_results[engine_name] = {
                    'processing_time': processing_time,
                    'result_count': result_count,
                    'average_confidence': avg_confidence,
                    'total_text_length': total_text_length,
                    'success': True
                }

                self.logger.info(f"引擎 {engine_name} 基准测试完成: "
                               f"{processing_time:.2f}s, {result_count} 结果, "
                               f"置信度 {avg_confidence:.3f}")

            except Exception as e:
                benchmark_results[engine_name] = {
                    'error': str(e),
                    'success': False
                }
                self.logger.error(f"引擎 {engine_name} 基准测试失败: {e}")

        # 恢复原引擎
        if original_engine:
            self.set_engine(original_engine)

        return benchmark_results

    def cleanup(self) -> None:
        """清理所有引擎资源"""
        self.logger.info("清理OCR引擎资源...")

        for engine_name, engine in self.engines.items():
            try:
                engine.cleanup()
                self.logger.debug(f"引擎 {engine_name} 资源已清理")
            except Exception as e:
                self.logger.warning(f"清理引擎 {engine_name} 资源时出错: {e}")

        self.engines.clear()
        self.current_engine = None
        self.current_engine_name = ""

    def __enter__(self):
        """上下文管理器入口"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器退出"""
        self.cleanup()


if __name__ == "__main__":
    # 测试OCR引擎管理器
    import cv2
    import numpy as np
    from ..utils.config_manager import ConfigManager

    # 创建测试图像
    test_image = np.ones((200, 400, 3), dtype=np.uint8) * 255
    cv2.putText(test_image, 'Test OCR Engine Manager', (20, 50),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
    cv2.putText(test_image, '测试OCR引擎管理器', (20, 100),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)

    # 加载配置
    config = ConfigManager()

    # 创建引擎管理器
    with OCREngineManager(config) as manager:
        # 初始化引擎
        init_results = manager.initialize_engines()
        print("引擎初始化结果:")
        for engine, success in init_results.items():
            status = "✓" if success else "✗"
            print(f"  {status} {engine}")

        # 获取可用引擎
        available = manager.get_available_engines()
        print(f"\n可用引擎: {available}")

        if available:
            # 测试当前引擎
            current = manager.get_current_engine()
            print(f"当前引擎: {current}")

            # 进行识别测试
            print(f"\n使用 {current} 进行识别测试:")
            results = manager.recognize(test_image)

            for result in results:
                print(f"  文本: '{result.text}'")
                print(f"  置信度: {result.confidence:.3f}")
                print(f"  引擎: {result.engine_used}")

            # 测试回退策略
            print(f"\n测试回退策略:")
            fallback_results = manager.recognize_with_fallback(test_image)
            print(f"回退策略结果数量: {len(fallback_results)}")

        else:
            print("没有可用的OCR引擎")