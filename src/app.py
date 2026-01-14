"""Main application window."""

import os
from pathlib import Path
from typing import Optional

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QFileDialog, QProgressBar,
    QMessageBox, QApplication
)
from PySide6.QtCore import Qt, QThread, Signal

from .config import Config
from .gemini_client import GeminiClient
from .file_analyzer import FileAnalyzer, get_supported_files
from .renamer import FileRenamer
from .duplicate_detector import find_duplicates
from .widgets import SettingsDialog, FileTableWidget
from .widgets.file_table import FileStatus


class AnalysisWorker(QThread):
    """Background worker for file analysis."""

    progress = Signal(int, int)  # current, total
    file_analyzed = Signal(object, str, object)  # path, new_name, metadata
    finished = Signal()
    error = Signal(str)

    def __init__(self, analyzer: FileAnalyzer, renamer: FileRenamer, files: list):
        super().__init__()
        self.analyzer = analyzer
        self.renamer = renamer
        self.files = files
        self._stop = False

    def run(self):
        """Run the analysis."""
        existing_names = {f.name for f in self.files}

        for i, file_path in enumerate(self.files):
            if self._stop:
                break

            self.progress.emit(i + 1, len(self.files))

            try:
                metadata = self.analyzer.analyze(file_path)
                if metadata.error:
                    self.file_analyzed.emit(file_path, "", metadata)
                else:
                    new_name = self.renamer.generate_new_name(
                        file_path, metadata, existing_names
                    )
                    existing_names.add(new_name)
                    self.file_analyzed.emit(file_path, new_name, metadata)
            except Exception as e:
                self.error.emit(f"Error analyzing {file_path.name}: {e}")

        self.analyzer.cleanup()
        self.finished.emit()

    def stop(self):
        """Stop the analysis."""
        self._stop = True


class MainWindow(QMainWindow):
    """Main application window."""

    def __init__(self):
        super().__init__()
        self.config = Config.load()
        self.current_folder: Optional[Path] = None
        self.worker: Optional[AnalysisWorker] = None

        self.setWindowTitle("AI File Renamer")
        self.setMinimumSize(800, 600)

        self._setup_ui()
        self._update_button_states()

    def _setup_ui(self):
        """Set up the main UI."""
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        # Top toolbar
        toolbar = QHBoxLayout()

        self.folder_btn = QPushButton("Select Folder...")
        self.folder_btn.clicked.connect(self._select_folder)
        toolbar.addWidget(self.folder_btn)

        self.folder_label = QLabel("No folder selected")
        self.folder_label.setStyleSheet("color: #666;")
        toolbar.addWidget(self.folder_label)
        toolbar.addStretch()

        self.settings_btn = QPushButton("Settings")
        self.settings_btn.clicked.connect(self._open_settings)
        toolbar.addWidget(self.settings_btn)

        layout.addLayout(toolbar)

        # File table
        self.file_table = FileTableWidget()
        self.file_table.selection_changed.connect(self._update_button_states)
        layout.addWidget(self.file_table)

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        # Status label
        self.status_label = QLabel("")
        self.status_label.setStyleSheet("color: #666;")
        layout.addWidget(self.status_label)

        # Bottom buttons
        bottom = QHBoxLayout()

        self.select_all_btn = QPushButton("Select All")
        self.select_all_btn.clicked.connect(self.file_table.select_all)
        bottom.addWidget(self.select_all_btn)

        self.select_none_btn = QPushButton("Select None")
        self.select_none_btn.clicked.connect(self.file_table.select_none)
        bottom.addWidget(self.select_none_btn)

        self.remove_btn = QPushButton("Remove")
        self.remove_btn.clicked.connect(self._remove_selected)
        bottom.addWidget(self.remove_btn)

        self.find_duplicates_btn = QPushButton("Find Duplicates")
        self.find_duplicates_btn.clicked.connect(self._find_duplicates)
        bottom.addWidget(self.find_duplicates_btn)

        self.delete_duplicates_btn = QPushButton("Delete Duplicates")
        self.delete_duplicates_btn.clicked.connect(self._delete_duplicates)
        bottom.addWidget(self.delete_duplicates_btn)

        bottom.addStretch()

        self.analyze_btn = QPushButton("Analyze Files")
        self.analyze_btn.clicked.connect(self._start_analysis)
        bottom.addWidget(self.analyze_btn)

        self.stop_btn = QPushButton("Stop")
        self.stop_btn.clicked.connect(self._cancel_analysis)
        self.stop_btn.setVisible(False)
        bottom.addWidget(self.stop_btn)

        self.rename_btn = QPushButton("Apply Renames")
        self.rename_btn.clicked.connect(self._apply_renames)
        bottom.addWidget(self.rename_btn)

        layout.addLayout(bottom)

    def _update_button_states(self):
        """Update button enabled states."""
        has_folder = self.current_folder is not None
        has_files = len(self.file_table.get_all_entries()) > 0
        has_ready = len(self.file_table.get_ready_files()) > 0
        is_configured = self.config.is_configured()
        is_analyzing = self.worker is not None and self.worker.isRunning()

        has_selected = len(self.file_table.get_selected_files()) > 0

        self.analyze_btn.setVisible(not is_analyzing)
        self.analyze_btn.setEnabled(has_folder and has_files and is_configured)
        self.stop_btn.setVisible(is_analyzing)
        self.rename_btn.setEnabled(has_ready and not is_analyzing)
        self.select_all_btn.setEnabled(has_files and not is_analyzing)
        self.select_none_btn.setEnabled(has_files and not is_analyzing)
        has_duplicates = any(e.status == FileStatus.DUPLICATE for e in self.file_table.get_all_entries())

        self.remove_btn.setEnabled(has_selected and not is_analyzing)
        self.find_duplicates_btn.setEnabled(has_files and not is_analyzing)
        self.delete_duplicates_btn.setEnabled(has_duplicates and not is_analyzing)
        self.folder_btn.setEnabled(not is_analyzing)
        self.settings_btn.setEnabled(not is_analyzing)

        if not is_configured:
            self.status_label.setText("Please configure API key in Settings")
        elif not has_folder:
            self.status_label.setText("Select a folder to begin")
        elif not has_files:
            self.status_label.setText("No supported files in folder")
        elif not is_analyzing:
            self.status_label.setText("")

    def _select_folder(self):
        """Open folder selection dialog."""
        start_dir = self.config.last_folder or str(Path.home())

        folder = QFileDialog.getExistingDirectory(
            self,
            "Select Folder",
            start_dir,
            QFileDialog.Option.ShowDirsOnly
        )

        if folder:
            self.current_folder = Path(folder)
            self.config.last_folder = folder
            self.config.save()

            self.folder_label.setText(folder)
            self._load_files()

    def _load_files(self):
        """Load files from the current folder."""
        if not self.current_folder:
            return

        self.file_table.clear_files()
        files = get_supported_files(self.current_folder)
        self.file_table.add_files(files)

        self.status_label.setText(f"Found {len(files)} files")
        self._update_button_states()

    def _remove_selected(self):
        """Remove selected files from the list."""
        count = self.file_table.remove_selected()
        if count > 0:
            remaining = len(self.file_table.get_all_entries())
            self.status_label.setText(f"Removed {count} files. {remaining} remaining.")
        self._update_button_states()

    def _delete_duplicates(self):
        """Delete duplicate files from disk."""
        duplicates = [
            e for e in self.file_table.get_all_entries()
            if e.status == FileStatus.DUPLICATE
        ]

        if not duplicates:
            return

        # Confirm deletion
        result = QMessageBox.warning(
            self,
            "Delete Duplicates",
            f"Permanently delete {len(duplicates)} duplicate files from disk?\n\n"
            "This action cannot be undone!",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if result != QMessageBox.StandardButton.Yes:
            return

        deleted = 0
        errors = 0

        for entry in duplicates:
            try:
                entry.original_path.unlink()
                deleted += 1
            except Exception as e:
                self.file_table.update_file(
                    entry.original_path,
                    status=FileStatus.ERROR,
                    error=f"Delete failed: {e}"
                )
                errors += 1

        # Remove deleted files from list
        self.file_table.remove_duplicates()

        self.status_label.setText(f"Deleted {deleted} files. {errors} errors.")
        self._update_button_states()

    def _find_duplicates(self):
        """Find and mark duplicate files."""
        entries = self.file_table.get_all_entries()
        if not entries:
            return

        file_paths = [e.original_path for e in entries]
        duplicates = find_duplicates(file_paths)

        if not duplicates:
            QMessageBox.information(
                self,
                "No Duplicates",
                "No duplicate files found."
            )
            return

        # Mark duplicates in the table
        duplicate_count = 0
        group_num = 1
        for hash_val, files in duplicates.items():
            # Keep first file (by name), mark others as duplicates
            sorted_files = sorted(files, key=lambda p: p.name.lower())
            for i, file_path in enumerate(sorted_files):
                if i == 0:
                    # First file in group - mark with group info but keep status
                    self.file_table.update_file(
                        file_path,
                        error=f"Duplicate group {group_num} (keeping this one)"
                    )
                else:
                    # Duplicate - mark as duplicate
                    self.file_table.update_file(
                        file_path,
                        status=FileStatus.DUPLICATE,
                        error=f"Duplicate of {sorted_files[0].name}"
                    )
                    duplicate_count += 1
            group_num += 1

        self.status_label.setText(
            f"Found {duplicate_count} duplicate files in {len(duplicates)} groups"
        )

    def _open_settings(self):
        """Open the settings dialog."""
        dialog = SettingsDialog(self.config, self)
        if dialog.exec():
            self._update_button_states()

    def _start_analysis(self):
        """Start analyzing files."""
        if not self.config.is_configured():
            QMessageBox.warning(
                self,
                "Not Configured",
                "Please configure your API key in Settings first."
            )
            return

        files = [e.original_path for e in self.file_table.get_selected_files()]
        if not files:
            return

        # Mark all as analyzing
        for file_path in files:
            self.file_table.update_file(file_path, status=FileStatus.ANALYZING)

        # Create analyzer and renamer
        client = GeminiClient(self.config.api_key, self.config.model)
        analyzer = FileAnalyzer(client)
        renamer = FileRenamer(self.config.template)

        # Start worker
        self.worker = AnalysisWorker(analyzer, renamer, files)
        self.worker.progress.connect(self._on_progress)
        self.worker.file_analyzed.connect(self._on_file_analyzed)
        self.worker.finished.connect(self._on_analysis_finished)
        self.worker.error.connect(self._on_error)

        self.progress_bar.setVisible(True)
        self.progress_bar.setMaximum(len(files))
        self.progress_bar.setValue(0)

        self._update_button_states()
        self.worker.start()

    def _on_progress(self, current: int, total: int):
        """Handle progress update."""
        self.progress_bar.setValue(current)
        self.status_label.setText(f"Analyzing file {current}/{total}...")

    def _on_file_analyzed(self, file_path: Path, new_name: str, metadata):
        """Handle file analysis result."""
        if metadata.error:
            self.file_table.update_file(
                file_path,
                status=FileStatus.ERROR,
                error=metadata.error
            )
        else:
            self.file_table.update_file(
                file_path,
                new_name=new_name,
                status=FileStatus.READY
            )

    def _on_analysis_finished(self):
        """Handle analysis completion."""
        self.progress_bar.setVisible(False)
        was_cancelled = self.worker and self.worker._stop
        self.worker = None

        ready_count = len(self.file_table.get_ready_files())
        if was_cancelled:
            self.status_label.setText(f"Analysis cancelled. {ready_count} files ready to rename.")
        else:
            self.status_label.setText(f"Analysis complete. {ready_count} files ready to rename.")
        self._update_button_states()

    def _cancel_analysis(self):
        """Cancel the ongoing analysis."""
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            self.status_label.setText("Cancelling...")
            # Mark remaining analyzing files as pending
            for entry in self.file_table.get_all_entries():
                if entry.status == FileStatus.ANALYZING:
                    self.file_table.update_file(entry.original_path, status=FileStatus.PENDING)

    def _on_error(self, message: str):
        """Handle analysis error."""
        QMessageBox.warning(self, "Analysis Error", message)

    def _apply_renames(self):
        """Apply the renames."""
        ready_files = self.file_table.get_ready_files()
        if not ready_files:
            return

        # Confirm
        result = QMessageBox.question(
            self,
            "Confirm Rename",
            f"Rename {len(ready_files)} files?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if result != QMessageBox.StandardButton.Yes:
            return

        renamer = FileRenamer(self.config.template)
        success_count = 0
        error_count = 0

        for entry in ready_files:
            # Get the possibly user-edited name
            new_name = self.file_table.get_edited_name(entry.original_path)
            if not new_name:
                new_name = entry.new_name

            result = renamer.rename_file(entry.original_path, new_name)

            if result.success:
                self.file_table.update_file(
                    entry.original_path,
                    status=FileStatus.RENAMED
                )
                success_count += 1
            else:
                self.file_table.update_file(
                    entry.original_path,
                    status=FileStatus.ERROR,
                    error=result.error
                )
                error_count += 1

        self.status_label.setText(
            f"Renamed {success_count} files. {error_count} errors."
        )
        self._update_button_states()

    def closeEvent(self, event):
        """Handle window close."""
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            self.worker.wait()
        event.accept()
