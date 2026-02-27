#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
错题收割机 v2.0 - 核心业务逻辑
包含: Gatekeeper、Parser、AIClient、FileManager
"""

import os
import re
import shutil
import time
import logging
import threading
from datetime import datetime
from pathlib import Path
from typing import Optional, Tuple
from dataclasses import dataclass

from PIL import Image
from google import genai

from config import get_config, Config
from data_logger import record_session


# 日志配置
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger('ErrorHarvester')


@dataclass
class ProcessResult:
    """处理结果"""
    success: bool
    markdown_path: Optional[Path] = None
    image_path: Optional[Path] = None
    subject: str = "未分类"
    error_message: Optional[str] = None


class AIClient:
    """AI 客户端 - 使用 google.genai SDK"""

    def __init__(self, config: Config):
        self.config = config
        self._lock = threading.Lock()
        try:
            # google.genai SDK 不需要 configure，直接传入 api_key
            self.client = genai.Client(api_key=config.model.api_key)
        except Exception as e:
            logger.error(f"AI 客户端初始化失败: {e}")
            raise

    def generate_content(self, prompt: str, image: Image.Image) -> str:
        """生成内容（带重试机制）"""
        with self._lock:
            for attempt in range(self.config.model.max_retries):
                try:
                    logger.info(f"API 调用尝试 {attempt + 1}/{self.config.model.max_retries}")
                    response = self.client.models.generate_content(
                        model=self.config.model.model_name,
                        contents=[prompt, image]
                    )
                    logger.info("API 响应成功")
                    return response.text
                except Exception as e:
                    logger.warning(f"API 调用失败 (尝试 {attempt + 1}/{self.config.model.max_retries}): {e}")
                    if attempt < self.config.model.max_retries - 1:
                        time.sleep(self.config.model.retry_delay)
            raise Exception(f"AI API 响应失败，已达最大重试次数")


class Gatekeeper:
    """内容守门人 - 验证是否为有效的学习内容"""

    def __init__(self, ai_client: AIClient, config: Config):
        self.ai_client = ai_client
        self.config = config

    def is_valid_content(self, image: Image.Image) -> bool:
        """验证图片是否包含有效的考试题目"""
        try:
            result = self.ai_client.generate_content(self.config.prompts.gatekeeper, image)
            return "[允许放行]" in result
        except Exception as e:
            logger.error(f"守门人验证失败: {e}")
            return False


class Parser:
    """内容解析器 - OCR 和 Markdown 生成"""

    def __init__(self, ai_client: AIClient, config: Config):
        self.ai_client = ai_client
        self.config = config

    def parse_image(self, image: Image.Image, image_filename: str) -> str:
        """解析图片为 Markdown"""
        today_date = datetime.now().strftime('%Y-%m-%d')
        prompt = self.config.prompts.parser_template.replace("{TODAYS_DATE}", today_date)

        raw_md = self.ai_client.generate_content(prompt, image)
        return self._clean_markdown(raw_md, image_filename, today_date)

    def _clean_markdown(self, raw_md: str, image_filename: str, today_date: str) -> str:
        """清理 Markdown 格式"""
        # 替换图片占位符
        cleaned = raw_md.replace("{{IMAGE_FILENAME}}", image_filename)

        # 去除可能的代码块包裹
        cleaned = cleaned.strip()
        if cleaned.startswith('```markdown'):
            cleaned = cleaned[11:]
        elif cleaned.startswith('```'):
            cleaned = cleaned[3:]
        if cleaned.endswith('```'):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()

        # 修复 YAML 格式
        cleaned = re.sub(r'exam:\s*\[([^\]]+)\]', r'exam: \1', cleaned)
        cleaned = re.sub(r'error_type:\s*\[([^\]]+)\]', r'error_type: \1', cleaned)
        cleaned = re.sub(r'date:\s*\[YYYY-MM-DD\]', f'date: {today_date}', cleaned)
        cleaned = re.sub(r'date:\s*\[([^\]]+)\]', r'date: \1', cleaned)

        return cleaned

    def extract_subject(self, markdown: str) -> str:
        """从 Markdown 中提取科目"""
        if "一建机电" in markdown:
            return "机电实务"
        elif "注册电气" in markdown:
            return "电气工程"
        return "未分类"


class FileManager:
    """文件管理器 - 原子性文件操作"""

    def __init__(self, config: Config):
        self.config = config

    def move_to_failed(self, source: Path) -> Path:
        """移动文件到废案目录"""
        dest = self.config.paths.full_failed_path / source.name
        counter = 1
        while dest.exists():
            stem = source.stem
            suffix = source.suffix
            dest = self.config.paths.full_failed_path / f"{stem}_{counter}{suffix}"
            counter += 1
        shutil.move(str(source), str(dest))
        return dest

    def move_image(self, source: Path, fid: str) -> Path:
        """移动图片到附件目录"""
        new_name = f"{fid}_{source.name}"
        dest = self.config.paths.full_attachments_path / new_name
        shutil.move(str(source), str(dest))
        return dest

    def save_markdown(self, content: str, subject: str, fid: str) -> Path:
        """保存 Markdown 文件"""
        subject_dir = self.config.paths.full_markdown_path / subject
        subject_dir.mkdir(parents=True, exist_ok=True)

        filename = f"错题_{fid}.md"
        filepath = subject_dir / filename

        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)

        return filepath

    def atomic_process(
        self,
        image_path: Path,
        ai_client: AIClient,
        gatekeeper: Gatekeeper,
        parser: Parser
    ) -> ProcessResult:
        """原子性处理单个图片文件"""
        fid = datetime.now().strftime('%Y%m%d%H%M%S')

        try:
            # 1. 加载图片
            with Image.open(image_path) as img:
                # 2. 守门人验证
                if not gatekeeper.is_valid_content(img):
                    logger.info(f"拦截非学习图片: {image_path.name}")
                    dest = self.move_to_failed(image_path)
                    logger.info(f"已移至废案: {dest.name}")
                    return ProcessResult(
                        success=False,
                        error_message="未通过守门人验证"
                    )

                # 3. 解析内容
                image_filename = f"{fid}_{image_path.name}"
                markdown = parser.parse_image(img, image_filename)

            # 4. 提取科目
            subject = parser.extract_subject(markdown)

            # 5. 移动图片
            img_dest = self.move_image(image_path, fid)
            logger.info(f"移动图片: {img_dest.name}")

            # 6. 保存 Markdown
            md_path = self.save_markdown(markdown, subject, fid)
            logger.info(f"保存 Markdown: {md_path}")

            # 7. 记录 CSV 日志
            record_session(
                note_name=md_path.name,
                model_name=self.config.model.model_name,
                is_mastered_input=False,
                subject=subject,
                action_type="Capture"
            )

            return ProcessResult(
                success=True,
                markdown_path=md_path,
                image_path=img_dest,
                subject=subject
            )

        except Exception as e:
            logger.error(f"处理失败: {image_path.name} - {e}")
            import traceback
            logger.error(traceback.format_exc())
            return ProcessResult(
                success=False,
                error_message=str(e)
            )
