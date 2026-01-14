"""File table widget for preview and selection."""

from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass
from enum import Enum, auto

from PySide6.QtWidgets import (
    QTableWidget, QTableWidgetItem, QHeaderView,
    QAbstractItemView, QWidget, QHBoxLayout, QCheckBox
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor


class FileStatus(Enum):
    """Status of a file in the rename queue."""
    PENDING = auto()
    ANALYZING = auto()
    READY = auto()
    RENAMED = auto()
    ERROR = auto()
    SKIPPED = auto()
    DUPLICATE = auto()


STATUS_COLORS = {
    FileStatus.PENDING: QColor("#808080"),      # Gray
    FileStatus.ANALYZING: QColor("#2196F3"),    # Blue
    FileStatus.READY: QColor("#4CAF50"),        # Green
    FileStatus.RENAMED: QColor("#8BC34A"),      # Light Green
    FileStatus.ERROR: QColor("#F44336"),        # Red
    FileStatus.SKIPPED: QColor("#9E9E9E"),      # Dark Gray
    FileStatus.DUPLICATE: QColor("#FF9800"),    # Orange
}

STATUS_TEXT = {
    FileStatus.PENDING: "Pending",
    FileStatus.ANALYZING: "Analyzing...",
    FileStatus.READY: "Ready",
    FileStatus.RENAMED: "Renamed",
    FileStatus.ERROR: "Error",
    FileStatus.SKIPPED: "Skipped",
    FileStatus.DUPLICATE: "Duplicate",
}


@dataclass
class FileEntry:
    """Represents a file in the rename queue."""
    original_path: Path
    new_name: str = ""
    status: FileStatus = FileStatus.PENDING
    selected: bool = True
    error_message: str = ""
    duplicate_group: int = 0  # 0 = no duplicate, >0 = duplicate group number


class FileTableWidget(QTableWidget):
    """Table widget for displaying and editing file renames."""

    selection_changed = Signal()  # Emitted when file selection changes

    COLUMNS = ["", "Original Name", "New Name", "Status"]
    COL_CHECK = 0
    COL_ORIGINAL = 1
    COL_NEW = 2
    COL_STATUS = 3

    def __init__(self, parent=None):
        super().__init__(parent)
        self._entries: Dict[Path, FileEntry] = {}
        self._setup_table()

    def _setup_table(self):
        """Configure the table."""
        self.setColumnCount(len(self.COLUMNS))
        self.setHorizontalHeaderLabels(self.COLUMNS)

        # Configure header
        header = self.horizontalHeader()
        header.setSectionResizeMode(self.COL_CHECK, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(self.COL_ORIGINAL, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(self.COL_NEW, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(self.COL_STATUS, QHeaderView.ResizeMode.Fixed)

        self.setColumnWidth(self.COL_CHECK, 40)
        self.setColumnWidth(self.COL_STATUS, 100)

        # Selection and editing behavior
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setAlternatingRowColors(True)

    def clear_files(self):
        """Clear all files from the table."""
        self.setRowCount(0)
        self._entries.clear()

    def add_files(self, file_paths: List[Path]):
        """Add files to the table."""
        for file_path in file_paths:
            if file_path not in self._entries:
                entry = FileEntry(original_path=file_path)
                self._entries[file_path] = entry
                self._add_row(entry)

    def _add_row(self, entry: FileEntry):
        """Add a row for a file entry."""
        row = self.rowCount()
        self.insertRow(row)

        # Checkbox
        checkbox = QCheckBox()
        checkbox.setChecked(entry.selected)
        checkbox.stateChanged.connect(lambda state, e=entry: self._on_checkbox_changed(e, state))

        checkbox_widget = QWidget()
        layout = QHBoxLayout(checkbox_widget)
        layout.addWidget(checkbox)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setContentsMargins(0, 0, 0, 0)
        self.setCellWidget(row, self.COL_CHECK, checkbox_widget)

        # Original name
        original_item = QTableWidgetItem(entry.original_path.name)
        original_item.setFlags(original_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
        original_item.setData(Qt.ItemDataRole.UserRole, entry.original_path)
        self.setItem(row, self.COL_ORIGINAL, original_item)

        # New name (editable)
        new_item = QTableWidgetItem(entry.new_name)
        self.setItem(row, self.COL_NEW, new_item)

        # Status
        self._update_status_cell(row, entry)

    def _update_status_cell(self, row: int, entry: FileEntry):
        """Update the status cell for a row."""
        status_item = QTableWidgetItem(STATUS_TEXT[entry.status])
        status_item.setFlags(status_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
        status_item.setForeground(STATUS_COLORS[entry.status])
        if entry.error_message:
            status_item.setToolTip(entry.error_message)
        self.setItem(row, self.COL_STATUS, status_item)

    def _on_checkbox_changed(self, entry: FileEntry, state: int):
        """Handle checkbox state change."""
        entry.selected = (state == Qt.CheckState.Checked.value)
        self.selection_changed.emit()

    def _find_row(self, file_path: Path) -> int:
        """Find the row for a file path."""
        for row in range(self.rowCount()):
            item = self.item(row, self.COL_ORIGINAL)
            if item and item.data(Qt.ItemDataRole.UserRole) == file_path:
                return row
        return -1

    def update_file(self, file_path: Path, new_name: str = None,
                    status: FileStatus = None, error: str = None):
        """Update a file entry."""
        if file_path not in self._entries:
            return

        entry = self._entries[file_path]
        row = self._find_row(file_path)
        if row < 0:
            return

        if new_name is not None:
            entry.new_name = new_name
            self.item(row, self.COL_NEW).setText(new_name)

        if status is not None:
            entry.status = status
            if error:
                entry.error_message = error
            self._update_status_cell(row, entry)

    def get_selected_files(self) -> List[FileEntry]:
        """Get all selected file entries."""
        return [e for e in self._entries.values() if e.selected]

    def get_ready_files(self) -> List[FileEntry]:
        """Get all selected and ready files."""
        return [
            e for e in self._entries.values()
            if e.selected and e.status == FileStatus.READY
        ]

    def get_all_entries(self) -> List[FileEntry]:
        """Get all file entries."""
        return list(self._entries.values())

    def get_edited_name(self, file_path: Path) -> Optional[str]:
        """Get the (possibly user-edited) new name for a file."""
        row = self._find_row(file_path)
        if row >= 0:
            item = self.item(row, self.COL_NEW)
            if item:
                return item.text()
        return None

    def select_all(self):
        """Select all files."""
        for row in range(self.rowCount()):
            widget = self.cellWidget(row, self.COL_CHECK)
            if widget:
                checkbox = widget.findChild(QCheckBox)
                if checkbox:
                    checkbox.setChecked(True)

    def select_none(self):
        """Deselect all files."""
        for row in range(self.rowCount()):
            widget = self.cellWidget(row, self.COL_CHECK)
            if widget:
                checkbox = widget.findChild(QCheckBox)
                if checkbox:
                    checkbox.setChecked(False)

    def remove_selected(self) -> int:
        """Remove selected files from the list. Returns count of removed files."""
        to_remove = [e.original_path for e in self._entries.values() if e.selected]

        for file_path in to_remove:
            row = self._find_row(file_path)
            if row >= 0:
                self.removeRow(row)
            del self._entries[file_path]

        self.selection_changed.emit()
        return len(to_remove)

    def remove_duplicates(self) -> int:
        """Remove files marked as duplicates. Returns count of removed files."""
        to_remove = [
            e.original_path for e in self._entries.values()
            if e.status == FileStatus.DUPLICATE
        ]

        for file_path in to_remove:
            row = self._find_row(file_path)
            if row >= 0:
                self.removeRow(row)
            del self._entries[file_path]

        self.selection_changed.emit()
        return len(to_remove)
