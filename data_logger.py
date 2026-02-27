import os
import csv
from datetime import datetime

# 定义日志文件存放在 Obsidian 根目录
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
    except Exception as e:
        # 即使写入失败，也只在后台静默报错，绝不阻断主程序
        print(f"\n[系统提示] 日志模块未命中: {e}")
