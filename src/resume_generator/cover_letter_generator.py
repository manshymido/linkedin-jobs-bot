"""Cover letter generator using Gemini AI."""

from typing import Optional
import logging

from .gemini_client import GeminiClient

logger = logging.getLogger(__name__)


class CoverLetterGenerator:
    """Generates tailored cover letters for job applications."""
    
    def __init__(
        self,
        gemini_client: GeminiClient,
        contact_name: str,
        contact_email: str,
        contact_phone: Optional[str] = None,
        contact_address: Optional[str] = None
    ):
        """
        Initialize cover letter generator.
        
        Args:
            gemini_client: GeminiClient instance
            contact_name: Your name
            contact_email: Your email
            contact_phone: Your phone number (optional)
            contact_address: Your address (optional)
        """
        self.gemini_client = gemini_client
        self.contact_name = contact_name
        self.contact_email = contact_email
        self.contact_phone = contact_phone
        self.contact_address = contact_address
        logger.info("Initialized CoverLetterGenerator")
    
    def generate_cover_letter(
        self,
        job_description: str,
        job_title: str,
        company_name: str,
        resume_text: Optional[str] = None
    ) -> str:
        """
        Generate a tailored cover letter.
        
        Args:
            job_description: Full job description
            job_title: Job title
            company_name: Company name
            resume_text: Resume text for context (optional)
        
        Returns:
            Generated cover letter text
        """
        prompt = self._create_cover_letter_prompt(
            job_description,
            job_title,
            company_name,
            resume_text
        )
        
        system_instruction = """You are an expert cover letter writer. Your task is to create a professional, 
compelling cover letter that:
1. Is personalized to the specific job and company
2. Highlights relevant experience and skills
3. Demonstrates genuine interest in the role
4. Maintains professional tone and structure
5. Avoids generic phrases and clichés
6. Is concise (typically 3-4 paragraphs)
7. Includes proper business letter formatting

Format the cover letter as a standard business letter with proper headers and closing."""
        
        try:
            cover_letter = self.gemini_client.generate_text(
                prompt,
                system_instruction=system_instruction,
                max_tokens=1500
            )
            logger.info(f"Generated cover letter for {job_title} at {company_name}")
            return cover_letter
        except Exception as e:
            logger.error(f"Error generating cover letter: {e}")
            raise
    
    def _create_cover_letter_prompt(
        self,
        job_description: str,
        job_title: str,
        company_name: str,
        resume_text: Optional[str]
    ) -> str:
        """Create prompt for cover letter generation."""
        contact_info = f"""
Your Contact Information:
Name: {self.contact_name}
Email: {self.contact_email}
"""
        if self.contact_phone:
            contact_info += f"Phone: {self.contact_phone}\n"
        if self.contact_address:
            contact_info += f"Address: {self.contact_address}\n"
        
        resume_context = ""
        if resume_text:
            resume_context = f"""
RESUME CONTEXT (for reference):
{resume_text[:1000]}  # Limit resume text to avoid token limits
"""
        
        prompt = f"""Generate a professional cover letter for the following position.

{contact_info}

JOB TITLE: {job_title}
COMPANY: {company_name}

JOB DESCRIPTION:
{job_description}

{resume_context}

Instructions:
1. Address the letter to the hiring manager (use "Dear Hiring Manager" if name unknown)
2. First paragraph: Express interest and mention the specific position
3. Middle paragraphs: Highlight relevant experience and skills that match the job requirements
4. Final paragraph: Express enthusiasm and request an interview
5. Use proper business letter format with your contact information at the top
6. Keep it concise (3-4 paragraphs, approximately 250-400 words)
7. Make it specific to this role and company, not generic
8. Show genuine interest and research about the company

Generate the cover letter:"""
        
        return prompt

