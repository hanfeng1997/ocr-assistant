# 方案A：轻量级本地OCR工具详细设计文档

## 1. 项目概述

### 1.1 项目名称
OCR Assistant - 本地化PDF文档OCR转换工具

### 1.2 项目目标
- 将扫描版PDF转换为可编辑的Word文档
- 生成可搜索的PDF文档
- 完全本地化处理，保护用户隐私
- 支持中英文混合识别
- 支持多种OCR引擎动态切换
- 简单易用的命令行和图形界面

### 1.3 技术特点
- **零费用**：完全本地处理，无API调用费用
- **隐私安全**：文档不上传到云端
- **离线可用**：无需网络连接
- **跨平台**：支持Windows、macOS、Linux（包括CentOS8）
- **多引擎支持**：PaddleOCR、Tesseract、EasyOCR等可选
- **智能切换**：支持引擎回退和置信度控制

## 2. 系统架构设计

### 2.1 整体架构图
```
┌─────────────────────────────────────────────────────────┐
│                    用户界面层                            │
│  ┌─────────────────┐  ┌─────────────────────────────────┐ │
│  │   命令行界面     │  │       图形界面 (可选)           │ │
│  └─────────────────┘  └─────────────────────────────────┘ │
└─────────────────────────────────────────────────────────┘
                               │
┌─────────────────────────────────────────────────────────┐
│                    业务逻辑层                            │
│  ┌─────────────────────────────────────────────────────┐ │
│  │            主控制器 (OCRController)                 │ │
│  └─────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────┘
                               │
┌─────────────────────────────────────────────────────────┐
│                    数据处理层                            │
│ ┌─────────────┐ ┌─────────────┐ ┌─────────────────────┐ │
│ │PDF处理模块  │ │OCR引擎管理  │ │   输出生成模块      │ │
│ │             │ │             │ │                     │ │
│ │•图像提取    │ │•多引擎适配  │ │•Word文档生成        │ │
│ │•预处理      │ │•动态切换    │ │•可搜索PDF生成       │ │
│ │•页面分析    │ │•智能回退    │ │•格式化处理          │ │
│ └─────────────┘ └─────────────┘ └─────────────────────┘ │
└─────────────────────────────────────────────────────────┘
                               │
┌─────────────────────────────────────────────────────────┐
│                    工具支持层                            │
│ ┌─────────────┐ ┌─────────────┐ ┌─────────────────────┐ │
│ │文件管理     │ │日志系统     │ │   配置管理          │ │
│ │             │ │             │ │                     │ │
│ │•临时文件    │ │•处理日志    │ │•引擎配置            │ │
│ │•路径处理    │ │•错误追踪    │ │•参数管理            │ │
│ │•文件验证    │ │•性能监控    │ │•用户设置            │ │
│ └─────────────┘ └─────────────┘ └─────────────────────┘ │
└─────────────────────────────────────────────────────────┘
```

### 2.2 数据流程图
```
输入PDF文件
     │
     ▼
PDF页面提取 ──► 图像列表
     │
     ▼
图像预处理 ──► 优化图像
     │
     ▼
OCR引擎选择 ──► 自动/手动选择最佳引擎
     │
     ▼
OCR文本识别 ──► 文本数据 + 位置信息 + 置信度
     │
     ▼
置信度检测 ──► 是否需要回退到其他引擎
     │
     ▼
文本后处理 ──► 格式化文本
     │
     ▼
┌─────────────┐    ┌─────────────────┐
│Word文档生成 │    │可搜索PDF生成    │
└─────────────┘    └─────────────────┘
```

## 3. 项目目录结构

```
ocr-assistant/
├── README.md                 # 项目说明文档
├── requirements.txt          # Python依赖列表
├── setup.py                  # 安装配置文件
├── config.yaml               # 主配置文件
├── main.py                   # 主程序入口
├── src/                      # 源代码目录
│   ├── __init__.py
│   ├── core/                 # 核心业务逻辑
│   │   ├── __init__.py
│   │   ├── controller.py     # 主控制器
│   │   ├── pdf_processor.py  # PDF处理模块
│   │   ├── ocr_engine.py     # OCR引擎管理器
│   │   ├── word_generator.py # Word文档生成
│   │   └── searchable_pdf.py # 可搜索PDF生成
│   ├── engines/              # OCR引擎适配器
│   │   ├── __init__.py
│   │   ├── base_engine.py    # 引擎基类
│   │   ├── paddleocr_engine.py   # PaddleOCR适配器
│   │   ├── tesseract_engine.py   # Tesseract适配器
│   │   ├── easyocr_engine.py     # EasyOCR适配器
│   │   └── trocr_engine.py       # TrOCR适配器
│   ├── utils/                # 工具模块
│   │   ├── __init__.py
│   │   ├── image_utils.py    # 图像处理工具
│   │   ├── file_utils.py     # 文件操作工具
│   │   ├── config_manager.py # 配置管理
│   │   └── logger.py         # 日志系统
│   └── ui/                   # 用户界面
│       ├── __init__.py
│       ├── cli.py            # 命令行界面
│       └── gui.py            # 图形界面（可选）
├── tests/                    # 测试代码
│   ├── __init__.py
│   ├── test_pdf_processor.py
│   ├── test_ocr_engine.py
│   ├── test_word_generator.py
│   └── sample_files/         # 测试用文件
├── docs/                     # 文档目录
│   ├── 技术方案.md
│   ├── 设计文档.md
│   ├── 用户手册.md
│   └── CentOS8部署指南.md
├── models/                   # OCR模型目录
│   ├── paddleocr/           # PaddleOCR模型文件
│   ├── tesseract/           # Tesseract语言包
│   └── easyocr/             # EasyOCR模型文件
├── temp/                     # 临时文件目录
└── output/                   # 输出文件目录
```

## 4. 核心模块详细设计

### 4.1 OCR引擎管理器 (ocr_engine.py)

**主要功能**：
- 多OCR引擎统一管理
- 动态引擎切换
- 智能回退机制
- 置信度评估

**核心类设计**：
```python
class OCREngineManager:
    def __init__(self, config: Dict[str, Any])
    def initialize_engines(self) -> Dict[str, bool]
    def set_engine(self, engine_name: str) -> bool
    def get_available_engines(self) -> List[str]
    def recognize(self, image: np.ndarray) -> List[OCRResult]
    def recognize_with_fallback(self, image: np.ndarray) -> List[OCRResult]

@dataclass
class OCRResult:
    text: str
    confidence: float
    bbox: Tuple[int, int, int, int]
    page_num: int = 0
    engine_used: str = ""
```

**支持的OCR引擎**：
- **PaddleOCR**：中文识别优秀，模型较大
- **Tesseract**：轻量级，多语言支持
- **EasyOCR**：安装简便，中等精度
- **TrOCR**：高精度Transformer模型（可选）

### 4.2 PDF处理模块 (pdf_processor.py)

**主要功能**：
- PDF文件验证和解析
- 图像页面提取
- 图像质量优化
- 版面分析

**类设计**：
```python
class PDFProcessor:
    def __init__(self, config):
        self.config = config
        self.temp_dir = config.get('temp_dir', './temp')

    def validate_pdf(self, pdf_path: str) -> bool
    def extract_images(self, pdf_path: str) -> List[Image]
    def preprocess_image(self, image: Image) -> Image
    def analyze_layout(self, image: Image) -> LayoutInfo
    def detect_text_regions(self, image: Image) -> List[Region]
```

### 4.3 Word文档生成模块 (word_generator.py)

**主要功能**：
- 基于OCR结果生成Word文档
- 保持原文档格式和布局
- 处理表格和图像

**类设计**：
```python
class WordGenerator:
    def __init__(self)
    def create_document(self, ocr_results: List[OCRResult]) -> Document
    def add_text_block(self, text_block: TextBlock)
    def add_table(self, table: Table)
    def add_image(self, image_block: ImageBlock)
    def format_layout(self, layout_info: LayoutInfo)
    def save_document(self, output_path: str)
```

### 4.4 可搜索PDF生成模块 (searchable_pdf.py)

**主要功能**：
- 在原PDF基础上添加文本层
- 保持原始图像质量
- 支持文本搜索和复制

**类设计**：
```python
class SearchablePDFGenerator:
    def __init__(self)
    def create_searchable_pdf(self, original_pdf: str,
                            ocr_results: List[OCRResult],
                            output_path: str)
    def add_text_layer(self, page, ocr_result: OCRResult)
    def optimize_pdf(self, pdf_path: str)
    def validate_searchable_pdf(self, pdf_path: str) -> bool
```

## 5. OCR引擎配置管理

### 5.1 配置文件结构 (config.yaml)

```yaml
# OCR引擎配置
ocr:
  # 默认引擎
  default_engine: "paddleocr"

  # 引擎特定配置
  engines:
    paddleocr:
      enabled: true
      use_gpu: false
      use_mp: true          # 多进程
      total_process_num: 1
      lang: "ch"           # ch, en, french, german, korean, japan
      det_model_dir: null   # 自定义模型路径
      rec_model_dir: null
      cls_model_dir: null

    tesseract:
      enabled: true
      lang: "chi_sim+eng"   # 语言包
      oem: 3               # OCR引擎模式
      psm: 6               # 页面分割模式
      config: ""           # 额外配置

    easyocr:
      enabled: true
      lang_list: ["ch_sim", "en"]
      gpu: false
      model_storage_directory: null
      download_enabled: true

    trocr:
      enabled: false       # 需要额外安装
      model_name: "microsoft/trocr-base-printed"
      device: "cpu"

  # 引擎选择策略
  selection_strategy:
    mode: "single"         # single, ensemble, fallback
    primary: "paddleocr"
    fallback: ["tesseract", "easyocr"]
    confidence_threshold: 0.8

# 图像处理配置
image:
  dpi: 300                 # 图像分辨率
  enhance: true            # 是否进行图像增强
  denoise: true            # 是否去噪
  auto_rotate: true        # 自动旋转
  contrast_enhance: true   # 对比度增强

# 输出配置
output:
  word_format: "docx"      # Word格式
  keep_images: true        # 是否保留图像
  preserve_layout: true    # 保持版面布局
  temp_dir: "./temp"       # 临时目录
  output_dir: "./output"   # 输出目录

# 性能配置
performance:
  max_workers: 4           # 最大并发数
  batch_size: 5            # 批处理大小
  memory_limit: "2GB"      # 内存限制
  enable_gpu: false        # GPU加速

# 日志配置
logging:
  level: "INFO"            # 日志级别
  file: "./logs/ocr.log"   # 日志文件
  max_size: "10MB"         # 日志文件最大大小
  backup_count: 5          # 备份文件数量
```

### 5.2 引擎特点对比

| 引擎 | 准确率 | 速度 | 中文支持 | 内存占用 | 安装难度 | 适用场景 |
|------|--------|------|----------|----------|----------|----------|
| PaddleOCR | 高 | 中 | 优秀 | 高 | 中 | 中文文档，高精度需求 |
| Tesseract | 中 | 快 | 良好 | 低 | 易 | 英文文档，快速处理 |
| EasyOCR | 中高 | 中 | 良好 | 中 | 易 | 多语言混合，平衡选择 |
| TrOCR | 很高 | 慢 | 优秀 | 很高 | 难 | 高质量文档，研究用途 |

## 6. 依赖管理和环境配置

### 6.1 核心依赖 (requirements.txt)
```txt
# 基础依赖
numpy>=1.24.0
Pillow>=9.5.0
opencv-python>=4.7.0
PyYAML>=6.0
click>=8.1.0
tqdm>=4.65.0
loguru>=0.7.0

# PDF处理
PyMuPDF>=1.23.0
pdf2image>=3.1.0

# Word文档生成
python-docx>=0.8.11

# OCR引擎
paddleocr>=2.6.1
pytesseract>=0.3.10
easyocr>=1.7.0

# 可选：高级OCR引擎
# transformers>=4.30.0
# torch>=2.0.0

# 可选：GUI界面
# tkinter (内置)
# PyQt5>=5.15.0
```

### 6.2 CentOS8系统配置

**系统依赖安装**：
```bash
# 更新系统
sudo dnf update -y

# 安装EPEL源
sudo dnf install epel-release -y

# 安装Python 3.8+
sudo dnf install python38 python38-pip python38-devel -y

# 安装系统依赖
sudo dnf install poppler-utils tesseract tesseract-langpack-chi-sim -y
sudo dnf groupinstall "Development Tools" -y

# 安装项目依赖
python3.8 -m pip install -r requirements.txt
```

**Docker部署方案**（推荐）：
```dockerfile
FROM centos:8

# 安装系统依赖
RUN dnf update -y && \
    dnf install epel-release -y && \
    dnf install python38 python38-pip poppler-utils tesseract tesseract-langpack-chi-sim -y

# 设置工作目录
WORKDIR /app

# 复制项目文件
COPY . /app

# 安装Python依赖
RUN python3.8 -m pip install -r requirements.txt

# 暴露端口（如果有Web界面）
EXPOSE 8080

# 启动命令
CMD ["python3.8", "main.py"]
```

## 7. 用户接口设计

### 7.1 命令行界面
```bash
# 基本用法
python main.py input.pdf

# 指定OCR引擎
python main.py input.pdf --ocr-engine paddleocr
python main.py input.pdf --ocr-engine tesseract --tesseract-lang chi_sim+eng

# 指定输出格式
python main.py input.pdf --output-format docx
python main.py input.pdf --output-format searchable-pdf

# 批量处理
python main.py *.pdf --batch --output-dir ./results

# 自定义配置
python main.py input.pdf --config custom_config.yaml

# 查看可用引擎
python main.py --list-engines

# 详细选项
python main.py input.pdf \
  --ocr-engine paddleocr \
  --language ch,en \
  --dpi 300 \
  --output-dir ./results \
  --keep-temp-files \
  --verbose
```

### 7.2 Python API接口
```python
from src.core.controller import OCRController
from src.core.ocr_engine import OCREngineManager

# 创建控制器
controller = OCRController()

# 基本转换
controller.convert_to_word("input.pdf", "output.docx")
controller.convert_to_searchable_pdf("input.pdf", "output.pdf")

# 指定OCR引擎
controller.convert_to_word("input.pdf", "output.docx", ocr_engine="tesseract")

# 批量处理
results = controller.batch_process(
    input_files=["file1.pdf", "file2.pdf"],
    output_format="docx",
    ocr_engine="paddleocr"
)

# 高级用法：直接使用引擎管理器
manager = OCREngineManager(config)
manager.initialize_engines()

# 动态切换引擎
manager.set_engine('paddleocr')
results = manager.recognize(image)

# 使用回退机制
results = manager.recognize_with_fallback(image)
```

## 8. 性能优化策略

### 8.1 并发处理
- 多线程处理PDF多页面
- 异步I/O减少等待时间
- 进程池管理大批量任务
- 内存池管理减少内存分配

### 8.2 内存优化
- 分页处理大文件
- 及时释放临时对象
- 图像压缩和缓存策略
- 智能内存监控和释放

### 8.3 算法优化
- 图像预处理算法优化
- OCR结果缓存机制
- 智能页面分析
- 自适应引擎选择

### 8.4 GPU加速
- PaddleOCR GPU支持
- TrOCR CUDA加速
- 批量图像处理优化

## 9. 错误处理和日志

### 9.1 错误分类
- **文件错误**：格式不支持、文件损坏、权限不足
- **OCR错误**：引擎初始化失败、识别超时、置信度过低
- **系统错误**：内存不足、磁盘空间不足、依赖缺失
- **网络错误**：模型下载失败（首次运行）

### 9.2 日志策略
```python
# 日志配置示例
logging:
  level: "INFO"
  handlers:
    - type: "file"
      filename: "./logs/ocr.log"
      max_bytes: 10485760  # 10MB
      backup_count: 5
    - type: "console"
      level: "INFO"
  formatters:
    default: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
```

### 9.3 监控指标
- 处理速度（页/分钟）
- 内存使用率
- OCR准确率
- 引擎切换频率
- 错误发生率

## 10. 测试策略

### 10.1 单元测试
- 各模块功能测试
- OCR引擎切换测试
- 配置管理测试
- 错误处理测试

### 10.2 集成测试
- 完整流程测试
- 不同格式PDF测试
- 多引擎协作测试
- 性能压力测试

### 10.3 用户验收测试
- 真实文档测试
- 不同语言文档测试
- 复杂布局文档测试
- 用户体验测试

## 11. 部署和分发

### 11.1 打包方案
```bash
# PyInstaller打包
pip install pyinstaller
pyinstaller --onefile --add-data "config.yaml;." main.py

# Docker打包
docker build -t ocr-assistant .
docker run -v $(pwd)/data:/app/data ocr-assistant input.pdf

# Python包分发
python setup.py sdist bdist_wheel
pip install dist/ocr-assistant-1.0.0.tar.gz
```

### 11.2 安装脚本 (install.sh)
```bash
#!/bin/bash
# OCR Assistant 安装脚本

echo "正在安装OCR Assistant..."

# 检查Python版本
python_version=$(python3 --version 2>&1 | grep -Po '(?<=Python )\d+\.\d+')
if [ "$(printf '%s\n' "3.8" "$python_version" | sort -V | head -n1)" != "3.8" ]; then
    echo "错误: 需要Python 3.8或更高版本"
    exit 1
fi

# 安装系统依赖
if command -v apt-get &> /dev/null; then
    sudo apt-get update
    sudo apt-get install -y poppler-utils tesseract-ocr tesseract-ocr-chi-sim
elif command -v dnf &> /dev/null; then
    sudo dnf install -y poppler-utils tesseract tesseract-langpack-chi-sim
elif command -v yum &> /dev/null; then
    sudo yum install -y poppler-utils tesseract tesseract-langpack-chi-sim
fi

# 安装Python依赖
pip3 install -r requirements.txt

echo "安装完成！"
echo "使用方法: python3 main.py input.pdf"
```

## 12. 风险评估和应对

### 12.1 技术风险
- **OCR准确率**：多引擎备选，智能回退
- **内存消耗**：分页处理，内存监控
- **处理速度**：并行优化，GPU加速
- **模型依赖**：本地缓存，离线运行

### 12.2 兼容性风险
- **PDF格式**：多种解析库支持
- **系统依赖**：Docker容器化方案
- **Python版本**：支持3.8+主流版本
- **OCR引擎**：多引擎备选策略

### 12.3 用户体验风险
- **操作复杂**：简化命令行参数，提供GUI
- **结果质量**：后处理优化，质量检测
- **错误提示**：友好的错误信息和解决建议
- **性能表现**：进度显示，处理状态反馈

## 13. 开发计划和里程碑

### 阶段一：核心架构开发（2周）
- ✅ 技术方案设计和架构规划
- ✅ OCR引擎管理系统设计
- ⏳ 项目结构搭建和基础框架
- ⏳ 配置管理系统实现

### 阶段二：核心功能实现（3周）
- ⏳ PDF处理模块开发
- ⏳ 多OCR引擎适配器实现
- ⏳ Word文档生成模块
- ⏳ 可搜索PDF生成模块

### 阶段三：用户界面和优化（2周）
- ⏳ 命令行界面完善
- ⏳ 错误处理和日志系统
- ⏳ 性能优化和并发处理
- ⏳ 图形界面开发（可选）

### 阶段四：测试和发布（1-2周）
- ⏳ 单元测试和集成测试
- ⏳ CentOS8兼容性测试
- ⏳ 文档编写和用户手册
- ⏳ 打包分发和部署测试

### 预期交付成果
1. **可执行程序**：跨平台二进制文件
2. **Docker镜像**：标准化部署方案
3. **Python包**：pip安装包
4. **完整文档**：技术文档、用户手册、部署指南
5. **测试套件**：自动化测试脚本
6. **示例文件**：演示用PDF和预期输出

---

*最后更新：2025-09-29*
*版本：v1.2*
*状态：设计完成，开发进行中*