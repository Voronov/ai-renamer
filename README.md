# AI File Renamer

A desktop application that uses Google's Gemini AI to analyze files and automatically generate descriptive filenames.

## Features

- **AI-Powered Analysis** - Uses Gemini Vision to understand file contents
- **Scientific Documents** - Extracts author, title, and date from papers and articles
- **Multiple File Types** - Supports images, PDFs, and text files
- **Configurable Templates** - Customize naming patterns with placeholders
- **Preview Before Rename** - Review and edit proposed names before applying
- **Batch Processing** - Analyze and rename multiple files at once
- **Smart Formatting** - First letter capitalized for clean filenames

## Installation

### Prerequisites

- Python 3.10 or higher
- Gemini API key ([Get one here](https://makersuite.google.com/app/apikey))

### Install Dependencies

```bash
pip install -r requirements.txt
```

### PDF Support (Optional)

For PDF analysis, install poppler:

**macOS:**
```bash
brew install poppler
```

**Ubuntu/Debian:**
```bash
sudo apt-get install poppler-utils
```

**Windows:**
Download from [poppler releases](https://github.com/oschwartz10612/poppler-windows/releases) and add to PATH.

## Usage

### Run the Application

```bash
python main.py
```

### Quick Start

1. **Configure API Key**
   - Click "Settings"
   - Enter your Gemini API key
   - Click "Test" to verify connection
   - Click "Save"

2. **Select Files**
   - Click "Select Folder"
   - Choose a folder containing files to rename

3. **Analyze**
   - Click "Analyze Files"
   - Wait for AI to process each file

4. **Review & Rename**
   - Review proposed names in the table
   - Edit names directly if needed
   - Check/uncheck files to include/exclude
   - Click "Apply Renames"

## Template Placeholders

Customize the naming template in Settings using these placeholders:

| Placeholder | Description | Example |
|-------------|-------------|---------|
| `{author}` | Author name (for papers/articles) | `Smith` or `Johnson_Et_Al` |
| `{title}` | Document title | `Neural_Networks_Overview` |
| `{date}` | Detected date (YYYY-MM-DD) | `2024-03-15` |
| `{topic}` | Main subject | `Machine_Learning` |
| `{type}` | Document type | `Paper`, `Invoice`, `Photo` |
| `{description}` | Brief description | `Quarterly_Report` |
| `{ext}` | File extension | `.pdf` |
| `{original}` | Original filename | `IMG_1234` |
| `{n}` | Duplicate counter | `1`, `2`, etc. |

All text placeholders are automatically formatted with First Letter Capitalized.

### Example Templates

| Template | Output Example |
|----------|----------------|
| `{author}_{date}_{title}{ext}` | `Smith_2024-03-15_Neural_Networks_Study.pdf` |
| `{date}_{topic}_{type}{ext}` | `2024-03-15_Tax_Invoice.pdf` |
| `{type}_{description}{ext}` | `Photo_Sunset_Beach.jpg` |
| `{author}_{title}{ext}` | `Johnson_Et_Al_Deep_Learning_Review.pdf` |

## Supported File Types

### Images
`.jpg`, `.jpeg`, `.png`, `.gif`, `.webp`, `.bmp`, `.tiff`

### Documents
`.pdf` (requires poppler)

### Text Files
`.txt`, `.md`, `.json`, `.xml`, `.yaml`, `.csv`, `.log`, and most code files

## Configuration

Settings are stored in `~/.ai-renamer/config.json`:

```json
{
  "api_key": "your-api-key",
  "model": "gemini-2.0-flash",
  "template": "{date}_{topic}_{type}{ext}",
  "last_folder": "/path/to/last/folder"
}
```

## Available Models

- **gemini-2.0-flash** - Fast and recommended for most use cases
- **gemini-1.5-flash** - Previous generation, fast
- **gemini-1.5-pro** - Higher quality, slower

## License

MIT
