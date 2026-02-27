# 错题收割机 - 项目进度存档

**更新时间**: 2026-02-24
**当前版本**: v1.3 (YAML 修复版)

---

## ✅ 已完成 (Completed)

### Bug 修复批次 (2026-02-24)
| 问题 | 修复方案 | 状态 |
|------|---------|------|
| YAML 方括号残留 | Prompt 明确禁止 + 正则后处理 | ✅ |
| `exam: [一建机电/注册电气]` | 改为 `exam: 一建机电` | ✅ |
| `date: [YYYY-MM-DD]` | 动态注入 `{TODAYS_DATE}` | ✅ |
| 图片引用错误 | 强化约束 + "输出无效"威胁 | ✅ |

### 核心功能 (已有)
- 文件监听 (watchdog)
- Gemini 2.5 Flash OCR
- Gatekeeper 内容过滤
- 原子操作处理
- CSV 打点记录

---

## 📋 待实现 (Backlog)

### 1. extract_mistakes.py - 错题冲刺卷生成器
```python
# 功能：扫描 60_Error_Log，生成 Smart_Mistakes.md
# 特性：去重、区间合并、双向链接
# 命令：update-mistakes
```

### 2. ai_examiner.py - AI 考官系统
```python
# 功能：终端交互式抽查
# 特性：答对后自动更新 status -> 已归档
# 命令：python3 ~/my_first_script/ai_examiner.py
```

### 3. Dashboard Dataview 修复
```dataview
# 待验证：WHERE exam = "一建机电" 是否正常工作
# 待添加：错题热力图、知识点薄弱区分析
```

---

## 🔧 系统路径

| 组件 | 路径 |
|------|------|
| 主脚本 | `/Users/quzhen/my_first_script/error_question_harvester.py` |
| 监听目录 | `/Users/quzhen/Downloads/错题收割盒/` |
| 输出目录 | `/Users/quzhen/Documents/Obsidian Vault/60_Error_Log/` |
| 附件目录 | `/Users/quzhen/Documents/Obsidian Vault/90_Attachments/` |
| 日志文件 | `/Users/quzhen/my_first_script/harvester.log` |
| CSV 记录 | `/Users/quzhen/Documents/Obsidian Vault/study_metrics.csv` |

---

## 🚀 快速命令

```bash
# 启动/重启（推荐方式）
./restart_harvester.sh

# 或者使用 LaunchAgent 直接控制
launchctl start com.user.errorharvester
launchctl stop com.user.errorharvester
launchctl list | grep errorharvester

# 查看实时日志
tail -f ~/my_first_script/errorharvester.log
tail -f ~/my_first_script/data_logger.log

# 检查运行状态
ps aux | grep "main.py" | grep -v grep
launchctl list | grep errorharvester
```

**注意：** LaunchAgent 已配置开机自启，无需手动启动。`./restart_harvester.sh` 用于手动重启服务。

---

## 📝 Claude 恢复关键词

"错题收割" "harvester" "error_question_harvester.py" "plan.md"
