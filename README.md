![Python](https://img.shields.io/badge/Python-3.8+-blue?logo=python&logoColor=white)
![HTML](https://img.shields.io/badge/HTML-83.2%25-orange?logo=html5&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow)

# 文本字符查找工具

本地文本字符查找工具，显示出现次数和位置，双击即用。

## 功能
- 统计指定字符在文本中的出现次数
- 标记所有匹配位置（Python + HTML 实现）
- 本地运行，双击启动面板即可打开浏览器使用

## 文件结构
- `启动面板.bat`：一键启动脚本（自动运行 Python 并打开浏览器）
- `server.py`：本地服务
- `finder.py` / `extract.py`：核心查找与处理逻辑
- `index.html` / `python-finder-panel.html`：前端展示页面
- `实机演示.png`：效果截图

## 使用方法
1. 确保电脑已配置 Python 环境（命令行输入 `python --version` 可验证）
2. 将以上文件放在同一文件夹中
3. 双击 `启动面板.bat`
4. 浏览器自动打开页面后，粘贴文本 → 输入要查找的字符 → 点击搜索

## 技术栈
Python（后端统计） + HTML/CSS/JS（前端展示）

# 直接下载  文本字符查找工具.zip  解压即可使用
![实机演示](实机演示.png)
