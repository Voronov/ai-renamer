"""Settings dialog for API key and configuration."""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLineEdit, QComboBox, QLabel, QPushButton,
    QMessageBox, QGroupBox, QTextEdit
)
from PySide6.QtCore import Qt

from ..config import Config, AVAILABLE_MODELS, TEMPLATE_PLACEHOLDERS
from ..gemini_client import test_connection


class SettingsDialog(QDialog):
    """Dialog for configuring application settings."""

    def __init__(self, config: Config, parent=None):
        super().__init__(parent)
        self.config = config
        self.setWindowTitle("Settings")
        self.setMinimumWidth(500)
        self._setup_ui()
        self._load_settings()

    def _setup_ui(self):
        """Set up the dialog UI."""
        layout = QVBoxLayout(self)

        # API Settings Group
        api_group = QGroupBox("Gemini API")
        api_layout = QFormLayout(api_group)

        # API Key
        self.api_key_input = QLineEdit()
        self.api_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_key_input.setPlaceholderText("Enter your Gemini API key")

        key_layout = QHBoxLayout()
        key_layout.addWidget(self.api_key_input)

        self.show_key_btn = QPushButton("Show")
        self.show_key_btn.setCheckable(True)
        self.show_key_btn.toggled.connect(self._toggle_key_visibility)
        key_layout.addWidget(self.show_key_btn)

        self.test_btn = QPushButton("Test")
        self.test_btn.clicked.connect(self._test_connection)
        key_layout.addWidget(self.test_btn)

        api_layout.addRow("API Key:", key_layout)

        # Model Selection
        self.model_combo = QComboBox()
        for model_id, model_name in AVAILABLE_MODELS:
            self.model_combo.addItem(model_name, model_id)
        api_layout.addRow("Model:", self.model_combo)

        layout.addWidget(api_group)

        # Template Settings Group
        template_group = QGroupBox("Naming Template")
        template_layout = QVBoxLayout(template_group)

        self.template_input = QLineEdit()
        self.template_input.setPlaceholderText("{date}_{topic}_{type}{ext}")
        template_layout.addWidget(self.template_input)

        # Placeholder reference
        placeholder_label = QLabel("Available placeholders:")
        placeholder_label.setStyleSheet("font-weight: bold; margin-top: 10px;")
        template_layout.addWidget(placeholder_label)

        placeholders_text = "\n".join(
            f"  {placeholder} - {description}"
            for placeholder, description in TEMPLATE_PLACEHOLDERS.items()
        )
        placeholders_info = QLabel(placeholders_text)
        placeholders_info.setStyleSheet("font-family: monospace; color: #666;")
        template_layout.addWidget(placeholders_info)

        layout.addWidget(template_group)

        # Buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()

        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(cancel_btn)

        save_btn = QPushButton("Save")
        save_btn.setDefault(True)
        save_btn.clicked.connect(self._save_and_accept)
        button_layout.addWidget(save_btn)

        layout.addLayout(button_layout)

    def _load_settings(self):
        """Load current settings into the form."""
        self.api_key_input.setText(self.config.api_key)

        # Set model combo
        index = self.model_combo.findData(self.config.model)
        if index >= 0:
            self.model_combo.setCurrentIndex(index)

        self.template_input.setText(self.config.template)

    def _toggle_key_visibility(self, show: bool):
        """Toggle API key visibility."""
        if show:
            self.api_key_input.setEchoMode(QLineEdit.EchoMode.Normal)
            self.show_key_btn.setText("Hide")
        else:
            self.api_key_input.setEchoMode(QLineEdit.EchoMode.Password)
            self.show_key_btn.setText("Show")

    def _test_connection(self):
        """Test the API connection."""
        api_key = self.api_key_input.text().strip()
        if not api_key:
            QMessageBox.warning(self, "Error", "Please enter an API key first.")
            return

        model = self.model_combo.currentData()
        self.test_btn.setEnabled(False)
        self.test_btn.setText("Testing...")

        try:
            success, message = test_connection(api_key, model)
            if success:
                QMessageBox.information(self, "Success", "API connection successful!")
            else:
                QMessageBox.warning(self, "Connection Failed", f"Error: {message}")
        finally:
            self.test_btn.setEnabled(True)
            self.test_btn.setText("Test")

    def _save_and_accept(self):
        """Save settings and close dialog."""
        api_key = self.api_key_input.text().strip()
        template = self.template_input.text().strip()

        if not api_key:
            QMessageBox.warning(self, "Error", "API key is required.")
            return

        if not template:
            template = "{date}_{topic}_{type}{ext}"

        # Validate template has at least {ext}
        if "{ext}" not in template:
            result = QMessageBox.question(
                self,
                "Template Warning",
                "Your template doesn't include {ext}. File extensions may be lost. Continue anyway?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if result != QMessageBox.StandardButton.Yes:
                return

        self.config.api_key = api_key
        self.config.model = self.model_combo.currentData()
        self.config.template = template
        self.config.save()

        self.accept()
