"""
Tesseract引擎适配器
"""

from typing import List, Dict, Any
import numpy as np
import logging

from .base_engine import OCREngineBase, OCRResult


class TesseractEngine(OCREngineBase):
    """Tesseract引擎适配器"""

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)

    def initialize(self) -> bool:
        """初始化Tesseract引擎"""
        try:
            import pytesseract

            # 测试tesseract是否可用
            version = pytesseract.get_tesseract_version()
            self.logger.info(f"Tesseract初始化成功，版本: {version}")
            self.is_initialized = True
            return True

        except ImportError:
            self.logger.error("pytesseract未安装，请运行: pip install pytesseract")
            return False
        except Exception as e:
            self.logger.error(f"Tesseract初始化失败: {e}")
            self.logger.error("请确保已安装tesseract-ocr系统包")
            return False

    def recognize(self, image: np.ndarray) -> List[OCRResult]:
        """使用Tesseract识别图像中的文本"""
        try:
            import pytesseract

            # 预处理图像
            processed_image = self.preprocess_image(image)

            # 获取配置参数
            lang = self.config.get('lang', 'chi_sim+eng')
            oem = self.config.get('oem', 3)
            psm = self.config.get('psm', 6)
            custom_config = self.config.get('config', '')

            # 构建tesseract配置字符串
            config_str = f'--oem {oem} --psm {psm} {custom_config}'.strip()

            # 获取详细识别结果
            data = pytesseract.image_to_data(
                processed_image,
                lang=lang,
                config=config_str,
                output_type=pytesseract.Output.DICT
            )

            ocr_results = []
            n_boxes = len(data['text'])

            for i in range(n_boxes):
                # 获取置信度和文本
                confidence = float(data['conf'][i])
                text = data['text'][i].strip()

                # 过滤无效结果
                if confidence <= 0 or not text:
                    continue

                # 获取边界框
                x = data['left'][i]
                y = data['top'][i]
                w = data['width'][i]
                h = data['height'][i]

                ocr_result = OCRResult(
                    text=text,
                    confidence=confidence / 100.0,  # 转换为0-1范围
                    bbox=(x, y, x + w, y + h),
                    engine_used="tesseract"
                )

                ocr_results.append(ocr_result)

            # 后处理结果
            return self.post_process_results(ocr_results)

        except ImportError:
            self.logger.error("pytesseract未安装")
            return []
        except Exception as e:
            self.logger.error(f"Tesseract识别失败: {e}")
            return []

    def is_available(self) -> bool:
        """检查Tesseract是否可用"""
        try:
            import pytesseract
            # 尝试获取版本信息来验证tesseract是否正确安装
            pytesseract.get_tesseract_version()
            return True
        except ImportError:
            return False
        except Exception:
            # tesseract系统包未安装或配置错误
            return False

    def get_supported_languages(self) -> List[str]:
        """获取Tesseract支持的语言列表"""
        try:
            import pytesseract
            langs = pytesseract.get_languages(config='')
            return langs
        except Exception:
            # 返回常见的语言列表作为fallback
            return [
                'eng', 'chi_sim', 'chi_tra', 'jpn', 'kor',
                'fra', 'deu', 'spa', 'rus', 'ara'
            ]

    def get_available_psm_modes(self) -> Dict[int, str]:
        """获取可用的页面分割模式"""
        return {
            0: 'Orientation and script detection (OSD) only',
            1: 'Automatic page segmentation with OSD',
            2: 'Automatic page segmentation, but no OSD, or OCR',
            3: 'Fully automatic page segmentation, but no OSD',
            4: 'Assume a single column of text of variable sizes',
            5: 'Assume a single uniform block of vertically aligned text',
            6: 'Assume a single uniform block of text (default)',
            7: 'Treat the image as a single text line',
            8: 'Treat the image as a single word',
            9: 'Treat the image as a single word in a circle',
            10: 'Treat the image as a single character',
            11: 'Sparse text. Find as much text as possible in no particular order',
            12: 'Sparse text with OSD',
            13: 'Raw line. Treat the image as a single text line, bypassing hacks'
        }

    def get_available_oem_modes(self) -> Dict[int, str]:
        """获取可用的OCR引擎模式"""
        return {
            0: 'Original Tesseract only',
            1: 'Neural nets LSTM only',
            2: 'Tesseract + LSTM',
            3: 'Default, based on what is available (recommended)'
        }

    def cleanup(self) -> None:
        """清理Tesseract资源"""
        # Tesseract是无状态的，不需要特殊清理
        self.logger.info("Tesseract资源已清理")


if __name__ == "__main__":
    # 测试Tesseract引擎
    import cv2
    import numpy as np

    # 配置
    config = {
        'lang': 'chi_sim+eng',
        'oem': 3,
        'psm': 6,
        'config': '',
        'min_confidence': 0.5
    }

    # 创建测试图像
    test_image = np.ones((200, 400, 3), dtype=np.uint8) * 255
    cv2.putText(test_image, 'Test Text', (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
    cv2.putText(test_image, '测试文本', (50, 120), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)

    # 测试引擎
    engine = TesseractEngine(config)

    if engine.is_available():
        print("Tesseract可用，开始测试...")
        print(f"支持的语言: {engine.get_supported_languages()}")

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
            print("Tesseract初始化失败")
    else:
        print("Tesseract不可用，请安装:")
        print("Ubuntu/Debian: sudo apt-get install tesseract-ocr tesseract-ocr-chi-sim")
        print("CentOS/RHEL: sudo dnf install tesseract tesseract-langpack-chi-sim")
        print("pip install pytesseract")