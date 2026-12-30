"""Read-only cell view of a generated table. The editor remains the copy source."""

from __future__ import annotations

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QTableView

from clip_purifier.core.cleaner import TableFormat
from clip_purifier.core.tables import (
    detect_table,
    read_delimited_table,
    table_to_csv,
    table_to_markdown,
)


def _rows(text: str, fmt: TableFormat, shape: tuple[int, int]) -> list[list[str]]:
    """Only display a grid that round-trips to the generated table body."""
    if fmt == "csv":
        table = read_delimited_table(text, "csv")
        if table_to_csv(table) != text:
            return []
    elif fmt == "markdown":
        table = detect_table(text)
        if table is None or table.source != "markdown":
            return []
        # Captions and notes can surround the table. They still travel with the copied text.
        if f"\n{table_to_markdown(table)}\n" not in f"\n{text}\n":
            return []
    else:
        return []
    return table.rows if (table.row_count, table.col_count) == shape else []


class _Cells(QAbstractTableModel):
    """One data model for the entire table, without allocating a widget per cell."""

    def __init__(self, parent: QTableView) -> None:
        super().__init__(parent)
        self._rows: list[list[str]] = []
        self._header = False
        self._header_font = QFont(parent.font())
        self._header_font.setBold(True)

    def replace(self, rows: list[list[str]], *, header: bool = False) -> None:
        self.beginResetModel()
        self._rows = rows
        self._header = header
        self.endResetModel()

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._rows)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return 0 if parent.isValid() or not self._rows else len(self._rows[0])

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return f"列 {section + 1}"
        return super().headerData(section, orientation, role)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or index.row() >= len(self._rows):
            return None
        if index.column() >= len(self._rows[index.row()]):
            return None
        if role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.AccessibleTextRole):
            return self._rows[index.row()][index.column()]
        if self._header and index.row() == 0:
            if role == Qt.ItemDataRole.BackgroundRole:
                return QColor("#F4E8E9")
            if role == Qt.ItemDataRole.FontRole:
                return self._header_font
        return None


class TablePreview(QTableView):
    def __init__(self) -> None:
        super().__init__()
        self.setAccessibleName("净化结果的只读单元格预览")
        self.cells = _Cells(self)
        self.setModel(self.cells)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setWordWrap(False)
        self.setAlternatingRowColors(True)
        self.setShowGrid(False)
        self.verticalHeader().setDefaultSectionSize(31)
        header = self.horizontalHeader()
        header.setMinimumSectionSize(66)
        header.setDefaultSectionSize(116)
        header.setResizeContentsPrecision(40)
        self.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)

    def display(self, text: str, fmt: TableFormat, shape: tuple[int, int]) -> bool:
        try:
            rows = _rows(text, fmt, shape)
        except ValueError:
            rows = []
        self.cells.replace(rows, header=fmt == "markdown")
        header = self.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        # Fit short tables. The user can resize columns or scroll across wider results.
        if rows and len(rows[0]) <= 32:
            self.resizeColumnsToContents()
            # Give the widest field room for prose instead of leaving it all to a score.
            widths = [self.columnWidth(i) for i in range(len(rows[0]))]
            if sum(widths) <= self.viewport().width():
                widest = widths.index(max(widths))
                header.setSectionResizeMode(widest, QHeaderView.ResizeMode.Stretch)
        return bool(rows)
