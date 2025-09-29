"""
PaddleOCR引擎适配器
"""

from typing import List, Dict, Any
import numpy as np
import logging

from .base_engine import OCREngineBase, OCRResult


class PaddleOCREngine(OCREngineBase):
    """PaddleOCR引擎适配器"""

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.ocr = None

    def initialize(self) -> bool:
        """初始化PaddleOCR引擎"""
        try:
            from paddleocr import PaddleOCR

            # 获取配置参数
            use_gpu = self.config.get('use_gpu', False)
            lang = self.config.get('lang', 'ch')
            use_mp = self.config.get('use_mp', True)
            total_process_num = self.config.get('total_process_num', 1)

            # 自定义模型路径（可选）
            det_model_dir = self.config.get('det_model_dir')
            rec_model_dir = self.config.get('rec_model_dir')
            cls_model_dir = self.config.get('cls_model_dir')

            # 初始化PaddleOCR
            self.ocr = PaddleOCR(
                use_angle_cls=True,
                lang=lang,
                use_gpu=use_gpu,
                use_mp=use_mp,
                total_process_num=total_process_num,
                det_model_dir=det_model_dir,
                rec_model_dir=rec_model_dir,
                cls_model_dir=cls_model_dir,
                show_log=False
            )

            self.logger.info(f"PaddleOCR初始化成功 (GPU: {use_gpu}, 语言: {lang})")
            self.is_initialized = True
            return True

        except ImportError:
            self.logger.error("PaddleOCR未安装，请运行: pip install paddleocr")
            return False
        except Exception as e:
            self.logger.error(f"PaddleOCR初始化失败: {e}")
            return False

    def recognize(self, image: np.ndarray) -> List[OCRResult]:
        """使用PaddleOCR识别图像中的文本"""
        if self.ocr is None:
            raise RuntimeError("PaddleOCR未初始化")

        try:
            # 预处理图像
            processed_image = self.preprocess_image(image)

            # PaddleOCR识别
            results = self.ocr.ocr(processed_image, cls=True)

            ocr_results = []
            if results and results[0]:
                for line in results[0]:
                    try:
                        bbox = line[0]  # [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
                        text_info = line[1]  # (text, confidence)

                        # 转换bbox格式到 (x1, y1, x2, y2)
                        x_coords = [point[0] for point in bbox]
                        y_coords = [point[1] for point in bbox]
                        x1, x2 = min(x_coords), max(x_coords)
                        y1, y2 = min(y_coords), max(y_coords)

                        ocr_result = OCRResult(
                            text=text_info[0],
                            confidence=float(text_info[1]),
                            bbox=(int(x1), int(y1), int(x2), int(y2)),
                            engine_used="paddleocr"
                        )

                        ocr_results.append(ocr_result)

                    except (IndexError, ValueError, TypeError) as e:
                        self.logger.warning(f"解析PaddleOCR结果失败: {e}")
                        continue

            # 后处理结果
            return self.post_process_results(ocr_results)

        except Exception as e:
            self.logger.error(f"PaddleOCR识别失败: {e}")
            return []

    def is_available(self) -> bool:
        """检查PaddleOCR是否可用"""
        try:
            import paddleocr
            return True
        except ImportError:
            return False

    def get_supported_languages(self) -> List[str]:
        """获取PaddleOCR支持的语言列表"""
        return [
            'ch', 'en', 'french', 'german', 'korean', 'japan',
            'chinese_cht', 'ta', 'te', 'ka', 'latin', 'arabic',
            'cyrillic', 'devanagari'
        ]

    def cleanup(self) -> None:
        """清理PaddleOCR资源"""
        if self.ocr:
            try:
                # PaddleOCR没有显式的清理方法，但可以删除引用
                del self.ocr
                self.ocr = None
                self.logger.info("PaddleOCR资源已清理")
            except Exception as e:
                self.logger.warning(f"清理PaddleOCR资源时出错: {e}")


if __name__ == "__main__":
    # 测试PaddleOCR引擎
    import cv2
    import numpy as np

    # 配置
    config = {
        'use_gpu': False,
        'lang': 'ch',
        'use_mp': False,
        'total_process_num': 1,
        'min_confidence': 0.5
    }

    # 创建测试图像
    test_image = np.ones((200, 400, 3), dtype=np.uint8) * 255
    cv2.putText(test_image, 'Test Text', (50, 100), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)

    # 测试引擎
    engine = PaddleOCREngine(config)

    if engine.is_available():
        print("PaddleOCR可用，开始测试...")

        if engine.initialize():
            try:
                results = engine.recognize(test_image)
                print(f"识别结果数量: {len(results)}")

                for result in results:
                    print(f"文本: {result.text}")
                    print(f"置信度: {result.confidence:.3f}")
                    print(f"边界框: {result.bbox}")
                    print(f"引擎: {result.engine_used}")
                    print("---")

            finally:
                engine.cleanup()
        else:
            print("PaddleOCR初始化失败")
    else:
        print("PaddleOCR不可用，请安装: pip install paddleocr")