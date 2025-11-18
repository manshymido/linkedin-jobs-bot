"""Resume generator using Gemini AI."""

from typing import Optional, Dict
from pathlib import Path
import logging

from .gemini_client import GeminiClient
from .pdf_parser import PDFParser

logger = logging.getLogger(__name__)


class ResumeGenerator:
    """Generates ATS-safe resumes tailored to job descriptions."""
    
    def __init__(self, gemini_client: GeminiClient, base_resume_path: str):
        """
        Initialize resume generator.
        
        Args:
            gemini_client: GeminiClient instance
            base_resume_path: Path to base resume PDF
        """
        self.gemini_client = gemini_client
        self.pdf_parser = PDFParser(base_resume_path)
        self.base_resume_text = self.pdf_parser.extract_text()
        logger.info("Initialized ResumeGenerator")
    
    def generate_resume(
        self,
        job_description: str,
        job_title: Optional[str] = None,
        company_name: Optional[str] = None
    ) -> str:
        """
        Generate an ATS-safe resume tailored to a job description.
        
        Args:
            job_description: Full job description text
            job_title: Job title (optional)
            company_name: Company name (optional)
        
        Returns:
            Generated resume text
        """
        prompt = self._create_resume_prompt(job_description, job_title, company_name)
        
        system_instruction = """You are an expert resume writer specializing in ATS (Applicant Tracking System) optimization. 
Your task is to create a professional, ATS-safe resume that:
1. Maintains consistency with the base resume provided
2. Incorporates relevant keywords from the job description naturally
3. Uses standard section headers (Experience, Education, Skills, etc.)
4. Avoids duplication or hallucination of information
5. Maintains professional formatting and structure
6. Is optimized for ATS parsing systems

Format the resume in plain text with clear section headers."""
        
        try:
            resume_text = self.gemini_client.generate_text(
                prompt,
                system_instruction=system_instruction,
                max_tokens=2048
            )
            logger.info(f"Generated resume for {job_title or 'job'}")
            return resume_text
        except Exception as e:
            logger.error(f"Error generating resume: {e}")
            raise
    
    def _create_resume_prompt(
        self,
        job_description: str,
        job_title: Optional[str],
        company_name: Optional[str]
    ) -> str:
        """Create prompt for resume generation."""
        job_context = ""
        if job_title:
            job_context += f"Job Title: {job_title}\n"
        if company_name:
            job_context += f"Company: {company_name}\n"
        
        prompt = f"""Based on the following base resume and job description, generate an optimized, ATS-safe resume.

BASE RESUME:
{self.base_resume_text}

{job_context}
JOB DESCRIPTION:
{job_description}

Instructions:
1. Keep all factual information from the base resume (name, contact info, actual work experience, education, skills)
2. Reorder and emphasize sections to match the job requirements
3. Incorporate relevant keywords from the job description naturally
4. Ensure the resume is ATS-friendly (no complex formatting, standard section headers)
5. Maintain professional tone and structure
6. Do not add any false information or experiences
7. Format with clear section headers: CONTACT INFORMATION, SUMMARY, EXPERIENCE, EDUCATION, SKILLS, etc.

Generate the optimized resume:"""
        
        return prompt

