"""File parsing service for PDFs, DOCX, images, and ZIP files."""

import os
import base64
import zipfile
import tempfile
from pathlib import Path
from typing import Optional
from io import BytesIO

from PyPDF2 import PdfReader
from docx import Document
from PIL import Image


def parse_pdf(file_path: str) -> dict:
    """Extract text content from a PDF file."""
    try:
        reader = PdfReader(file_path)
        text_parts = []

        for page in reader.pages:
            text = page.extract_text()
            if text:
                text_parts.append(text)

        content = "\n\n".join(text_parts)

        # Limit content length
        if len(content) > 15000:
            content = content[:15000] + "..."

        return {
            "filename": os.path.basename(file_path),
            "type": "pdf",
            "content": content.strip() or "Could not extract text from PDF.",
            "success": True
        }
    except Exception as e:
        return {
            "filename": os.path.basename(file_path),
            "type": "pdf",
            "content": "",
            "success": False,
            "error": f"Error parsing PDF: {str(e)}"
        }


def parse_docx(file_path: str) -> dict:
    """Extract text content from a DOCX file."""
    try:
        doc = Document(file_path)
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        content = "\n\n".join(paragraphs)

        # Limit content length
        if len(content) > 15000:
            content = content[:15000] + "..."

        return {
            "filename": os.path.basename(file_path),
            "type": "docx",
            "content": content.strip() or "Could not extract text from document.",
            "success": True
        }
    except Exception as e:
        return {
            "filename": os.path.basename(file_path),
            "type": "docx",
            "content": "",
            "success": False,
            "error": f"Error parsing DOCX: {str(e)}"
        }


def parse_image(file_path: str) -> dict:
    """
    Prepare image for Claude vision analysis.
    Returns base64 encoded image data.
    """
    try:
        with Image.open(file_path) as img:
            # Convert to RGB if necessary
            if img.mode in ("RGBA", "P"):
                img = img.convert("RGB")

            # Resize if too large (max 2048 on longest side)
            max_size = 2048
            if max(img.size) > max_size:
                ratio = max_size / max(img.size)
                new_size = (int(img.size[0] * ratio), int(img.size[1] * ratio))
                img = img.resize(new_size, Image.Resampling.LANCZOS)

            # Convert to base64
            buffer = BytesIO()
            img.save(buffer, format="JPEG", quality=85)
            base64_data = base64.standard_b64encode(buffer.getvalue()).decode("utf-8")

            return {
                "filename": os.path.basename(file_path),
                "type": "image",
                "content": "",  # No text content for images
                "image_data": base64_data,
                "media_type": "image/jpeg",
                "success": True
            }
    except Exception as e:
        return {
            "filename": os.path.basename(file_path),
            "type": "image",
            "content": "",
            "success": False,
            "error": f"Error processing image: {str(e)}"
        }


def parse_zip(file_path: str) -> dict:
    """Extract and parse files from a ZIP archive."""
    try:
        results = []

        with zipfile.ZipFile(file_path, 'r') as zip_ref:
            with tempfile.TemporaryDirectory() as temp_dir:
                zip_ref.extractall(temp_dir)

                for root, dirs, files in os.walk(temp_dir):
                    for filename in files:
                        extracted_path = os.path.join(root, filename)
                        result = parse_file(extracted_path)
                        if result:
                            results.append(result)

        # Combine all text content
        all_content = []
        images = []

        for result in results:
            if result.get("success"):
                if result.get("type") == "image":
                    images.append(result)
                elif result.get("content"):
                    all_content.append(f"[{result['filename']}]\n{result['content']}")

        combined_content = "\n\n---\n\n".join(all_content)

        return {
            "filename": os.path.basename(file_path),
            "type": "zip",
            "content": combined_content,
            "images": images,
            "success": True
        }
    except Exception as e:
        return {
            "filename": os.path.basename(file_path),
            "type": "zip",
            "content": "",
            "success": False,
            "error": f"Error parsing ZIP: {str(e)}"
        }


def parse_text(file_path: str) -> dict:
    """Read content from a plain text file."""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        if len(content) > 15000:
            content = content[:15000] + "..."

        return {
            "filename": os.path.basename(file_path),
            "type": "text",
            "content": content.strip(),
            "success": True
        }
    except Exception as e:
        return {
            "filename": os.path.basename(file_path),
            "type": "text",
            "content": "",
            "success": False,
            "error": f"Error reading file: {str(e)}"
        }


def parse_file(file_path: str) -> Optional[dict]:
    """Parse a file based on its extension."""
    ext = Path(file_path).suffix.lower()

    if ext == ".pdf":
        return parse_pdf(file_path)
    elif ext in (".docx", ".doc"):
        return parse_docx(file_path)
    elif ext in (".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"):
        return parse_image(file_path)
    elif ext == ".zip":
        return parse_zip(file_path)
    elif ext in (".txt", ".md", ".csv", ".json"):
        return parse_text(file_path)
    else:
        return None


def list_files_in_folder(folder_path: str) -> list[dict]:
    """List all supported files in a folder."""
    supported_extensions = {
        ".pdf", ".docx", ".doc", ".png", ".jpg", ".jpeg",
        ".gif", ".webp", ".bmp", ".zip", ".txt", ".md"
    }

    files = []
    folder = Path(folder_path)

    if not folder.exists():
        return files

    for file_path in folder.iterdir():
        if file_path.is_file() and file_path.suffix.lower() in supported_extensions:
            files.append({
                "name": file_path.name,
                "path": str(file_path),
                "type": file_path.suffix.lower()[1:],  # Remove the dot
                "size": file_path.stat().st_size
            })

    return sorted(files, key=lambda x: x["name"].lower())
