"""Programmatic vector icon and cohesive modern QSS stylesheet."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap


def create_app_icon(size: int = 64) -> QIcon:
    """Render a crisp HiDPI clipboard + sparkle icon without external asset files."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    s = float(size)
    # Rounded gradient background
    bg_rect = QRectF(s * 0.06, s * 0.06, s * 0.88, s * 0.88)
    grad = QLinearGradient(0, 0, s, s)
    grad.setColorAt(0.0, QColor("#4F46E5"))
    grad.setColorAt(1.0, QColor("#0EA5E9"))
    painter.setBrush(grad)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRoundedRect(bg_rect, s * 0.22, s * 0.22)

    # Clipboard body outline
    pen = QPen(QColor("#FFFFFF"))
    pen.setWidthF(max(1.8, s * 0.065))
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)

    board_rect = QRectF(s * 0.25, s * 0.27, s * 0.50, s * 0.54)
    painter.drawRoundedRect(board_rect, s * 0.08, s * 0.08)

    # Clipboard top clip
    clip_rect = QRectF(s * 0.37, s * 0.19, s * 0.26, s * 0.13)
    painter.setBrush(QColor("#FFFFFF"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRoundedRect(clip_rect, s * 0.05, s * 0.05)

    # Clean text lines inside clipboard
    painter.setPen(pen)
    painter.drawLine(QPointF(s * 0.35, s * 0.48), QPointF(s * 0.61, s * 0.48))
    painter.drawLine(QPointF(s * 0.35, s * 0.61), QPointF(s * 0.54, s * 0.61))

    # Sparkle accent in bottom-right corner
    cx, cy, r = s * 0.72, s * 0.70, s * 0.13
    sparkle = QPainterPath()
    sparkle.moveTo(cx, cy - r)
    sparkle.quadTo(cx, cy, cx + r, cy)
    sparkle.quadTo(cx, cy, cx, cy + r)
    sparkle.quadTo(cx, cy, cx - r, cy)
    sparkle.quadTo(cx, cy, cx, cy - r)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#FDE047"))
    painter.drawPath(sparkle)

    painter.end()
    return QIcon(pixmap)


APP_STYLESHEET = """
QWidget {
    font-family: "Microsoft YaHei UI", "PingFang SC", "Segoe UI", "Noto Sans CJK SC", sans-serif;
    font-size: 13px;
    color: #1E293B;
}

QWidget#FloatingRoot {
    background-color: #F8FAFC;
}

QFrame#HeaderBar {
    background-color: #FFFFFF;
    border-bottom: 1px solid #E2E8F0;
}

QLabel#TitleLabel {
    font-size: 15px;
    font-weight: 700;
    color: #0F172A;
}

QLabel#VersionBadge {
    background-color: #EEF2FF;
    color: #4338CA;
    border-radius: 9px;
    padding: 2px 8px;
    font-size: 11px;
    font-weight: 600;
}

QFrame#Card {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
}

QLabel#StatusBanner {
    background-color: #F0F9FF;
    color: #0369A1;
    border: 1px solid #BAE6FD;
    border-radius: 8px;
    padding: 6px 10px;
    font-size: 12px;
}

QLabel#PaneTitle {
    font-size: 12px;
    font-weight: 600;
    color: #475569;
}

QLabel#HtmlBadge {
    background-color: #FEF3C7;
    color: #B45309;
    border-radius: 6px;
    padding: 1px 6px;
    font-size: 11px;
    font-weight: 600;
}

QPlainTextEdit {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    padding: 8px;
    font-family: "Cascadia Code", "JetBrains Mono", "Consolas", "Microsoft YaHei UI", monospace;
    font-size: 12.5px;
    selection-background-color: #C7D2FE;
}

QPlainTextEdit:focus {
    border: 1px solid #6366F1;
}

QLineEdit, QComboBox {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 5px 8px;
    min-height: 22px;
}

QLineEdit:focus, QComboBox:focus {
    border: 1px solid #6366F1;
}

QPushButton {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 7px;
    padding: 6px 14px;
    font-weight: 500;
    color: #1E293B;
}

QPushButton:hover {
    background-color: #F1F5F9;
    border-color: #94A3B8;
}

QPushButton:pressed {
    background-color: #E2E8F0;
}

QPushButton#PrimaryButton {
    background-color: #4F46E5;
    border: 1px solid #4F46E5;
    color: #FFFFFF;
    font-weight: 600;
}

QPushButton#PrimaryButton:hover {
    background-color: #4338CA;
    border-color: #4338CA;
}

QPushButton#PinButton:checked {
    background-color: #EEF2FF;
    border-color: #6366F1;
    color: #4338CA;
}

QTabWidget::pane {
    border: none;
    background: transparent;
}

QTabBar::tab {
    background: transparent;
    color: #64748B;
    padding: 7px 16px;
    margin-right: 4px;
    border-bottom: 2px solid transparent;
    font-weight: 600;
}

QTabBar::tab:selected {
    color: #4F46E5;
    border-bottom: 2px solid #4F46E5;
}

QTabBar::tab:hover:!selected {
    color: #1E293B;
}

QCheckBox {
    spacing: 6px;
}
"""
