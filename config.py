#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
错题收割机 v2.0 - 配置基座
纯 Python dataclass 配置，无外部配置文件依赖
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Set, Optional
import os


@dataclass(frozen=True)
class Paths:
    """文件路径配置"""
    watch_dir: Path = field(default_factory=lambda: Path.home() / "Downloads/错题收割盒")
    vault_root: Path = field(default_factory=lambda: Path.home() / "Documents/Obsidian Vault")
    markdown_dir: str = "60_Error_Log"
    attachments_dir: str = "90_Attachments"
    failed_dir: str = "90_Attachments/废案"

    @property
    def full_markdown_path(self) -> Path:
        return self.vault_root / self.markdown_dir

    @property
    def full_attachments_path(self) -> Path:
        return self.vault_root / self.attachments_dir

    @property
    def full_failed_path(self) -> Path:
        return self.vault_root / self.failed_dir


@dataclass(frozen=True)
class ModelConfig:
    """AI 模型配置"""
    model_name: str = "gemini-2.5-flash"
    api_key_env: str = "GEMINI_API_KEY"
    max_retries: int = 3
    retry_delay: float = 2.0
    timeout: float = 30.0

    @property
    def api_key(self) -> str:
        # 安全：仅从环境变量读取，不提供 fallback
        # 未设置时返回空字符串，由 main.py 的 validate_api_key 拦截
        return os.environ.get(self.api_key_env, "")


@dataclass(frozen=True)
class WatchConfig:
    """文件监听配置"""
    image_extensions: Set[str] = field(default_factory=lambda: {'.png', '.jpg', '.jpeg', '.PNG', '.JPG', '.JPEG'})
    debounce_delay: float = 1.5
    temp_patterns: Set[str] = field(default_factory=lambda: {'temp_', 'tmp_', 'Screen Shot'})


@dataclass(frozen=True)
class ConcurrencyConfig:
    """并发配置"""
    worker_daemon: bool = False  # 工作线程非守护模式，确保优雅退出
    shutdown_timeout: float = 30.0  # 优雅退出超时（秒）
    max_workers: int = 1  # 单工头模式


@dataclass(frozen=True)
class PromptConfig:
    """提示词配置"""
    gatekeeper: str = """判断图片中是否包含真实的工程类考试（一建机电、注册电气）的题目或资料。
第一步：客观描述你看到了什么
第二步：在最后一行严格输出 [允许放行] 或 [直接拦截]
警告：非学习内容（软件界面、桌面、风景）必须拦截！"""

    parser_template: str = """你是一个工程考试助教。请 OCR 截图并转为 Obsidian Markdown。

OCR铁律：逐字提取，不许脑补，看不清用[看不清]代替。

YAML Frontmatter（严格遵守格式）:
---
status: 学习中
exam: 一建机电
error_type: 概念混淆
date: {TODAYS_DATE}
---

图片引用约束：必须严格使用下面的占位符，不要修改任何字符:
![[{{IMAGE_FILENAME}}]]

如果违反此约束，整个输出将无效。

# 题目：[标题]
**原题截图：**
![[{{IMAGE_FILENAME}}]]
**题干：**
[OCR提取]
**选项：**
[OCR提取]
---
> [!danger] 错误复盘
> **我的错解：**
>
> **错因剖析：**
>
---
**正确解析：**
[提取解析]
**知识溯源：**
来源: [[[核心知识点]]]"""


@dataclass
class Config:
    """统一配置入口"""
    paths: Paths = field(default_factory=Paths)
    model: ModelConfig = field(default_factory=ModelConfig)
    watch: WatchConfig = field(default_factory=WatchConfig)
    concurrency: ConcurrencyConfig = field(default_factory=ConcurrencyConfig)
    prompts: PromptConfig = field(default_factory=PromptConfig)

    def validate_directories(self) -> None:
        """验证并创建必要目录"""
        self.paths.full_markdown_path.mkdir(parents=True, exist_ok=True)
        self.paths.full_attachments_path.mkdir(parents=True, exist_ok=True)
        self.paths.full_failed_path.mkdir(parents=True, exist_ok=True)
        self.paths.watch_dir.mkdir(parents=True, exist_ok=True)


# 全局配置单例
_config: Optional[Config] = None


def get_config() -> Config:
    """获取全局配置实例"""
    global _config
    if _config is None:
        _config = Config()
        _config.validate_directories()
    return _config
