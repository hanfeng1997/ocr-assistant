"""
配置管理模块
提供统一的配置文件读取和管理功能
"""

import os
import yaml
from typing import Dict, Any, Optional
from pathlib import Path


class ConfigManager:
    """配置管理器"""

    def __init__(self, config_path: Optional[str] = None):
        """
        初始化配置管理器

        Args:
            config_path: 配置文件路径，默认为项目根目录下的config.yaml
        """
        if config_path is None:
            # 获取项目根目录
            project_root = Path(__file__).parent.parent.parent
            config_path = project_root / "config.yaml"

        self.config_path = Path(config_path)
        self._config: Dict[str, Any] = {}
        self.load_config()

    def load_config(self) -> None:
        """加载配置文件"""
        try:
            if self.config_path.exists():
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    self._config = yaml.safe_load(f) or {}
            else:
                # 如果配置文件不存在，创建默认配置
                self._config = self._get_default_config()
                self.save_config()
        except Exception as e:
            print(f"警告：无法加载配置文件 {self.config_path}: {e}")
            self._config = self._get_default_config()

    def save_config(self) -> None:
        """保存配置文件"""
        try:
            # 确保目录存在
            self.config_path.parent.mkdir(parents=True, exist_ok=True)

            with open(self.config_path, 'w', encoding='utf-8') as f:
                yaml.dump(self._config, f, default_flow_style=False,
                         allow_unicode=True, sort_keys=False)
        except Exception as e:
            print(f"错误：无法保存配置文件 {self.config_path}: {e}")

    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置值，支持点号分隔的嵌套键

        Args:
            key: 配置键，支持 'ocr.default_engine' 格式
            default: 默认值

        Returns:
            配置值
        """
        keys = key.split('.')
        value = self._config

        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default

    def set(self, key: str, value: Any) -> None:
        """
        设置配置值

        Args:
            key: 配置键
            value: 配置值
        """
        keys = key.split('.')
        config = self._config

        # 导航到目标位置
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]

        # 设置值
        config[keys[-1]] = value

    def get_ocr_config(self) -> Dict[str, Any]:
        """获取OCR相关配置"""
        return self.get('ocr', {})

    def get_engine_config(self, engine_name: str) -> Dict[str, Any]:
        """获取特定OCR引擎配置"""
        return self.get(f'ocr.engines.{engine_name}', {})

    def get_performance_config(self) -> Dict[str, Any]:
        """获取性能配置"""
        return self.get('performance', {})

    def get_output_config(self) -> Dict[str, Any]:
        """获取输出配置"""
        return self.get('output', {})

    def get_logging_config(self) -> Dict[str, Any]:
        """获取日志配置"""
        return self.get('logging', {})

    def get_image_config(self) -> Dict[str, Any]:
        """获取图像处理配置"""
        return self.get('image', {})

    def is_engine_enabled(self, engine_name: str) -> bool:
        """检查OCR引擎是否启用"""
        return self.get(f'ocr.engines.{engine_name}.enabled', False)

    def get_available_engines(self) -> list:
        """获取所有启用的OCR引擎列表"""
        engines = []
        ocr_engines = self.get('ocr.engines', {})

        for engine_name, config in ocr_engines.items():
            if config.get('enabled', False):
                engines.append(engine_name)

        return engines

    def update_from_dict(self, updates: Dict[str, Any]) -> None:
        """
        从字典更新配置

        Args:
            updates: 更新的配置字典
        """
        def deep_update(base_dict: dict, update_dict: dict) -> dict:
            """递归更新字典"""
            for key, value in update_dict.items():
                if isinstance(value, dict) and key in base_dict and isinstance(base_dict[key], dict):
                    deep_update(base_dict[key], value)
                else:
                    base_dict[key] = value
            return base_dict

        deep_update(self._config, updates)

    def _get_default_config(self) -> Dict[str, Any]:
        """获取默认配置"""
        return {
            'ocr': {
                'default_engine': 'paddleocr',
                'engines': {
                    'paddleocr': {
                        'enabled': True,
                        'use_gpu': False,
                        'use_mp': True,
                        'total_process_num': 1,
                        'lang': 'ch'
                    },
                    'tesseract': {
                        'enabled': True,
                        'lang': 'chi_sim+eng',
                        'oem': 3,
                        'psm': 6,
                        'config': ''
                    },
                    'easyocr': {
                        'enabled': True,
                        'lang_list': ['ch_sim', 'en'],
                        'gpu': False,
                        'model_storage_directory': None,
                        'download_enabled': True
                    }
                },
                'selection_strategy': {
                    'mode': 'single',
                    'primary': 'paddleocr',
                    'fallback': ['tesseract', 'easyocr'],
                    'confidence_threshold': 0.8
                }
            },
            'image': {
                'dpi': 300,
                'enhance': True,
                'denoise': True,
                'auto_rotate': True,
                'contrast_enhance': True
            },
            'output': {
                'word_format': 'docx',
                'keep_images': True,
                'preserve_layout': True,
                'temp_dir': './temp',
                'output_dir': './output'
            },
            'performance': {
                'max_workers': 4,
                'batch_size': 5,
                'memory_limit': '2GB',
                'enable_gpu': False
            },
            'logging': {
                'level': 'INFO',
                'file': './logs/ocr.log',
                'max_size': '10MB',
                'backup_count': 5
            },
            'security': {
                'auto_cleanup_temp': True,
                'secure_delete': True,
                'memory_clear': True,
                'access_control': True,
                'audit_log': False
            }
        }

    def validate_config(self) -> list:
        """
        验证配置文件的有效性

        Returns:
            验证错误列表，空列表表示配置有效
        """
        errors = []

        # 检查必需的配置项
        required_keys = [
            'ocr.default_engine',
            'ocr.engines',
            'output.temp_dir',
            'output.output_dir'
        ]

        for key in required_keys:
            if self.get(key) is None:
                errors.append(f"缺少必需的配置项: {key}")

        # 检查默认引擎是否存在且启用
        default_engine = self.get('ocr.default_engine')
        if default_engine:
            if not self.is_engine_enabled(default_engine):
                errors.append(f"默认OCR引擎 '{default_engine}' 未启用")

        # 检查目录配置
        temp_dir = self.get('output.temp_dir')
        output_dir = self.get('output.output_dir')

        for dir_path, dir_name in [(temp_dir, 'temp_dir'), (output_dir, 'output_dir')]:
            if dir_path:
                try:
                    Path(dir_path).mkdir(parents=True, exist_ok=True)
                except Exception as e:
                    errors.append(f"无法创建目录 {dir_name}: {dir_path} - {e}")

        return errors

    def __str__(self) -> str:
        """返回配置的字符串表示"""
        return yaml.dump(self._config, default_flow_style=False, allow_unicode=True)


# 全局配置实例
_global_config: Optional[ConfigManager] = None


def get_config(config_path: Optional[str] = None) -> ConfigManager:
    """
    获取全局配置实例

    Args:
        config_path: 配置文件路径

    Returns:
        ConfigManager实例
    """
    global _global_config

    if _global_config is None or config_path is not None:
        _global_config = ConfigManager(config_path)

    return _global_config


def reload_config(config_path: Optional[str] = None) -> ConfigManager:
    """
    重新加载配置

    Args:
        config_path: 配置文件路径

    Returns:
        ConfigManager实例
    """
    global _global_config
    _global_config = ConfigManager(config_path)
    return _global_config


if __name__ == "__main__":
    # 测试配置管理器
    config = ConfigManager()

    # 测试配置读取
    print("默认OCR引擎:", config.get('ocr.default_engine'))
    print("可用引擎:", config.get_available_engines())

    # 测试配置验证
    errors = config.validate_config()
    if errors:
        print("配置验证错误:")
        for error in errors:
            print(f"  - {error}")
    else:
        print("配置验证通过")