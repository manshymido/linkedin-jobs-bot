"""Gemini API client wrapper for resume and cover letter generation."""

import google.generativeai as genai
from typing import Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)


class GeminiClient:
    """Client for interacting with Google Gemini API."""
    
    def __init__(self, api_key: str, model: str = "gemini-pro", temperature: float = 0.7):
        """
        Initialize Gemini client.
        
        Args:
            api_key: Google Gemini API key
            model: Model name to use
            temperature: Temperature for generation (0.0-1.0)
        """
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(model)
        self.temperature = temperature
        logger.info(f"Initialized Gemini client with model: {model}")
    
    def generate_text(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        max_tokens: Optional[int] = None
    ) -> str:
        """
        Generate text using Gemini API.
        
        Args:
            prompt: Input prompt
            system_instruction: Optional system instruction
            max_tokens: Maximum tokens to generate
        
        Returns:
            Generated text
        """
        try:
            generation_config = {
                "temperature": self.temperature,
            }
            if max_tokens:
                generation_config["max_output_tokens"] = max_tokens
            
            if system_instruction:
                # Combine system instruction with prompt
                full_prompt = f"{system_instruction}\n\n{prompt}"
            else:
                full_prompt = prompt
            
            response = self.model.generate_content(
                full_prompt,
                generation_config=generation_config
            )
            
            if response.text:
                logger.info("Successfully generated text from Gemini")
                return response.text
            else:
                logger.warning("Gemini returned empty response")
                return ""
        except Exception as e:
            logger.error(f"Error generating text with Gemini: {e}")
            raise
    
    def generate_structured_output(
        self,
        prompt: str,
        output_format: str = "text"
    ) -> str:
        """
        Generate structured output with format specification.
        
        Args:
            prompt: Input prompt
            output_format: Desired output format description
        
        Returns:
            Generated structured text
        """
        structured_prompt = f"""
{prompt}

Please format your response as: {output_format}
Ensure consistency and avoid duplication or hallucination.
"""
        return self.generate_text(structured_prompt)

