"""Programmatic vector icon and cohesive modern QSS stylesheet."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QComboBox


class FormatSelector(QComboBox):
    """Keep the format affordance visible without relying on a platform arrow image."""

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        color = QColor("#5F555B" if self.isEnabled() else "#928D92")
        pen = QPen(color)
        pen.setWidthF(1.6)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        x = 14 if self.layoutDirection() == Qt.LayoutDirection.RightToLeft else self.width() - 14
        y = self.height() / 2
        painter.drawLine(QPointF(x - 3, y - 1.5), QPointF(x, y + 1.5))
        painter.drawLine(QPointF(x, y + 1.5), QPointF(x + 3, y - 1.5))
        painter.end()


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
    grad.setColorAt(0.0, QColor("#EA4560"))
    grad.setColorAt(1.0, QColor("#B01845"))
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
    painter.setBrush(QColor("#FFE4A3"))
    painter.drawPath(sparkle)

    painter.end()
    return QIcon(pixmap)


APP_STYLESHEET = """
QWidget {
    font-family: "Microsoft YaHei UI", "PingFang SC", "Noto Sans CJK SC", "Segoe UI", sans-serif;
    font-size: 13px;
    color: #27242B;
}
QWidget#FloatingRoot, QScrollArea, QScrollArea > QWidget > QWidget {
    background: #F8F7F6;
}
QFrame#HeaderBar {
    background: #FFFFFF;
    border-bottom: 1px solid #EBE8E6;
}
QLabel#TitleLabel {
    font-size: 18px;
    font-weight: 700;
    color: #242127;
}
QLabel#VersionBadge, QLabel#CountLabel {
    color: #665F67;
    font-size: 12px;
}
QFrame#Card, QFrame#RuleBar, QFrame#EditorPane {
    background-color: #FFFFFF;
    border: 1px solid #DDDADB;
    border-radius: 12px;
}
QLabel#RuleTitle {
    color: #685E67;
    font-size: 12px;
    font-weight: 600;
    padding-right: 5px;
}
QLabel#PaneTitle {
    font-size: 14px;
    font-weight: 700;
    color: #292329;
}
QLabel#HtmlBadge, QLabel#StatusKind {
    color: #0A634D;
    background-color: #DFF1E9;
    border-radius: 6px;
    padding: 4px 9px;
    font-size: 12px;
    font-weight: 600;
}
QLabel#StatusBanner {
    color: #4E484F;
    font-size: 12px;
}
QPlainTextEdit, QTableView {
    color: #27242B;
    background-color: #FFFFFF;
    border: none;
    border-top: 1px solid #E6E2E3;
    border-bottom-left-radius: 11px;
    border-bottom-right-radius: 11px;
    selection-color: #351129;
    selection-background-color: #FBD7DF;
}
QPlainTextEdit {
    padding: 13px;
    font-family: "Cascadia Mono", "Consolas", "Menlo", "Microsoft YaHei UI", monospace;
    font-size: 14px;
}
QPlainTextEdit:focus, QTableView:focus {
    border-top-color: #D22D53;
}
QPlainTextEdit:read-only {
    background: #FFF9F9;
}
QTableView {
    alternate-background-color: #F8F6F6;
}
QTableView::item {
    padding: 4px 7px;
}
QHeaderView::section {
    background: #F6F3F4;
    color: #655C62;
    border: 0;
    border-right: 1px solid #E9E5E6;
    border-bottom: 1px solid #E9E5E6;
    padding: 5px;
}
QTableCornerButton::section {
    background-color: #EEE9EB;
    border: none;
}
QLineEdit, QComboBox {
    background-color: #FCFBFB;
    border: 1px solid #DAD4D7;
    border-radius: 7px;
    padding: 4px 8px;
    min-height: 21px;
}
QComboBox:disabled {
    color: #736970;
    background-color: #EFEBED;
}
QComboBox::drop-down {
    border: none;
    width: 19px;
    margin-right: 3px;
}
QComboBox QAbstractItemView {
    color: #28242A;
    background-color: #FFFFFF;
    selection-color: #252128;
    selection-background-color: #FCE1E7;
}
QPushButton {
    background-color: #FFFFFF;
    border: 1px solid #D9D4D7;
    border-radius: 9px;
    padding: 7px 15px;
    min-height: 18px;
    font-weight: 500;
}
QPushButton:hover, QComboBox:hover:enabled {
    background-color: #FCF0F3;
    border-color: #D7A7B2;
}
QPushButton:pressed {
    background-color: #F7DEE4;
}
QPushButton#PrimaryButton {
    background-color: #BE1E47;
    border-color: #BE1E47;
    color: #FFFFFF;
    font-weight: 600;
}
QPushButton#PrimaryButton:hover {
    background-color: #A41137;
    border-color: #A41137;
}
QPushButton:checked {
    background-color: #FCE6EC;
    border-color: #EAA8B8;
    color: #9D1539;
}
QPushButton:disabled, QPushButton#PrimaryButton:disabled {
    background-color: #EDE9EB;
    border-color: #E5DFE2;
    color: #71666E;
}
QLineEdit:focus, QComboBox:focus, QPushButton:focus {
    border-color: #B81D46;
}
QPushButton#PrimaryButton:focus {
    border-color: #361025;
}
QTabWidget::pane {
    border: none;
    border-top: 1px solid #E3DDDF;
    background: transparent;
}
QTabBar::tab {
    background: transparent;
    color: #635A63;
    margin-right: 18px;
    padding: 11px 5px 10px;
    border-bottom: 3px solid transparent;
    font-weight: 600;
}
QTabBar::tab:selected {
    color: #AE173E;
    border-bottom-color: #C3204A;
}
QTabBar::tab:hover:!selected {
    color: #201B20;
}
QCheckBox {
    spacing: 6px;
}
QCheckBox:focus {
    color: #A41137;
}
"""
