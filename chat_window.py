"""
LLM 聊天消息窗 — 现代暗色主题
用户消息右对齐蓝紫渐变气泡，LLM 消息左对齐深色气泡。
"""
from __future__ import annotations

import sys
from datetime import datetime

from PyQt5.QtCore import (
    QEasingCurve,
    QEvent,
    QPropertyAnimation,
    Qt,
    QTimer,
)
from PyQt5.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontDatabase,
    QLinearGradient,
    QPainter,
    QPen,
)
from PyQt5.QtWidgets import (
    QApplication,
    QFrame,
    QGraphicsDropShadowEffect,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

# ═══════════════════════════════════════════════════════════════════════
# 主题色彩
# ═══════════════════════════════════════════════════════════════════════
THEME = {
    "bg_main": "#1A1A2E",
    "bg_top_bar": "#12122A",
    "bg_input_panel": "#222240",
    "bg_input_field": "#2A2A48",
    "bg_bubble_llm": "#2A2A40",
    "bubble_user_start": "#1677FF",
    "bubble_user_end": "#7C5CFC",
    "avatar_user": "#1677FF",
    "avatar_llm": "#7C5CFC",
    "text_primary": "#ECECF0",
    "text_secondary": "#9090B0",
    "brand": "#1677FF",
    "brand_hover": "#4096FF",
    "online": "#44CC66",
    "shadow": QColor(0, 0, 0, 70),
}

MAX_INPUT_CHARS = 10_000
BUBBLE_MAX_WIDTH_RATIO = 0.5
FONT_FAMILY = "Microsoft YaHei" if sys.platform == "win32" else ""
if FONT_FAMILY:
    FONT = QFont(FONT_FAMILY, 10)
    FONT_SMALL = QFont(FONT_FAMILY, 8)
else:
    FONT = QFont()
    FONT.setPointSize(10)
    FONT_SMALL = QFont()
    FONT_SMALL.setPointSize(8)


# ═══════════════════════════════════════════════════════════════════════
# AvatarWidget — 圆形头像
# ═══════════════════════════════════════════════════════════════════════
class AvatarWidget(QWidget):
    """带字母的圆形头像。"""

    def __init__(self, letter: str, bg_color: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.setFixedSize(36, 36)
        self._letter = letter
        self._bg = QColor(bg_color)

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(QBrush(self._bg))
        p.setPen(Qt.NoPen)
        p.drawEllipse(self.rect())
        p.setPen(QColor("#FFFFFF"))
        p.setFont(QFont(FONT_FAMILY if FONT_FAMILY else "sans-serif", 14, QFont.Bold))
        p.drawText(self.rect(), Qt.AlignCenter, self._letter)


# ═══════════════════════════════════════════════════════════════════════
# ChatBubble — 消息气泡（渐变 / 纯色 + 阴影）
# ═══════════════════════════════════════════════════════════════════════
class ChatBubble(QFrame):
    """带阴影的气泡，用户侧蓝紫渐变，LLM 侧纯色。"""

    def __init__(self, text: str, is_user: bool, parent: QWidget | None = None):
        super().__init__(parent)
        self._is_user = is_user
        self._build(text)

    def _build(self, text: str) -> None:
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(18)
        shadow.setOffset(0, 3)
        shadow.setColor(THEME["shadow"])
        self.setGraphicsEffect(shadow)

        label = QLabel(text)
        label.setWordWrap(True)
        label.setTextFormat(Qt.PlainText)
        label.setStyleSheet(f"color: {THEME['text_primary']}; font-size: 13px; padding: 4px 0;")
        label.setFont(FONT)
        label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self._label = label

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.addWidget(label)

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = self.rect()

        if self._is_user:
            grad = QLinearGradient(r.topLeft(), r.bottomRight())
            grad.setColorAt(0.0, QColor(THEME["bubble_user_start"]))
            grad.setColorAt(1.0, QColor(THEME["bubble_user_end"]))
            p.setBrush(QBrush(grad))
        else:
            p.setBrush(QColor(THEME["bg_bubble_llm"]))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(r, 14, 14)

    def max_width_for(self, container_w: int) -> int:
        return int(container_w * BUBBLE_MAX_WIDTH_RATIO)

    def set_label_width(self, w: int) -> None:
        self._label.setMaximumWidth(w)


# ═══════════════════════════════════════════════════════════════════════
# ChatWindow — 主窗口
# ═══════════════════════════════════════════════════════════════════════
class ChatWindow(QWidget):
    """聊天主窗口。"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("LLM Chat")
        self.resize(860, 660)
        self.setStyleSheet(f"background: {THEME['bg_main']};")

        self._bubbles: list[ChatBubble] = []
        self._active = True

        # ── 主布局 ──
        main = QVBoxLayout(self)
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(0)
        main.addWidget(self._build_top_bar())
        main.addWidget(self._build_message_area(), 1)
        main.addWidget(self._build_input_panel())

    # ── 顶部栏 ──────────────────────────────────────────────────────
    def _build_top_bar(self) -> QWidget:
        bar = QWidget()
        bar.setFixedHeight(54)
        bar.setStyleSheet(f"""
            QWidget {{ background: {THEME['bg_top_bar']}; }}
        """)

        layout = QHBoxLayout(bar)
        layout.setContentsMargins(16, 8, 20, 8)
        layout.setSpacing(10)

        # 头像
        avatar = AvatarWidget("AI", THEME["avatar_llm"])
        layout.addWidget(avatar)

        # 标题 + 状态
        title_block = QVBoxLayout()
        title_block.setSpacing(1)
        title = QLabel("LLM Chat")
        title.setStyleSheet(f"color: {THEME['text_primary']}; font-size: 15px; font-weight: bold; border: none; background: transparent;")
        title_block.addWidget(title)

        status = QLabel("●  在线")
        status.setStyleSheet(f"color: {THEME['online']}; font-size: 11px; border: none; background: transparent;")
        title_block.addWidget(status)
        layout.addLayout(title_block)
        layout.addStretch(1)

        return bar

    # ── 消息滚动区 ──────────────────────────────────────────────────
    def _build_message_area(self) -> QScrollArea:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet(f"QScrollArea {{ background: {THEME['bg_main']}; border: none; }}")

        self._msg_container = QWidget()
        self._msg_container.setStyleSheet(f"background: {THEME['bg_main']};")
        self._msg_layout = QVBoxLayout(self._msg_container)
        self._msg_layout.setAlignment(Qt.AlignTop)
        self._msg_layout.setContentsMargins(16, 12, 16, 12)
        self._msg_layout.setSpacing(12)
        self._msg_layout.addStretch(1)  # 底部弹簧

        scroll.setWidget(self._msg_container)

        # rangeChanged 驱动自动滚底
        scroll.verticalScrollBar().rangeChanged.connect(self._on_range_changed)
        self._scroll_area = scroll
        return scroll

    # ── 输入面板 ────────────────────────────────────────────────────
    def _build_input_panel(self) -> QWidget:
        panel = QFrame()
        panel.setStyleSheet(f"""
            QFrame {{
                background: {THEME['bg_input_panel']};
                border-top: 1px solid #2A2A48;
            }}
        """)
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(16, 10, 16, 14)
        panel_layout.setSpacing(8)

        # ── toolbar 行（装饰性图标） ──
        toolbar = QHBoxLayout()
        toolbar.setContentsMargins(4, 0, 4, 0)
        toolbar.setSpacing(6)
        for icon, tip in [("😊", "表情"), ("📎", "附件"), ("🖼", "图片")]:
            btn = QPushButton(icon)
            btn.setFixedSize(32, 32)
            btn.setToolTip(tip)
            btn.setStyleSheet(f"""
                QPushButton {{
                    background: transparent;
                    border: none;
                    font-size: 16px;
                }}
                QPushButton:hover {{
                    background: #3A3A58;
                    border-radius: 8px;
                }}
            """)
            toolbar.addWidget(btn)
        toolbar.addStretch(1)
        panel_layout.addLayout(toolbar)

        # ── 输入行 ──
        input_row = QHBoxLayout()
        input_row.setSpacing(10)

        self._input_edit = QTextEdit()
        self._input_edit.setPlaceholderText("输入消息...")
        self._input_edit.setMaximumHeight(76)
        self._input_edit.setMinimumHeight(46)
        self._input_edit.setFont(FONT)
        self._input_edit.setStyleSheet(f"""
            QTextEdit {{
                background: {THEME['bg_input_field']};
                color: {THEME['text_primary']};
                border: 1px solid #3A3A58;
                border-radius: 12px;
                padding: 8px 12px;
                font-size: 13px;
            }}
            QTextEdit:focus {{
                border-color: {THEME['brand']};
            }}
        """)
        self._input_edit.installEventFilter(self)
        input_row.addWidget(self._input_edit, 1)

        send_btn = QPushButton("➤")
        send_btn.setFixedSize(46, 46)
        send_btn.setStyleSheet(f"""
            QPushButton {{
                background: {THEME['brand']};
                color: #FFFFFF;
                border: none;
                border-radius: 23px;
                font-size: 18px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background: {THEME['brand_hover']};
            }}
        """)
        send_btn.clicked.connect(self.send_message)
        input_row.addWidget(send_btn)

        panel_layout.addLayout(input_row)
        return panel

    # ── 事件 ────────────────────────────────────────────────────────
    def eventFilter(self, obj, event) -> bool:
        if obj is self._input_edit and event.type() == QEvent.KeyPress:
            if event.key() in (Qt.Key_Return, Qt.Key_Enter):
                if event.modifiers() & Qt.ShiftModifier:
                    return False
                self.send_message()
                return True
        return super().eventFilter(obj, event)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        w = self._msg_container.width()
        for b in self._bubbles:
            b.set_label_width(b.max_width_for(w))

    def closeEvent(self, event) -> None:
        self._active = False
        super().closeEvent(event)

    # ── 发送消息 ────────────────────────────────────────────────────
    def send_message(self) -> None:
        text = self._input_edit.toPlainText().strip()
        if not text:
            return

        if len(text) > MAX_INPUT_CHARS:
            text = text[:MAX_INPUT_CHARS] + "…"

        self._add_message(text, is_user=True)
        self._input_edit.clear()
        self._input_edit.setFocus()

        QTimer.singleShot(700, self._simulate_reply)

    def _simulate_reply(self) -> None:
        if not self._active:
            return
        self._add_message("收到你的消息了！这是一条模拟的 LLM 回复 —— 你可以将这段逻辑替换为真实的 API 调用。",
                           is_user=False)

    # ── 添加消息 ────────────────────────────────────────────────────
    def _add_message(self, text: str, *, is_user: bool) -> None:
        now = datetime.now().strftime("%H:%M")
        sender = "你" if is_user else "AI"
        avatar_letter = "U" if is_user else "AI"
        avatar_bg = THEME["avatar_user"] if is_user else THEME["avatar_llm"]

        # ── 行容器（承载淡入动画） ──
        row_wrapper = QWidget()
        opacity = QGraphicsOpacityEffect(row_wrapper)
        opacity.setOpacity(0.0)
        row_wrapper.setGraphicsEffect(opacity)
        row_wrapper.setStyleSheet("background: transparent;")

        row = QHBoxLayout(row_wrapper)
        row.setContentsMargins(0, 4, 0, 4)
        row.setSpacing(10)

        # ── 头像 ──
        avatar = AvatarWidget(avatar_letter, avatar_bg)

        # ── 气泡 ──
        bubble = ChatBubble(text, is_user)
        bubble_w = bubble.max_width_for(self._msg_container.width())
        if bubble_w > 0:
            bubble.set_label_width(bubble_w)
        self._bubbles.append(bubble)

        # ── 发送者名 + 时间 ──
        name_label = QLabel(sender)
        name_label.setFont(FONT_SMALL)
        name_label.setStyleSheet(
            f"color: {THEME['text_secondary']}; font-size: 10px; background: transparent; border: none;"
        )

        time_label = QLabel(now)
        time_label.setFont(FONT_SMALL)
        time_label.setStyleSheet(
            f"color: {THEME['text_secondary']}; font-size: 10px; background: transparent; border: none;"
        )

        # ── 消息体（垂直排列：名称 + 气泡 + 时间） ──
        body = QWidget()
        body.setStyleSheet("background: transparent;")
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(4)
        body_layout.addWidget(name_label)
        body_layout.addWidget(bubble)
        body_layout.addWidget(time_label)

        # 名称 / 时间对齐
        if is_user:
            name_label.setAlignment(Qt.AlignRight)
            time_label.setAlignment(Qt.AlignRight)
        else:
            name_label.setAlignment(Qt.AlignLeft)
            time_label.setAlignment(Qt.AlignLeft)

        # ── 组装行（头像 + body 的顺序取决于 is_user） ──
        if is_user:
            row.addStretch(1)
            row.addWidget(body)
            row.addWidget(avatar)
        else:
            row.addWidget(avatar)
            row.addWidget(body)
            row.addStretch(1)

        # 插入到弹簧之前
        insert_pos = self._msg_layout.count() - 1
        self._msg_layout.insertWidget(insert_pos, row_wrapper)

        # ── 淡入动画 ──
        anim = QPropertyAnimation(opacity, b"opacity")
        anim.setDuration(320)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.OutCubic)
        anim.start(QPropertyAnimation.DeleteWhenStopped)

    def _on_range_changed(self, _min: int, max_: int) -> None:
        self._scroll_area.verticalScrollBar().setValue(max_)


# ═══════════════════════════════════════════════════════════════════════
# 入口
# ═══════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = ChatWindow()
    window.show()
    sys.exit(app.exec_())
