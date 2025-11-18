"""Document exporter for converting text to DOCX and PDF formats."""

from pathlib import Path
from typing import Optional
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
import logging

try:
    from docx2pdf import convert as docx2pdf_convert
    DOCX2PDF_AVAILABLE = True
except ImportError:
    DOCX2PDF_AVAILABLE = False
    logging.warning("docx2pdf not available. PDF export will be limited.")

logger = logging.getLogger(__name__)


class DocumentExporter:
    """Exports text content to DOCX and PDF formats."""
    
    def __init__(self, output_dir: str = "generated"):
        """
        Initialize document exporter.
        
        Args:
            output_dir: Base output directory
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def export_resume(
        self,
        resume_text: str,
        filename: str,
        job_title: Optional[str] = None,
        company_name: Optional[str] = None
    ) -> dict:
        """
        Export resume to DOCX and PDF formats.
        
        Args:
            resume_text: Resume text content
            filename: Base filename (without extension)
            job_title: Job title for filename (optional)
            company_name: Company name for filename (optional)
        
        Returns:
            Dictionary with paths to generated files
        """
        # Create descriptive filename
        if job_title and company_name:
            safe_filename = f"{filename}_{job_title}_{company_name}".replace(" ", "_").replace("/", "_")
        else:
            safe_filename = filename
        
        docx_path = self._export_to_docx(resume_text, safe_filename)
        pdf_path = None
        
        if DOCX2PDF_AVAILABLE:
            try:
                pdf_path = self._export_to_pdf(docx_path, safe_filename)
            except Exception as e:
                logger.warning(f"Could not convert DOCX to PDF: {e}")
        
        return {
            'docx': str(docx_path),
            'pdf': str(pdf_path) if pdf_path else None
        }
    
    def export_cover_letter(
        self,
        cover_letter_text: str,
        filename: str,
        job_title: Optional[str] = None,
        company_name: Optional[str] = None
    ) -> dict:
        """
        Export cover letter to DOCX and PDF formats.
        
        Args:
            cover_letter_text: Cover letter text content
            filename: Base filename (without extension)
            job_title: Job title for filename (optional)
            company_name: Company name for filename (optional)
        
        Returns:
            Dictionary with paths to generated files
        """
        # Create descriptive filename
        if job_title and company_name:
            safe_filename = f"{filename}_{job_title}_{company_name}".replace(" ", "_").replace("/", "_")
        else:
            safe_filename = filename
        
        docx_path = self._export_to_docx(cover_letter_text, safe_filename, is_cover_letter=True)
        pdf_path = None
        
        if DOCX2PDF_AVAILABLE:
            try:
                pdf_path = self._export_to_pdf(docx_path, safe_filename)
            except Exception as e:
                logger.warning(f"Could not convert DOCX to PDF: {e}")
        
        return {
            'docx': str(docx_path),
            'pdf': str(pdf_path) if pdf_path else None
        }
    
    def _export_to_docx(
        self,
        text: str,
        filename: str,
        is_cover_letter: bool = False
    ) -> Path:
        """Export text to DOCX format."""
        doc = Document()
        
        # Set default font
        style = doc.styles['Normal']
        font = style.font
        font.name = 'Calibri'
        font.size = Pt(11)
        
        # Parse text into paragraphs
        paragraphs = text.split('\n\n')
        
        for para_text in paragraphs:
            para_text = para_text.strip()
            if not para_text:
                continue
            
            # Check if it's a section header (all caps or short line)
            if para_text.isupper() or (len(para_text) < 50 and para_text.isupper()):
                p = doc.add_paragraph(para_text)
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.style = 'Heading 1'
            else:
                # Regular paragraph
                p = doc.add_paragraph(para_text)
                p.style = 'Normal'
        
        # Save document
        docx_path = self.output_dir / f"{filename}.docx"
        doc.save(str(docx_path))
        logger.info(f"Exported DOCX to {docx_path}")
        
        return docx_path
    
    def _export_to_pdf(self, docx_path: Path, filename: str) -> Optional[Path]:
        """Convert DOCX to PDF."""
        if not DOCX2PDF_AVAILABLE:
            return None
        
        pdf_path = self.output_dir / f"{filename}.pdf"
        
        try:
            docx2pdf_convert(str(docx_path), str(pdf_path))
            logger.info(f"Exported PDF to {pdf_path}")
            return pdf_path
        except Exception as e:
            logger.error(f"Error converting DOCX to PDF: {e}")
            return None

