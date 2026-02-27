#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
错题收割机 v2.0 - 并发收割引擎
包含: Watchdog监听、TaskQueue任务队列、Worker工作线程
"""

import os
import sys
import time
import queue
import threading
import logging
from pathlib import Path
from typing import Set, Optional

# 静音处理
os.environ["GRPC_VERBOSITY"] = "ERROR"
os.environ["GLOG_minloglevel"] = "2"

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileCreatedEvent, FileMovedEvent

from config import get_config, Config
from core import (
    AIClient, Gatekeeper, Parser, FileManager,
    ProcessResult, logger
)


class TaskQueue:
    """任务队列 - Set 去重 + finally 清理保证"""

    def __init__(self):
        self._pending: queue.Queue[Path] = queue.Queue()
        self._seen: Set[str] = set()
        self._lock = threading.Lock()

    def put(self, path: Path) -> bool:
        """添加任务，返回是否为新任务"""
        path_str = str(path.absolute())
        with self._lock:
            if path_str in self._seen:
                return False
            self._seen.add(path_str)
        self._pending.put(path)
        return True

    def get(self, timeout: Optional[float] = None) -> Path:
        """获取任务"""
        return self._pending.get(timeout=timeout)

    def task_done(self) -> None:
        """标记任务完成"""
        self._pending.task_done()

    def cleanup(self, path: Path) -> None:
        """清理已处理任务记录 (必须在 finally 中调用)"""
        path_str = str(path.absolute())
        with self._lock:
            self._seen.discard(path_str)

    def drain(self) -> None:
        """排空队列"""
        while not self._pending.empty():
            try:
                self._pending.get_nowait()
            except queue.Empty:
                break

    @property
    def pending_count(self) -> int:
        """待处理任务数"""
        return self._pending.qsize()


class ScreenshotHandler(FileSystemEventHandler):
    """截图文件事件处理器"""

    def __init__(self, task_queue: TaskQueue, config: Config):
        super().__init__()
        self.task_queue = task_queue
        self.config = config

    def on_created(self, event) -> None:
        """文件创建事件"""
        if event.is_directory:
            return
        path = Path(event.src_path)
        if self._should_process(path):
            self._enqueue(path)

    def on_moved(self, event) -> None:
        """文件移动/重命名事件"""
        if event.is_directory:
            return
        dest_path = Path(event.dest_path) if event.dest_path else None
        if dest_path and self._should_process(dest_path):
            logger.info(f"文件重命名检测: {dest_path.name}")
            self._enqueue(dest_path)

    def _should_process(self, path: Path) -> bool:
        """判断是否应该处理该文件"""
        # 检查扩展名
        if path.suffix.lower() not in self.config.watch.image_extensions:
            return False

        # 检查临时文件模式
        name_lower = path.name.lower()
        for pattern in self.config.watch.temp_patterns:
            if pattern.lower() in name_lower:
                logger.debug(f"跳过临时文件: {path.name}")
                return False

        return True

    def _enqueue(self, path: Path) -> None:
        """将文件加入处理队列"""
        if self.task_queue.put(path):
            logger.info(f"新文件加入队列: {path.name} (队列: {self.task_queue.pending_count})")
        else:
            logger.debug(f"文件已在队列中: {path.name}")


class HarvesterWorker(threading.Thread):
    """单工头工作线程 - daemon=False 保证优雅退出"""

    def __init__(
        self,
        task_queue: TaskQueue,
        ai_client: AIClient,
        gatekeeper: Gatekeeper,
        parser: Parser,
        file_manager: FileManager,
        config: Config
    ):
        super().__init__(daemon=config.concurrency.worker_daemon, name="HarvesterWorker")
        self.task_queue = task_queue
        self.ai_client = ai_client
        self.gatekeeper = gatekeeper
        self.parser = parser
        self.file_manager = file_manager
        self.config = config
        self._stop_event = threading.Event()
        self._current_task: Optional[Path] = None

    def stop(self) -> None:
        """请求停止工作"""
        self._stop_event.set()

    def run(self) -> None:
        """工作主循环"""
        logger.info("工头线程启动")

        while not self._stop_event.is_set():
            try:
                # 获取任务，带超时以检查停止信号
                path = self.task_queue.get(timeout=0.5)
                self._current_task = path

                # 防抖延迟
                time.sleep(self.config.watch.debounce_delay)

                # 文件可能已被删除
                if not path.exists():
                    logger.warning(f"文件防抖后已消失: {path.name}")
                    continue

                self._process_task(path)

            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"工作线程异常: {e}")
                import traceback
                logger.error(traceback.format_exc())
            finally:
                # 清理任务记录 (必须在 finally 中执行)
                if self._current_task:
                    self.task_queue.cleanup(self._current_task)
                    self._current_task = None

        logger.info("工头线程已停止")

    def _process_task(self, path: Path) -> None:
        """处理单个任务"""
        try:
            logger.info(f"开始处理: {path.name}")
            result = self.file_manager.atomic_process(
                path,
                self.ai_client,
                self.gatekeeper,
                self.parser
            )

            if result.success:
                logger.info(f"处理完成: {result.subject} -> {result.markdown_path.name}")
            else:
                logger.warning(f"处理失败: {path.name} - {result.error_message}")

        except Exception as e:
            logger.error(f"任务处理异常: {path.name} - {e}")
            import traceback
            logger.error(traceback.format_exc())


class HarvesterEngine:
    """收割引擎 - 协调监听、队列和工作线程"""

    def __init__(self, config: Config):
        self.config = config
        self.task_queue = TaskQueue()
        self.observer: Optional[Observer] = None
        self.worker: Optional[HarvesterWorker] = None

        # 初始化核心组件
        self.ai_client = AIClient(config)
        self.gatekeeper = Gatekeeper(self.ai_client, config)
        self.parser = Parser(self.ai_client, config)
        self.file_manager = FileManager(config)

    def start(self) -> None:
        """启动收割引擎"""
        logger.info("启动收割引擎...")

        # 设置监听器
        event_handler = ScreenshotHandler(self.task_queue, self.config)
        self.observer = Observer()
        self.observer.schedule(
            event_handler,
            str(self.config.paths.watch_dir),
            recursive=False
        )

        # 启动工作线程
        self.worker = HarvesterWorker(
            self.task_queue,
            self.ai_client,
            self.gatekeeper,
            self.parser,
            self.file_manager,
            self.config
        )

        # 启动监听
        self.observer.start()
        self.worker.start()

        logger.info("收割引擎已启动")
        logger.info(f"监听目录: {self.config.paths.watch_dir}")
        logger.info(f"模型: {self.config.model.model_name}")

    def scan_existing(self) -> None:
        """扫描并处理现有文件"""
        logger.info("扫描现有文件...")
        count = 0

        try:
            # 使用 os.listdir() 替代 Path.iterdir() 避免 macOS TCC 权限限制
            watch_path = str(self.config.paths.watch_dir)
            for name in os.listdir(watch_path):
                path = self.config.paths.watch_dir / name
                if path.is_file():
                    ext = path.suffix.lower()
                    if ext in self.config.watch.image_extensions:
                        name_lower = name.lower()
                        is_temp = any(
                            p.lower() in name_lower
                            for p in self.config.watch.temp_patterns
                        )
                        if not is_temp:
                            self.task_queue.put(path)
                            count += 1
        except PermissionError as e:
            logger.warning(f"无权限扫描目录: {e}")

        if count > 0:
            logger.info(f"发现 {count} 个待处理文件")
        else:
            logger.info("没有待处理的现有文件")

    def stop(self, timeout: Optional[float] = None) -> None:
        """停止收割引擎（优雅退出）"""
        logger.info("停止收割引擎...")
        timeout = timeout or self.config.concurrency.shutdown_timeout

        # 停止工作线程
        if self.worker:
            self.worker.stop()
            self.worker.join(timeout=timeout)
            if self.worker.is_alive():
                logger.warning("工作线程未在超时时间内停止")

        # 停止监听
        if self.observer:
            self.observer.stop()
            self.observer.join(timeout=5.0)

        # 排空队列
        self.task_queue.drain()

        logger.info("收割引擎已停止")

    @property
    def is_running(self) -> bool:
        """检查是否正在运行"""
        return (
            self.worker is not None
            and self.worker.is_alive()
            and self.observer is not None
            and self.observer.is_alive()
        )
