#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
错题收割机 v2.0 - 统一入口
优雅退出: SIGINT捕获 + 30秒超时保护
"""

import os
import sys
import signal
import logging
from pathlib import Path

from config import get_config, Config
from harvester import HarvesterEngine, logger


class GracefulShutdown:
    """优雅退出控制器"""

    def __init__(self, engine: HarvesterEngine, config: Config):
        self.engine = engine
        self.config = config
        self.shutdown_requested = False

    def __call__(self, signum, frame):
        """信号处理函数"""
        if self.shutdown_requested:
            # 第二次 Ctrl+C，强制退出
            logger.warning("强制退出")
            sys.exit(1)

        self.shutdown_requested = True
        logger.info("收到停止信号，正在优雅退出...")
        self.engine.stop(timeout=self.config.concurrency.shutdown_timeout)
        sys.exit(0)


def print_banner(config: Config) -> None:
    """打印启动横幅"""
    print("=" * 60)
    print("错题收割机 v2.0")
    print("=" * 60)
    print(f"监听目录: {config.paths.watch_dir}")
    print(f"Markdown:  {config.paths.full_markdown_path}")
    print(f"附件:      {config.paths.full_attachments_path}")
    print(f"模型:      {config.model.model_name}")
    print("=" * 60)


def validate_api_key(config: Config) -> bool:
    """验证 API Key"""
    if not config.model.api_key:
        logger.error("未设置 GEMINI_API_KEY 环境变量")
        logger.error("请设置: export GEMINI_API_KEY='your-api-key'")
        return False
    return True


def main() -> int:
    """主入口"""
    # 行缓冲输出
    sys.stdout.reconfigure(line_buffering=True)

    # 加载配置
    config = get_config()

    # 验证 API Key
    if not validate_api_key(config):
        return 1

    # 打印横幅
    print_banner(config)

    # 创建收割引擎
    try:
        engine = HarvesterEngine(config)
    except Exception as e:
        logger.error(f"引擎初始化失败: {e}")
        return 1

    # 设置优雅退出
    shutdown = GracefulShutdown(engine, config)
    signal.signal(signal.SIGINT, shutdown)

    # 扫描现有文件
    engine.scan_existing()

    # 启动引擎
    engine.start()

    # 主循环
    try:
        logger.info("等待图片放入监听目录...")
        logger.info("按 Ctrl+C 停止")
        while engine.is_running:
            import time
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        if engine.is_running:
            engine.stop()

    logger.info("程序已退出")
    return 0


if __name__ == "__main__":
    sys.exit(main())
