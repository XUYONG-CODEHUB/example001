# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

基于 PyQt5 的桌面聊天界面，现代暗色主题。用户消息右对齐蓝紫渐变气泡，LLM 消息左对齐深色气泡，带阴影和淡入动画。

## 命令

```bash
pip install -r requirements.txt   # 安装依赖
python chat_window.py             # 启动应用
```

## 代码架构

单文件应用 `chat_window.py`，包含三个类：

### AvatarWidget (QWidget)
圆形头像，通过 `paintEvent` 绘制纯色圆形 + 居中字母，固定 36×36。

### ChatBubble (QFrame)
消息气泡：
- `paintEvent` 绘制背景 — 用户侧对角蓝紫线性渐变，LLM 侧纯色 `#2A2A40`
- `QGraphicsDropShadowEffect` 提供阴影 (blur=18, offset=3px)
- 内部 QLabel 显示文本，`Qt.PlainText` 格式，14px 圆角
- `set_label_width()` / `max_width_for()` 响应窗口缩放

### ChatWindow (QWidget)
主窗口，垂直三区域布局：

| 区域 | 实现 |
|------|------|
| 顶部状态栏 | 固定 54px，包含 AI 头像 + 标题 + 绿色在线状态点 |
| 消息滚动区 | QScrollArea → `_msg_container`，每条消息是一个 `row_wrapper`(QWidget) → 含 `QGraphicsOpacityEffect` 用于 320ms 淡入动画；row 内部按 is_user 排列 avatar + body(名称/气泡/时间) |
| 输入面板 | QFrame，含 toolbar 装饰行(😊📎🖼) + QTextEdit + 圆形发送按钮；eventFilter 拦截 Enter 发送 |

### 关键设计点
- 品牌色统一定义在 `THEME` 字典中，全局引用
- `MAX_INPUT_CHARS = 10_000` 截断超长输入
- `rangeChanged` 信号驱动自动滚底（无竞态）
- `closeEvent` + `_active` 标志防止 timer 在销毁后触发
- `_simulate_reply()` 独立方法，替换 API 时只改一处
- `from __future__ import annotations` 兼容 3.8+
- 字体 Windows 用 Microsoft YaHei，其他平台用系统默认
