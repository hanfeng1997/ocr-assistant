"""
命令行界面
提供友好的命令行交互界面
"""

import click
import logging
import sys
from pathlib import Path
from typing import List, Optional

from ..core.controller import OCRController
from ..utils.config_manager import ConfigManager, get_config


def setup_logging(level: str = "INFO") -> None:
    """设置日志配置"""
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )


def print_progress(page_num: int, total_pages: int, progress: float) -> None:
    """打印进度信息"""
    bar_length = 50
    filled_length = int(bar_length * progress // 100)
    bar = '█' * filled_length + '-' * (bar_length - filled_length)
    print(f'\r页面 {page_num}/{total_pages} |{bar}| {progress:.1f}%', end='', flush=True)


@click.group()
@click.option('--config', '-c', help='配置文件路径')
@click.option('--verbose', '-v', is_flag=True, help='详细输出')
@click.option('--quiet', '-q', is_flag=True, help='静默模式')
@click.pass_context
def cli(ctx, config, verbose, quiet):
    """OCR Assistant - 本地化PDF文档OCR转换工具"""
    ctx.ensure_object(dict)

    # 设置日志级别
    if quiet:
        log_level = "ERROR"
    elif verbose:
        log_level = "DEBUG"
    else:
        log_level = "INFO"

    setup_logging(log_level)

    # 加载配置
    ctx.obj['config_path'] = config
    if config:
        get_config(config)


@cli.command()
@click.argument('input_file', type=click.Path(exists=True))
@click.option('--output', '-o', help='输出文件路径')
@click.option('--ocr-engine', '-e', help='指定OCR引擎')
@click.option('--output-format', '-f', type=click.Choice(['docx', 'searchable-pdf']),
              default='docx', help='输出格式')
@click.pass_context
def convert(ctx, input_file, output, ocr_engine, output_format):
    """转换PDF文件为Word文档或可搜索PDF"""
    try:
        with OCRController(ctx.obj.get('config_path')) as controller:
            # 初始化OCR引擎
            click.echo("正在初始化OCR引擎...")
            init_results = controller.initialize_ocr_engines()

            # 显示引擎初始化结果
            available_engines = []
            for engine, success in init_results.items():
                status = "✓" if success else "✗"
                click.echo(f"  {status} {engine}")
                if success:
                    available_engines.append(engine)

            if not available_engines:
                click.echo("错误: 没有可用的OCR引擎", err=True)
                sys.exit(1)

            # 设置OCR引擎
            if ocr_engine:
                if ocr_engine not in available_engines:
                    click.echo(f"错误: OCR引擎 '{ocr_engine}' 不可用", err=True)
                    click.echo(f"可用引擎: {', '.join(available_engines)}")
                    sys.exit(1)
                controller.set_ocr_engine(ocr_engine)

            # 显示当前引擎
            current_engine = controller.ocr_manager.get_current_engine()
            click.echo(f"使用OCR引擎: {current_engine}")

            # 开始转换
            click.echo(f"正在转换: {input_file}")

            if output_format == 'docx':
                success = controller.convert_to_word(
                    input_file, output, ocr_engine, print_progress
                )
            else:
                success = controller.convert_to_searchable_pdf(
                    input_file, output, ocr_engine, print_progress
                )

            print()  # 换行

            if success:
                click.echo("✓ 转换完成", color=True)
            else:
                click.echo("✗ 转换失败", err=True)
                sys.exit(1)

    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.argument('input_files', nargs=-1, required=True, type=click.Path(exists=True))
@click.option('--output-dir', '-d', help='输出目录')
@click.option('--ocr-engine', '-e', help='指定OCR引擎')
@click.option('--output-format', '-f', type=click.Choice(['docx', 'searchable-pdf']),
              default='docx', help='输出格式')
@click.pass_context
def batch(ctx, input_files, output_dir, ocr_engine, output_format):
    """批量转换多个PDF文件"""
    try:
        with OCRController(ctx.obj.get('config_path')) as controller:
            # 初始化OCR引擎
            click.echo("正在初始化OCR引擎...")
            init_results = controller.initialize_ocr_engines()

            available_engines = [engine for engine, success in init_results.items() if success]

            if not available_engines:
                click.echo("错误: 没有可用的OCR引擎", err=True)
                sys.exit(1)

            # 设置OCR引擎
            if ocr_engine and ocr_engine not in available_engines:
                click.echo(f"错误: OCR引擎 '{ocr_engine}' 不可用", err=True)
                sys.exit(1)

            # 执行批量处理
            click.echo(f"开始批量处理 {len(input_files)} 个文件...")
            results = controller.batch_process(
                list(input_files), output_format, ocr_engine, output_dir
            )

            # 显示结果
            success_count = sum(results.values())
            click.echo(f"\n批量处理完成: {success_count}/{len(input_files)} 成功")

            for file_path, success in results.items():
                status = "✓" if success else "✗"
                click.echo(f"  {status} {Path(file_path).name}")

    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.pass_context
def engines(ctx):
    """列出可用的OCR引擎"""
    try:
        with OCRController(ctx.obj.get('config_path')) as controller:
            init_results = controller.initialize_ocr_engines()
            engines_info = controller.get_ocr_engines_info()

            click.echo("OCR引擎信息:")
            click.echo("=" * 50)

            for engine_name, info in engines_info.items():
                status = "可用" if init_results.get(engine_name, False) else "不可用"
                click.echo(f"\n引擎: {engine_name}")
                click.echo(f"状态: {status}")
                click.echo(f"支持语言: {', '.join(info.get('supported_languages', []))}")

    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option('--engine', '-e', help='测试指定的OCR引擎')
@click.pass_context
def test(ctx, engine):
    """测试OCR引擎性能"""
    try:
        import numpy as np
        import cv2

        # 创建测试图像
        test_image = np.ones((200, 400, 3), dtype=np.uint8) * 255
        cv2.putText(test_image, 'OCR Engine Test', (50, 50),
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
        cv2.putText(test_image, 'OCR引擎测试', (50, 120),
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)

        with OCRController(ctx.obj.get('config_path')) as controller:
            init_results = controller.initialize_ocr_engines()

            if engine:
                if engine not in init_results or not init_results[engine]:
                    click.echo(f"错误: OCR引擎 '{engine}' 不可用", err=True)
                    sys.exit(1)

                # 测试指定引擎
                controller.set_ocr_engine(engine)
                click.echo(f"测试引擎: {engine}")

                results = controller.ocr_manager.recognize(test_image)
                click.echo(f"识别结果数量: {len(results)}")

                for result in results:
                    click.echo(f"  文本: '{result.text}'")
                    click.echo(f"  置信度: {result.confidence:.3f}")

            else:
                # 基准测试所有引擎
                click.echo("开始基准测试...")
                benchmark_results = controller.ocr_manager.benchmark_engines(test_image)

                click.echo("\n基准测试结果:")
                click.echo("=" * 60)

                for engine_name, result in benchmark_results.items():
                    click.echo(f"\n引擎: {engine_name}")
                    if result.get('success', False):
                        click.echo(f"  处理时间: {result['processing_time']:.2f}秒")
                        click.echo(f"  识别数量: {result['result_count']}")
                        click.echo(f"  平均置信度: {result['average_confidence']:.3f}")
                        click.echo(f"  文本长度: {result['total_text_length']}")
                    else:
                        click.echo(f"  错误: {result.get('error', '未知错误')}")

    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.pass_context
def config(ctx):
    """显示当前配置"""
    try:
        config_manager = ConfigManager(ctx.obj.get('config_path'))
        click.echo("当前配置:")
        click.echo("=" * 40)
        click.echo(str(config_manager))

        # 验证配置
        errors = config_manager.validate_config()
        if errors:
            click.echo("\n配置验证错误:")
            for error in errors:
                click.echo(f"  ✗ {error}", err=True)
        else:
            click.echo("\n✓ 配置验证通过")

    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        sys.exit(1)


@cli.command()
def version():
    """显示版本信息"""
    click.echo("OCR Assistant v1.0.0")
    click.echo("本地化PDF文档OCR转换工具")
    click.echo("支持多种OCR引擎和输出格式")


if __name__ == '__main__':
    cli()