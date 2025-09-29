# OCR Assistant

本地化PDF文档OCR转换工具，支持将扫描版PDF转换为可编辑的Word文档或可搜索的PDF文件。

## 特性

- 🆓 **完全免费**：本地处理，无API调用费用
- 🔒 **隐私安全**：文档不上传到云端
- 🌐 **离线可用**：无需网络连接
- 🔄 **多引擎支持**：PaddleOCR、Tesseract、EasyOCR可选
- 🎯 **智能切换**：支持引擎回退和置信度控制
- 📱 **跨平台**：支持Windows、macOS、Linux（包括CentOS8）
- ⚡ **GPU加速**：支持NVIDIA GPU加速处理

## 支持的OCR引擎

| 引擎 | 准确率 | 速度 | 中文支持 | 内存占用 | 安装难度 |
|------|--------|------|----------|----------|----------|
| PaddleOCR | 高 | 中 | 优秀 | 高 | 中 |
| Tesseract | 中 | 快 | 良好 | 低 | 易 |
| EasyOCR | 中高 | 中 | 良好 | 中 | 易 |

## 系统要求

### Python版本
- **最低要求**：Python 3.8
- **推荐版本**：Python 3.9 - 3.11
- **测试版本**：Python 3.11.13

### 兼容性检查
```bash
# 检查Python环境兼容性
python3 check_compatibility.py
```

## 安装

### 系统依赖

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install poppler-utils tesseract-ocr tesseract-ocr-chi-sim
```

**CentOS 8:**
```bash
sudo dnf install epel-release
sudo dnf install poppler-utils tesseract tesseract-langpack-chi-sim
```

**macOS:**
```bash
brew install poppler tesseract tesseract-lang
```

### Python依赖

```bash
pip install -r requirements.txt
```

## 使用方法

### 基本用法

```bash
# 转换PDF为Word文档
python main.py convert input.pdf

# 转换PDF为可搜索PDF
python main.py convert input.pdf -f searchable-pdf

# 指定输出路径
python main.py convert input.pdf -o output.docx

# 指定OCR引擎
python main.py convert input.pdf -e paddleocr
```

### 批量处理

```bash
# 批量转换多个文件
python main.py batch *.pdf -d ./output

# 批量转换为可搜索PDF
python main.py batch *.pdf -f searchable-pdf -d ./output
```

### 管理命令

```bash
# 查看可用OCR引擎
python main.py engines

# 测试OCR引擎性能
python main.py test

# 查看配置
python main.py config

# 查看版本
python main.py version
```

### 高级选项

```bash
# 详细输出
python main.py -v convert input.pdf

# 静默模式
python main.py -q convert input.pdf

# 使用自定义配置
python main.py -c custom_config.yaml convert input.pdf
```

## 配置

配置文件 `config.yaml` 支持以下选项：

```yaml
# OCR引擎配置
ocr:
  default_engine: "paddleocr"
  engines:
    paddleocr:
      enabled: true
      use_gpu: false
      lang: "ch"
    tesseract:
      enabled: true
      lang: "chi_sim+eng"
    easyocr:
      enabled: true
      lang_list: ["ch_sim", "en"]

# 输出配置
output:
  word_format: "docx"
  preserve_layout: true
  temp_dir: "./temp"
  output_dir: "./output"

# 性能配置
performance:
  max_workers: 4
  batch_size: 5
  enable_gpu: false
```

## 开发

### 项目结构

```
ocr-assistant/
├── main.py                  # 主程序入口
├── config.yaml             # 配置文件
├── requirements.txt         # 依赖列表
├── src/                     # 源代码
│   ├── core/               # 核心模块
│   ├── engines/            # OCR引擎适配器
│   ├── utils/              # 工具模块
│   └── ui/                 # 用户界面
├── tests/                  # 测试文件
├── docs/                   # 文档
├── temp/                   # 临时文件
└── output/                 # 输出文件
```

### 测试

```bash
# 运行测试
python -m pytest tests/

# 测试单个模块
python src/engines/paddleocr_engine.py
```

## 故障排除

### 常见问题

1. **OCR引擎初始化失败**
   - 检查是否安装了对应的依赖包
   - 确认系统依赖是否正确安装

2. **内存不足**
   - 减小配置中的 `batch_size`
   - 启用 `performance.memory_limit`

3. **处理速度慢**
   - 启用GPU加速：`performance.enable_gpu: true`
   - 使用更快的OCR引擎：切换到 `tesseract`

4. **识别准确率低**
   - 使用高精度引擎：`paddleocr`
   - 启用图像预处理：`image.enhance: true`

### 日志查看

```bash
# 查看详细日志
python main.py -v convert input.pdf

# 日志文件位置
tail -f logs/ocr.log
```

## 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 贡献

欢迎贡献代码！请查看 [CONTRIBUTING.md](CONTRIBUTING.md) 了解如何参与项目开发。

## 支持

如果遇到问题或有建议，请：

1. 查看文档和常见问题
2. 搜索已有的 [Issues](https://github.com/your-repo/ocr-assistant/issues)
3. 提交新的 Issue 或 Pull Request

---

**OCR Assistant** - 让文档数字化变得简单！