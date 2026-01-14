"""File renaming logic with template support."""

import re
import os
from pathlib import Path
from typing import Dict, Optional, Set
from dataclasses import dataclass

from .gemini_client import FileMetadata


@dataclass
class RenameResult:
    """Result of a rename operation."""
    original_path: Path
    new_path: Path
    success: bool
    error: Optional[str] = None


class TemplateRenderer:
    """Renders filenames from templates and metadata."""

    def __init__(self, template: str = "{date}_{topic}_{type}{ext}"):
        """Initialize with a template string."""
        self.template = template

    def render(
        self,
        metadata: FileMetadata,
        original_path: Path,
        counter: Optional[int] = None
    ) -> str:
        """Render a filename from metadata and template."""
        original_name = original_path.stem
        extension = original_path.suffix

        # Build replacements dict
        replacements = {
            "{author}": metadata.author or "",
            "{title}": metadata.title or "",
            "{date}": metadata.date or "",
            "{topic}": metadata.topic or "",
            "{type}": metadata.type or "",
            "{description}": metadata.description or "",
            "{ext}": extension,
            "{original}": original_name,
            "{n}": str(counter) if counter is not None else "",
            "{language}": metadata.language or "",
        }

        # Apply template
        result = self.template
        for placeholder, value in replacements.items():
            result = result.replace(placeholder, value)

        # Clean up the result
        result = self._clean_filename(result, extension)

        return result

    def _clean_filename(self, filename: str, extension: str) -> str:
        """Clean and sanitize the filename."""
        # Remove the extension if it's already in the result (we'll add it back)
        if filename.endswith(extension):
            filename = filename[:-len(extension)]

        # Replace multiple underscores/hyphens with single ones
        filename = re.sub(r'[_\-]+', '_', filename)

        # Remove leading/trailing underscores
        filename = filename.strip('_')

        # Remove any remaining invalid characters
        filename = re.sub(r'[<>:"/\\|?*]', '', filename)

        # Handle empty filename
        if not filename:
            filename = "unnamed"

        # Ensure extension is included
        if not filename.endswith(extension):
            filename += extension

        return filename


class FileRenamer:
    """Handles file renaming operations."""

    def __init__(self, template: str = "{date}_{topic}_{type}{ext}"):
        """Initialize with a template."""
        self.renderer = TemplateRenderer(template)
        self._used_names: Set[str] = set()

    def set_template(self, template: str):
        """Update the template."""
        self.renderer = TemplateRenderer(template)

    def generate_new_name(
        self,
        original_path: Path,
        metadata: FileMetadata,
        existing_names: Optional[Set[str]] = None
    ) -> str:
        """Generate a new filename, handling duplicates."""
        if existing_names is None:
            existing_names = set()

        # Combine with internally tracked names
        all_names = existing_names | self._used_names

        # Try without counter first
        new_name = self.renderer.render(metadata, original_path)

        if new_name.lower() not in {n.lower() for n in all_names}:
            self._used_names.add(new_name)
            return new_name

        # Add counter to handle duplicates
        base_name = original_path.stem
        extension = original_path.suffix

        for counter in range(1, 1000):
            new_name = self.renderer.render(metadata, original_path, counter)
            # Also try appending counter to the end
            if new_name.lower() not in {n.lower() for n in all_names}:
                self._used_names.add(new_name)
                return new_name

            # Try with counter suffix if template doesn't use {n}
            if "{n}" not in self.renderer.template:
                name_without_ext = new_name[:-len(extension)] if new_name.endswith(extension) else new_name
                alternative = f"{name_without_ext}_{counter}{extension}"
                if alternative.lower() not in {n.lower() for n in all_names}:
                    self._used_names.add(alternative)
                    return alternative

        # Fallback: use original name with counter
        return f"{base_name}_{len(all_names)}{extension}"

    def reset(self):
        """Reset the used names tracking."""
        self._used_names.clear()

    def rename_file(self, original_path: Path, new_name: str) -> RenameResult:
        """Actually rename a file."""
        new_path = original_path.parent / new_name

        # Safety check: don't overwrite existing files
        if new_path.exists() and new_path != original_path:
            return RenameResult(
                original_path=original_path,
                new_path=new_path,
                success=False,
                error="Target file already exists"
            )

        try:
            original_path.rename(new_path)
            return RenameResult(
                original_path=original_path,
                new_path=new_path,
                success=True
            )
        except Exception as e:
            return RenameResult(
                original_path=original_path,
                new_path=new_path,
                success=False,
                error=str(e)
            )
