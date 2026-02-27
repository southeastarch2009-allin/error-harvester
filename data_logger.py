import os
import csv
import logging
from datetime import datetime

# 配置独立日志器，避免循环导入
logger = logging.getLogger('DataLogger')
logger.setLevel(logging.INFO)

# 配置文件处理器 - 写入专门的 CSV 日志文件
csv_log_file = os.path.expanduser("~/my_first_script/data_logger.log")
csv_handler = logging.FileHandler(csv_log_file)
csv_handler.setLevel(logging.INFO)
csv_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
logger.addHandler(csv_handler)

# 定义 CSV 文件存放在 Obsidian 根目录
LOG_FILE = os.path.expanduser("~/Documents/Obsidian Vault/study_metrics.csv")

# 统一的 CSV 表头格式
CSV_HEADERS = ['Timestamp', 'Note_File', 'Subject', 'Action_Type', 'Model_Used', 'Mastered_Status']

def record_session(note_name, model_name, is_mastered_input, subject="未知科目", action_type="Review"):
    """
    接收主程序传来的信号，安全地写入 CSV 日志。

    Args:
        note_name: 笔记文件名
        model_name: 使用的 AI 模型
        is_mastered_input: 是否掌握 ('y'/'n' 或布尔值)
        subject: 科目名称 (从 YAML exam: 提取，默认"未知科目")
        action_type: 动作类型 ("Capture" 收录 / "Review" 复习)
    """
    try:
        # 归一化掌握状态
        if isinstance(is_mastered_input, bool):
            mastered_status = 'Yes' if is_mastered_input else 'No'
        else:
            mastered_status = 'Yes' if str(is_mastered_input).lower() == 'y' else 'No'

        # 归一化动作类型
        action_type = 'Capture' if action_type == 'Capture' else 'Review'

        file_exists = os.path.isfile(LOG_FILE)

        with open(LOG_FILE, 'a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            if not file_exists:
                writer.writerow(CSV_HEADERS)

            writer.writerow([
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                note_name,
                subject,
                action_type,
                model_name,
                mastered_status
            ])

        logger.info(f"记录学习日志: {note_name} | {subject} | {action_type} | {mastered_status}")

    except Exception as e:
        # 写入失败时记录到日志文件，不阻断主程序
        logger.error(f"CSV 日志写入失败: {e}")
