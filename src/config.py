"""Configuration management for AI File Renamer."""

import json
import os
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import Optional


@dataclass
class Config:
    """Application configuration."""
    api_key: str = ""
    model: str = "gemini-2.0-flash"
    template: str = "{date}_{topic}_{type}{ext}"
    last_folder: str = ""

    @classmethod
    def get_config_path(cls) -> Path:
        """Get the configuration file path."""
        config_dir = Path.home() / ".ai-renamer"
        config_dir.mkdir(exist_ok=True)
        return config_dir / "config.json"

    @classmethod
    def load(cls) -> "Config":
        """Load configuration from file."""
        config_path = cls.get_config_path()
        if config_path.exists():
            try:
                with open(config_path, "r") as f:
                    data = json.load(f)
                return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})
            except (json.JSONDecodeError, TypeError):
                pass
        return cls()

    def save(self) -> None:
        """Save configuration to file."""
        config_path = self.get_config_path()
        with open(config_path, "w") as f:
            json.dump(asdict(self), f, indent=2)

    def is_configured(self) -> bool:
        """Check if the API key is configured."""
        return bool(self.api_key)


# Available Gemini models
AVAILABLE_MODELS = [
    ("gemini-2.0-flash", "Gemini 2.0 Flash (Recommended)"),
    ("gemini-1.5-flash", "Gemini 1.5 Flash"),
    ("gemini-1.5-pro", "Gemini 1.5 Pro"),
]

# Template placeholders with descriptions
TEMPLATE_PLACEHOLDERS = {
    "{author}": "Author name (for papers/articles)",
    "{title}": "Document title",
    "{date}": "Detected date (YYYY-MM-DD)",
    "{topic}": "Main topic or subject",
    "{type}": "Document type (paper, invoice, photo, etc.)",
    "{description}": "Short description",
    "{ext}": "Original file extension",
    "{original}": "Original filename without extension",
    "{n}": "Counter for duplicates",
}
