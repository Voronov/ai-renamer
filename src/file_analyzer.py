"""File analysis module - detects file types and coordinates with Gemini."""

import os
import tempfile
from pathlib import Path
from typing import Optional, List
from enum import Enum, auto

from .gemini_client import GeminiClient, FileMetadata


class FileType(Enum):
    """Supported file types."""
    IMAGE = auto()
    PDF = auto()
    TEXT = auto()
    UNKNOWN = auto()


# File extension mappings
IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp', '.tiff', '.tif'}
PDF_EXTENSIONS = {'.pdf'}
TEXT_EXTENSIONS = {
    '.txt', '.md', '.rst', '.json', '.xml', '.yaml', '.yml',
    '.py', '.js', '.ts', '.html', '.css', '.java', '.c', '.cpp', '.h',
    '.go', '.rs', '.rb', '.php', '.sh', '.bat', '.ps1',
    '.csv', '.log', '.ini', '.cfg', '.conf', '.toml'
}


def detect_file_type(file_path: Path) -> FileType:
    """Detect the type of a file based on extension."""
    ext = file_path.suffix.lower()

    if ext in IMAGE_EXTENSIONS:
        return FileType.IMAGE
    elif ext in PDF_EXTENSIONS:
        return FileType.PDF
    elif ext in TEXT_EXTENSIONS:
        return FileType.TEXT
    else:
        # Try to read as text
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                f.read(1024)
            return FileType.TEXT
        except (UnicodeDecodeError, IOError):
            return FileType.UNKNOWN


def get_supported_files(folder_path: Path) -> List[Path]:
    """Get all supported files from a folder (non-recursive)."""
    files = []
    for item in folder_path.iterdir():
        if item.is_file() and not item.name.startswith('.'):
            file_type = detect_file_type(item)
            if file_type != FileType.UNKNOWN:
                files.append(item)
    return sorted(files, key=lambda p: p.name.lower())


class FileAnalyzer:
    """Analyzes files using Gemini API."""

    def __init__(self, gemini_client: GeminiClient):
        """Initialize with a Gemini client."""
        self.client = gemini_client
        self._temp_files: List[Path] = []

    def analyze(self, file_path: Path) -> FileMetadata:
        """Analyze a file and return metadata."""
        file_type = detect_file_type(file_path)

        if file_type == FileType.IMAGE:
            return self.client.analyze_image(file_path)
        elif file_type == FileType.PDF:
            return self._analyze_pdf(file_path)
        elif file_type == FileType.TEXT:
            return self._analyze_text(file_path)
        else:
            return FileMetadata(error="Unsupported file type")

    def _analyze_text(self, file_path: Path) -> FileMetadata:
        """Analyze a text file."""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                content = f.read()
            return self.client.analyze_text(content, file_path.name)
        except Exception as e:
            return FileMetadata(error=f"Failed to read file: {e}")

    def _analyze_pdf(self, file_path: Path) -> FileMetadata:
        """Analyze a PDF file by converting first page to image."""
        try:
            from pdf2image import convert_from_path

            # Convert first page only
            images = convert_from_path(
                str(file_path),
                first_page=1,
                last_page=1,
                dpi=150
            )

            if not images:
                return FileMetadata(error="Could not convert PDF to image")

            # Save to temp file
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
                images[0].save(tmp.name, 'PNG')
                temp_path = Path(tmp.name)
                self._temp_files.append(temp_path)

            return self.client.analyze_pdf_page(temp_path, "First page of PDF")

        except ImportError:
            return FileMetadata(error="pdf2image not installed. Run: pip install pdf2image")
        except Exception as e:
            return FileMetadata(error=f"PDF analysis failed: {e}")

    def cleanup(self):
        """Clean up temporary files."""
        for temp_file in self._temp_files:
            try:
                temp_file.unlink()
            except:
                pass
        self._temp_files.clear()

    def __del__(self):
        """Cleanup on destruction."""
        self.cleanup()
