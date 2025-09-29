"""
PDF处理模块
负责PDF文件的解析、图像提取和预处理
"""

import os
import logging
from pathlib import Path
from typing import List, Tuple, Optional, Iterator
import numpy as np
import cv2
from PIL import Image

try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False

try:
    from pdf2image import convert_from_path
    PDF2IMAGE_AVAILABLE = True
except ImportError:
    PDF2IMAGE_AVAILABLE = False


class PDFProcessor:
    """PDF处理器"""

    def __init__(self, config: dict):
        """
        初始化PDF处理器

        Args:
            config: 配置字典
        """
        self.config = config
        self.logger = logging.getLogger(self.__class__.__name__)
        self.temp_dir = Path(config.get('temp_dir', './temp'))

        # 确保临时目录存在
        self.temp_dir.mkdir(parents=True, exist_ok=True)

    def validate_pdf(self, pdf_path: str) -> bool:
        """
        验证PDF文件是否有效

        Args:
            pdf_path: PDF文件路径

        Returns:
            bool: 文件是否有效
        """
        try:
            pdf_path = Path(pdf_path)

            # 检查文件是否存在
            if not pdf_path.exists():
                self.logger.error(f"PDF文件不存在: {pdf_path}")
                return False

            # 检查文件扩展名
            if pdf_path.suffix.lower() != '.pdf':
                self.logger.error(f"文件不是PDF格式: {pdf_path}")
                return False

            # 检查文件大小
            file_size = pdf_path.stat().st_size
            if file_size == 0:
                self.logger.error(f"PDF文件为空: {pdf_path}")
                return False

            # 尝试打开PDF文件
            if PYMUPDF_AVAILABLE:
                try:
                    doc = fitz.open(str(pdf_path))
                    page_count = len(doc)
                    doc.close()

                    if page_count == 0:
                        self.logger.error(f"PDF文件没有页面: {pdf_path}")
                        return False

                    self.logger.info(f"PDF验证成功: {pdf_path} ({page_count} 页)")
                    return True

                except Exception as e:
                    self.logger.error(f"PyMuPDF无法打开PDF: {e}")

            elif PDF2IMAGE_AVAILABLE:
                try:
                    # 使用pdf2image验证（只转换第一页作为测试）
                    images = convert_from_path(str(pdf_path), first_page=1, last_page=1)
                    if images:
                        self.logger.info(f"PDF验证成功: {pdf_path}")
                        return True
                except Exception as e:
                    self.logger.error(f"pdf2image无法处理PDF: {e}")

            else:
                self.logger.error("没有可用的PDF处理库，请安装PyMuPDF或pdf2image")

            return False

        except Exception as e:
            self.logger.error(f"PDF验证失败: {e}")
            return False

    def get_page_count(self, pdf_path: str) -> int:
        """
        获取PDF页面数量

        Args:
            pdf_path: PDF文件路径

        Returns:
            int: 页面数量，失败返回0
        """
        try:
            if PYMUPDF_AVAILABLE:
                doc = fitz.open(str(pdf_path))
                page_count = len(doc)
                doc.close()
                return page_count
            else:
                self.logger.warning("PyMuPDF不可用，无法快速获取页面数量")
                return 0

        except Exception as e:
            self.logger.error(f"获取页面数量失败: {e}")
            return 0

    def extract_images(self, pdf_path: str, dpi: int = None) -> Iterator[Tuple[int, np.ndarray]]:
        """
        从PDF提取图像页面

        Args:
            pdf_path: PDF文件路径
            dpi: 图像分辨率，默认从配置读取

        Yields:
            Tuple[int, np.ndarray]: (页面号, 图像数组)
        """
        if dpi is None:
            dpi = self.config.get('dpi', 300)

        self.logger.info(f"开始提取PDF图像: {pdf_path} (DPI: {dpi})")

        try:
            # 优先使用PyMuPDF
            if PYMUPDF_AVAILABLE:
                yield from self._extract_with_pymupdf(pdf_path, dpi)
            elif PDF2IMAGE_AVAILABLE:
                yield from self._extract_with_pdf2image(pdf_path, dpi)
            else:
                raise RuntimeError("没有可用的PDF处理库")

        except Exception as e:
            self.logger.error(f"图像提取失败: {e}")

    def _extract_with_pymupdf(self, pdf_path: str, dpi: int) -> Iterator[Tuple[int, np.ndarray]]:
        """使用PyMuPDF提取图像"""
        doc = fitz.open(str(pdf_path))

        try:
            for page_num in range(len(doc)):
                try:
                    page = doc[page_num]

                    # 计算缩放因子
                    zoom = dpi / 72.0  # PDF默认72 DPI
                    mat = fitz.Matrix(zoom, zoom)

                    # 渲染页面为图像
                    pix = page.get_pixmap(matrix=mat)

                    # 转换为numpy数组
                    img_data = pix.tobytes("ppm")
                    img = Image.open(io.BytesIO(img_data))
                    img_array = np.array(img)

                    # 转换BGR格式 (OpenCV格式)
                    if len(img_array.shape) == 3:
                        img_array = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)

                    self.logger.debug(f"提取页面 {page_num + 1}: {img_array.shape}")
                    yield page_num + 1, img_array

                except Exception as e:
                    self.logger.error(f"提取页面 {page_num + 1} 失败: {e}")
                    continue

        finally:
            doc.close()

    def _extract_with_pdf2image(self, pdf_path: str, dpi: int) -> Iterator[Tuple[int, np.ndarray]]:
        """使用pdf2image提取图像"""
        try:
            # 转换PDF为图像
            images = convert_from_path(str(pdf_path), dpi=dpi)

            for page_num, img in enumerate(images, 1):
                try:
                    # 转换PIL图像为numpy数组
                    img_array = np.array(img)

                    # 转换BGR格式 (OpenCV格式)
                    if len(img_array.shape) == 3:
                        img_array = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)

                    self.logger.debug(f"提取页面 {page_num}: {img_array.shape}")
                    yield page_num, img_array

                except Exception as e:
                    self.logger.error(f"处理页面 {page_num} 失败: {e}")
                    continue

        except Exception as e:
            self.logger.error(f"pdf2image转换失败: {e}")

    def preprocess_image(self, image: np.ndarray) -> np.ndarray:
        """
        图像预处理

        Args:
            image: 输入图像

        Returns:
            np.ndarray: 预处理后的图像
        """
        try:
            processed = image.copy()

            # 自动旋转矫正
            if self.config.get('auto_rotate', True):
                processed = self._auto_rotate(processed)

            # 去噪
            if self.config.get('denoise', True):
                processed = self._denoise(processed)

            # 对比度增强
            if self.config.get('contrast_enhance', True):
                processed = self._enhance_contrast(processed)

            return processed

        except Exception as e:
            self.logger.warning(f"图像预处理失败: {e}")
            return image

    def _auto_rotate(self, image: np.ndarray) -> np.ndarray:
        """自动旋转矫正"""
        try:
            # 转换为灰度图
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                gray = image

            # 使用Hough线变换检测倾斜角度
            edges = cv2.Canny(gray, 50, 150, apertureSize=3)
            lines = cv2.HoughLines(edges, 1, np.pi/180, threshold=100)

            if lines is not None:
                angles = []
                for rho, theta in lines[:20]:  # 只考虑前20条线
                    angle = np.degrees(theta) - 90
                    if abs(angle) < 45:  # 只考虑小角度倾斜
                        angles.append(angle)

                if angles:
                    # 使用中位数作为旋转角度
                    rotation_angle = np.median(angles)

                    if abs(rotation_angle) > 0.5:  # 只有角度大于0.5度才进行旋转
                        center = (image.shape[1] // 2, image.shape[0] // 2)
                        rotation_matrix = cv2.getRotationMatrix2D(center, rotation_angle, 1.0)

                        # 计算新的图像尺寸
                        cos_angle = abs(rotation_matrix[0, 0])
                        sin_angle = abs(rotation_matrix[0, 1])
                        new_width = int(image.shape[0] * sin_angle + image.shape[1] * cos_angle)
                        new_height = int(image.shape[0] * cos_angle + image.shape[1] * sin_angle)

                        # 调整旋转中心
                        rotation_matrix[0, 2] += (new_width - image.shape[1]) / 2
                        rotation_matrix[1, 2] += (new_height - image.shape[0]) / 2

                        # 执行旋转
                        rotated = cv2.warpAffine(image, rotation_matrix, (new_width, new_height),
                                               flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

                        self.logger.debug(f"图像旋转角度: {rotation_angle:.2f}度")
                        return rotated

        except Exception as e:
            self.logger.warning(f"自动旋转失败: {e}")

        return image

    def _denoise(self, image: np.ndarray) -> np.ndarray:
        """图像去噪"""
        try:
            if len(image.shape) == 3:
                # 彩色图像去噪
                denoised = cv2.fastNlMeansDenoisingColored(image, None, 10, 10, 7, 21)
            else:
                # 灰度图像去噪
                denoised = cv2.fastNlMeansDenoising(image, None, 10, 7, 21)

            return denoised

        except Exception as e:
            self.logger.warning(f"图像去噪失败: {e}")
            return image

    def _enhance_contrast(self, image: np.ndarray) -> np.ndarray:
        """对比度增强"""
        try:
            if len(image.shape) == 3:
                # 转换为LAB颜色空间
                lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
                l, a, b = cv2.split(lab)

                # 对L通道应用CLAHE
                clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
                l = clahe.apply(l)

                # 合并通道并转换回BGR
                enhanced = cv2.merge([l, a, b])
                enhanced = cv2.cvtColor(enhanced, cv2.COLOR_LAB2BGR)
            else:
                # 灰度图像直接应用CLAHE
                clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
                enhanced = clahe.apply(image)

            return enhanced

        except Exception as e:
            self.logger.warning(f"对比度增强失败: {e}")
            return image

    def save_image(self, image: np.ndarray, filename: str) -> str:
        """
        保存图像到临时目录

        Args:
            image: 图像数组
            filename: 文件名

        Returns:
            str: 保存的文件路径
        """
        try:
            file_path = self.temp_dir / filename
            cv2.imwrite(str(file_path), image)
            self.logger.debug(f"图像已保存: {file_path}")
            return str(file_path)

        except Exception as e:
            self.logger.error(f"保存图像失败: {e}")
            raise

    def cleanup_temp_files(self, keep_pattern: str = None) -> None:
        """
        清理临时文件

        Args:
            keep_pattern: 保留文件的模式，如果为None则清理所有文件
        """
        try:
            if not self.temp_dir.exists():
                return

            for file_path in self.temp_dir.iterdir():
                if file_path.is_file():
                    if keep_pattern is None or keep_pattern not in file_path.name:
                        try:
                            file_path.unlink()
                            self.logger.debug(f"已删除临时文件: {file_path}")
                        except Exception as e:
                            self.logger.warning(f"删除临时文件失败: {file_path} - {e}")

        except Exception as e:
            self.logger.error(f"清理临时文件失败: {e}")


# 导入io模块
import io

if __name__ == "__main__":
    # 测试PDF处理器
    import sys

    # 测试配置
    config = {
        'temp_dir': './temp',
        'dpi': 300,
        'auto_rotate': True,
        'denoise': True,
        'contrast_enhance': True
    }

    # 创建处理器
    processor = PDFProcessor(config)

    print(f"PyMuPDF可用: {PYMUPDF_AVAILABLE}")
    print(f"pdf2image可用: {PDF2IMAGE_AVAILABLE}")

    # 如果提供了PDF文件路径，进行测试
    if len(sys.argv) > 1:
        pdf_path = sys.argv[1]

        print(f"\n测试PDF文件: {pdf_path}")

        # 验证PDF
        if processor.validate_pdf(pdf_path):
            print("✓ PDF验证通过")

            # 获取页面数量
            page_count = processor.get_page_count(pdf_path)
            print(f"页面数量: {page_count}")

            # 提取前几页图像
            for page_num, image in processor.extract_images(pdf_path):
                print(f"页面 {page_num}: 图像尺寸 {image.shape}")

                # 预处理图像
                processed = processor.preprocess_image(image)
                print(f"预处理后尺寸: {processed.shape}")

                # 只处理前3页作为测试
                if page_num >= 3:
                    break

        else:
            print("✗ PDF验证失败")
    else:
        print("用法: python pdf_processor.py <PDF文件路径>")