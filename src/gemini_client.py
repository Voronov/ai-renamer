"""Gemini API client for file analysis."""

from google import genai
from google.genai import types
from pathlib import Path
from typing import Optional
from dataclasses import dataclass
import json
import re


@dataclass
class FileMetadata:
    """Extracted metadata from file analysis."""
    description: str = ""
    date: str = ""
    type: str = ""
    topic: str = ""
    language: str = ""
    author: str = ""
    title: str = ""
    error: Optional[str] = None


class GeminiClient:
    """Client for interacting with Gemini API."""

    ANALYSIS_PROMPT = """Analyze this file and extract the following information.
Respond ONLY with a valid JSON object, no other text.

{
    "description": "Brief 2-5 word description of the content",
    "date": "Any date found in YYYY-MM-DD format, or empty string if none",
    "type": "Document type: photo, screenshot, invoice, receipt, paper, article, book, thesis, report, code, diagram, meme, artwork, or other appropriate type",
    "topic": "Main topic in 1-3 words",
    "language": "Language code (en, ru, es, etc.) or empty if not applicable",
    "author": "Author name(s) - last name only for single author, or 'LastName et al' for multiple authors, or 'Unknown' if not found",
    "title": "Document title in 3-6 words, or empty if not a titled document"
}

Important:
- ALWAYS translate everything to English (except author names)
- Keep description very short (2-5 words) in English
- For scientific papers/articles: extract author (prefer last name), title, and publication date
- topic should be filename-safe (1-3 words, will be formatted automatically) in English
- title should be translated to English
- type should be a single word in English
- If you can't determine a field, use empty string
- For photos, describe what's in the photo for topic in English"""

    def __init__(self, api_key: str, model: str = "gemini-2.0-flash"):
        """Initialize the Gemini client."""
        self.client = genai.Client(api_key=api_key)
        self.model = model

    def analyze_image(self, image_path: Path) -> FileMetadata:
        """Analyze an image file using Gemini Vision."""
        try:
            # Upload file
            uploaded_file = self.client.files.upload(file=image_path)

            # Generate content with image
            response = self.client.models.generate_content(
                model=self.model,
                contents=[self.ANALYSIS_PROMPT, uploaded_file]
            )
            return self._parse_response(response.text)
        except Exception as e:
            return FileMetadata(error=str(e))

    def analyze_text(self, text_content: str, filename: str = "") -> FileMetadata:
        """Analyze text content."""
        try:
            prompt = f"{self.ANALYSIS_PROMPT}\n\nFilename: {filename}\n\nContent:\n{text_content[:10000]}"
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt
            )
            return self._parse_response(response.text)
        except Exception as e:
            return FileMetadata(error=str(e))

    def analyze_pdf_page(self, image_path: Path, page_info: str = "") -> FileMetadata:
        """Analyze a PDF page (as image)."""
        try:
            # Upload file
            uploaded_file = self.client.files.upload(file=image_path)

            prompt = f"{self.ANALYSIS_PROMPT}\n\nThis is page from a PDF document. {page_info}"
            response = self.client.models.generate_content(
                model=self.model,
                contents=[prompt, uploaded_file]
            )
            return self._parse_response(response.text)
        except Exception as e:
            return FileMetadata(error=str(e))

    def _parse_response(self, response_text: str) -> FileMetadata:
        """Parse the JSON response from Gemini."""
        try:
            # Try to extract JSON from the response
            json_match = re.search(r'\{[^{}]*\}', response_text, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
                author = data.get("author", "").strip()
                if not author:
                    author = "Unknown"
                return FileMetadata(
                    description=self._sanitize(data.get("description", ""), capitalize=True),
                    date=data.get("date", ""),
                    type=self._sanitize(data.get("type", ""), capitalize=True),
                    topic=self._sanitize(data.get("topic", ""), capitalize=True),
                    language=data.get("language", ""),
                    author=self._sanitize(author, capitalize=True),
                    title=self._sanitize(data.get("title", ""), capitalize=True),
                )
        except json.JSONDecodeError:
            pass
        return FileMetadata(error="Failed to parse Gemini response")

    def _sanitize(self, value: str, capitalize: bool = False, max_length: int = 100) -> str:
        """Sanitize a string for use in filenames."""
        if not value:
            return ""
        value = value.strip()

        # Capitalize first letter of each word if requested
        if capitalize:
            words = value.split()
            words = [w.capitalize() for w in words]
            value = '_'.join(words)
        else:
            value = value.lower()
            value = re.sub(r'\s+', '_', value)

        # Remove any characters that aren't alphanumeric, underscore, or hyphen
        value = re.sub(r'[^\w\-]', '', value)
        return value[:max_length]


def test_connection(api_key: str, model: str = "gemini-2.0-flash") -> tuple[bool, str]:
    """Test the API connection."""
    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=model,
            contents="Say 'OK' if you can read this."
        )
        if response.text:
            return True, "Connection successful"
        return False, "No response from API"
    except Exception as e:
        return False, str(e)
