# 错题收割机 (Error Harvester)

> 🚀 自动化错题录入与智能学习管理系统
>
> 基于 macOS + Obsidian + AI 构建的工程类考试学习助手

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-macOS-lightgrey.svg)](https://www.apple.com/macos/)

---

## ✨ 特性

- **📸 自动截图识别**: 拖图即录，AI 自动 OCR 生成结构化笔记
- **🛡️ 智能内容过滤**: 视觉守门人自动拦截非学习内容
- **📊 状态追踪**: YAML 状态机管理学习进度
- **🤖 AI 考官**: 随机抽题测试，自动更新掌握状态
- **🔗 知识溯源**: 双链语法构建知识网络
- **⚡️ 后台常驻**: LaunchAgent 开机自启，无感运行

---

## 📸 效果演示

```
用户截图 ──▶ 拖入收割盒 ──▶ 30秒自动处理 ──▶ 结构化笔记
```

**生成的 Markdown 笔记**:

```markdown
---
status: 学习中
exam: 一建机电
error_type: 概念混淆
date: 2026-02-27
---

# 题目：21、【单选】下列起重机试验和试吊不正确的是（
**原题截图：**
![[20260227171336_截屏.png]]
**题干：**
21、【单选】下列起重机试验和试吊不正确的是（
**选项：**
A 对新设计制作的桅杆等吊装机械...
---
> [!danger] 错误复盘
> **我的错解：** A
> **错因剖析：**
>
---
**正确解析：**
P44 5)试验和试吊 在重大的设备吊装前...
**知识溯源：**
来源: [[[核心知识点]]]
```

---

## 🛠️ 安装

### 环境要求

- macOS 13+ (Apple Silicon 推荐)
- Python 3.11+
- Google Gemini API Key

### 快速开始

```bash
# 1. 克隆项目
git clone https://github.com/qz/error-harvester.git
cd error-harvester

# 2. 创建虚拟环境
python3.13 -m venv venv313
source venv313/bin/activate

# 3. 安装依赖
pip install -r requirements.txt

# 4. 配置 API Key
export GEMINI_API_KEY='your-api-key'

# 5. 启动服务
python main.py
```

---

## 📖 使用说明

### 日常使用

1. 截图（学习资料）
2. 保存到 `~/Downloads/错题收割盒/`
3. 等待 30 秒
4. 完成！Markdown 自动生成到 `~/Documents/Obsidian Vault/60_Error_Log/`

### AI 考官（可选功能）

```bash
python archive_v1/ai_examiner.py
```

交互式抽题测试，掌握后自动归档。

---

## 📁 项目结构

```
error-harvester/
├── config.py              # 配置基座
├── core.py                # 业务核心
├── harvester.py           # 并发引擎
├── main.py                # 统一入口
├── data_logger.py         # 日志模块
├── venv313/               # 虚拟环境
├── archive_v1.zip.backup  # v1.4 备份
└── README.md              # 本文件
```

---

## 🔧 配置

### API Key

获取 Gemini API Key: https://makersuite.google.com/app/apikey

### 路径配置

编辑 `config.py`:

```python
@dataclass(frozen=True)
class Paths:
    watch_dir: Path = Path.home() / "Downloads/错题收割盒"
    vault_root: Path = Path.home() / "Documents/Obsidian Vault"
```

### Prompt 自定义

修改 `PromptConfig` 类中的 `gatekeeper` 和 `parser_template`。

---

## 🚀 部署

### LaunchAgent (开机自启)

```bash
# 修改 plist 中的路径
nano ~/Library/LaunchAgents/com.user.errorharvester.plist

# 加载服务
launchctl load ~/Library/LaunchAgents/com.user.errorharvester.plist

# 启动服务
launchctl start com.user.errorharvester
```

---

## 📊 Obsidian 集成

### 推荐插件

- **Dataview**: 错题看板
- **Omnisearch**: 全局搜索
- **Advanced Tables**: 表格美化

### 目录结构

```
Obsidian Vault/
├── 20_Atomic_Notes/       # 原子笔记
├── 60_Error_Log/          # 错题日志
│   ├── 机电实务/
│   └── 电气工程/
├── 90_Attachments/        # 附件
└── 99_System/             # 系统文档
```

---

## 🤝 贡献

欢迎贡献代码！

1. Fork 本项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

---

## 📝 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件

---

## 🙏 致谢

- [Google Gemini](https://gemini.google.com/) - 强大的 AI 能力
- [Obsidian](https://obsidian.md/) - 优秀的笔记工具
- [Watchdog](https://python-watchdog.readthedocs.io/) - 可靠的文件监听

---

## 📮 联系

- Issue: [GitHub Issues](https://github.com/qz/error-harvester/issues)
- Email: qz@example.com

---

**⭐ 如果这个项目对你有帮助，请给个 Star！**
