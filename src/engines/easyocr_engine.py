"""
EasyOCR引擎适配器
"""

from typing import List, Dict, Any
import numpy as np
import logging

from .base_engine import OCREngineBase, OCRResult


class EasyOCREngine(OCREngineBase):
    """EasyOCR引擎适配器"""

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.reader = None

    def initialize(self) -> bool:
        """初始化EasyOCR引擎"""
        try:
            import easyocr

            # 获取配置参数
            lang_list = self.config.get('lang_list', ['ch_sim', 'en'])
            gpu = self.config.get('gpu', False)
            model_storage_directory = self.config.get('model_storage_directory')
            download_enabled = self.config.get('download_enabled', True)

            # 初始化EasyOCR Reader
            self.reader = easyocr.Reader(
                lang_list=lang_list,
                gpu=gpu,
                model_storage_directory=model_storage_directory,
                download_enabled=download_enabled
            )

            self.logger.info(f"EasyOCR初始化成功 (GPU: {gpu}, 语言: {lang_list})")
            self.is_initialized = True
            return True

        except ImportError:
            self.logger.error("EasyOCR未安装，请运行: pip install easyocr")
            return False
        except Exception as e:
            self.logger.error(f"EasyOCR初始化失败: {e}")
            return False

    def recognize(self, image: np.ndarray) -> List[OCRResult]:
        """使用EasyOCR识别图像中的文本"""
        if self.reader is None:
            raise RuntimeError("EasyOCR未初始化")

        try:
            # 预处理图像
            processed_image = self.preprocess_image(image)

            # 获取配置参数
            width_ths = self.config.get('width_ths', 0.7)
            height_ths = self.config.get('height_ths', 0.7)
            decoder = self.config.get('decoder', 'greedy')
            beamWidth = self.config.get('beamWidth', 5)
            batch_size = self.config.get('batch_size', 1)

            # EasyOCR识别
            results = self.reader.readtext(
                processed_image,
                width_ths=width_ths,
                height_ths=height_ths,
                decoder=decoder,
                beamWidth=beamWidth,
                batch_size=batch_size,
                detail=1  # 返回详细信息包括边界框
            )

            ocr_results = []
            for result in results:
                try:
                    bbox_points = result[0]  # 四个角点坐标
                    text = result[1]         # 识别的文本
                    confidence = result[2]   # 置信度

                    # 转换bbox格式到 (x1, y1, x2, y2)
                    x_coords = [point[0] for point in bbox_points]
                    y_coords = [point[1] for point in bbox_points]
                    x1, x2 = min(x_coords), max(x_coords)
                    y1, y2 = min(y_coords), max(y_coords)

                    ocr_result = OCRResult(
                        text=text,
                        confidence=float(confidence),
                        bbox=(int(x1), int(y1), int(x2), int(y2)),
                        engine_used="easyocr"
                    )

                    ocr_results.append(ocr_result)

                except (IndexError, ValueError, TypeError) as e:
                    self.logger.warning(f"解析EasyOCR结果失败: {e}")
                    continue

            # 后处理结果
            return self.post_process_results(ocr_results)

        except Exception as e:
            self.logger.error(f"EasyOCR识别失败: {e}")
            return []

    def is_available(self) -> bool:
        """检查EasyOCR是否可用"""
        try:
            import easyocr
            return True
        except ImportError:
            return False

    def get_supported_languages(self) -> List[str]:
        """获取EasyOCR支持的语言列表"""
        return [
            'ch_sim', 'ch_tra', 'en', 'ja', 'ko', 'th', 'vi',
            'ar', 'bg', 'cs', 'da', 'de', 'el', 'es', 'et',
            'fi', 'fr', 'hu', 'hr', 'it', 'lt', 'lv', 'mt',
            'nl', 'no', 'pl', 'pt', 'ro', 'sk', 'sl', 'sq',
            'sv', 'sw', 'tr', 'uz', 'cy', 'oc', 'rs_latin',
            'be', 'bg', 'cn', 'mk', 'ru', 'rs_cyrillic', 'uk',
            'abq', 'ady', 'af', 'ang', 'ar', 'as', 'av', 'az',
            'be', 'bg', 'bh', 'bho', 'bn', 'bs', 'ch_sim',
            'ch_tra', 'che', 'cs', 'cy', 'da', 'dar', 'de',
            'en', 'es', 'et', 'fa', 'fr', 'ga', 'gom', 'hi',
            'hr', 'hu', 'id', 'inh', 'is', 'it', 'ja', 'kbd',
            'kn', 'ko', 'ku', 'la', 'lbe', 'lez', 'lt', 'lv',
            'mah', 'mai', 'mi', 'mn', 'mr', 'ms', 'mt', 'ne',
            'new', 'no', 'oc', 'pi', 'pl', 'pt', 'ro', 'ru',
            'sa', 'sck', 'sk', 'sl', 'sq', 'sv', 'sw', 'ta',
            'tab', 'te', 'th', 'tjk', 'tl', 'tr', 'ug', 'uk',
            'ur', 'uz', 'vi'
        ]

    def set_device(self, use_gpu: bool) -> bool:
        """
        切换计算设备

        Args:
            use_gpu: 是否使用GPU

        Returns:
            bool: 设置是否成功
        """
        try:
            if self.reader is not None:
                self.reader.device = 'cuda' if use_gpu else 'cpu'
                self.logger.info(f"EasyOCR设备切换到: {'GPU' if use_gpu else 'CPU'}")
                return True
        except Exception as e:
            self.logger.error(f"切换EasyOCR设备失败: {e}")

        return False

    def cleanup(self) -> None:
        """清理EasyOCR资源"""
        if self.reader:
            try:
                # EasyOCR没有显式的清理方法，但可以删除引用
                del self.reader
                self.reader = None
                self.logger.info("EasyOCR资源已清理")
            except Exception as e:
                self.logger.warning(f"清理EasyOCR资源时出错: {e}")


if __name__ == "__main__":
    # 测试EasyOCR引擎
    import cv2
    import numpy as np

    # 配置
    config = {
        'lang_list': ['ch_sim', 'en'],
        'gpu': False,
        'download_enabled': True,
        'min_confidence': 0.5,
        'width_ths': 0.7,
        'height_ths': 0.7
    }

    # 创建测试图像
    test_image = np.ones((200, 400, 3), dtype=np.uint8) * 255
    cv2.putText(test_image, 'Test Text', (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
    cv2.putText(test_image, '测试文本', (50, 120), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)

    # 测试引擎
    engine = EasyOCREngine(config)

    if engine.is_available():
        print("EasyOCR可用，开始测试...")
        print("注意：首次运行会下载模型文件，可能需要一些时间...")

        if engine.initialize():
            try:
                results = engine.recognize(test_image)
                print(f"识别结果数量: {len(results)}")

                for result in results:
                    print(f"文本: '{result.text}'")
                    print(f"置信度: {result.confidence:.3f}")
                    print(f"边界框: {result.bbox}")
                    print(f"引擎: {result.engine_used}")
                    print("---")

            finally:
                engine.cleanup()
        else:
            print("EasyOCR初始化失败")
    else:
        print("EasyOCR不可用，请安装: pip install easyocr")