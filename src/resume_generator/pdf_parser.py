"""PDF parser for extracting text from base resume."""

import pdfplumber
from pathlib import Path
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class PDFParser:
    """Parser for extracting text from PDF resume files."""
    
    def __init__(self, pdf_path: str):
        """
        Initialize PDF parser.
        
        Args:
            pdf_path: Path to PDF file
        """
        self.pdf_path = Path(pdf_path)
        if not self.pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
    
    def extract_text(self) -> str:
        """
        Extract all text from PDF.
        
        Returns:
            Extracted text content
        """
        try:
            text_content = []
            with pdfplumber.open(self.pdf_path) as pdf:
                for page in pdf.pages:
                    text = page.extract_text()
                    if text:
                        text_content.append(text)
            
            full_text = "\n\n".join(text_content)
            logger.info(f"Successfully extracted text from PDF: {self.pdf_path}")
            return full_text
        except Exception as e:
            logger.error(f"Error extracting text from PDF: {e}")
            raise
    
    def extract_structured_data(self) -> dict:
        """
        Extract structured data from PDF (attempts to identify sections).
        
        Returns:
            Dictionary with structured resume data
        """
        text = self.extract_text()
        
        # Basic structure detection (can be enhanced)
        lines = text.split('\n')
        structured = {
            'full_text': text,
            'sections': {}
        }
        
        current_section = None
        section_content = []
        
        # Common resume section headers
        section_keywords = [
            'experience', 'work experience', 'employment',
            'education', 'academic',
            'skills', 'technical skills', 'competencies',
            'projects', 'project experience',
            'certifications', 'certificates',
            'achievements', 'awards', 'honors'
        ]
        
        for line in lines:
            line_lower = line.lower().strip()
            is_section_header = any(keyword in line_lower for keyword in section_keywords)
            
            if is_section_header and len(line.strip()) < 100:
                if current_section:
                    structured['sections'][current_section] = '\n'.join(section_content)
                current_section = line.strip()
                section_content = []
            else:
                if current_section:
                    section_content.append(line)
                else:
                    # Content before first section (likely header/contact info)
                    if 'header' not in structured['sections']:
                        structured['sections']['header'] = []
                    structured['sections']['header'].append(line)
        
        if current_section:
            structured['sections'][current_section] = '\n'.join(section_content)
        
        if 'header' in structured['sections']:
            structured['sections']['header'] = '\n'.join(structured['sections']['header'])
        
        return structured

