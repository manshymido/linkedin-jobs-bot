"""Utility functions for file operations."""

from pathlib import Path
from typing import Optional
import logging

logger = logging.getLogger(__name__)


def read_text_from_file(file_path: str) -> Optional[str]:
    """
    Read text content from a file (supports .txt, .docx).
    
    Args:
        file_path: Path to the file
    
    Returns:
        Text content or None if error
    """
    file_path_obj = Path(file_path)
    
    if not file_path_obj.exists():
        logger.warning(f"File not found: {file_path}")
        return None
    
    try:
        if file_path_obj.suffix.lower() == '.docx':
            from docx import Document
            doc = Document(file_path)
            paragraphs = [para.text for para in doc.paragraphs]
            return '\n'.join(paragraphs)
        elif file_path_obj.suffix.lower() == '.txt':
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        else:
            # Try reading as text
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
    except Exception as e:
        logger.error(f"Error reading file {file_path}: {e}")
        return None

