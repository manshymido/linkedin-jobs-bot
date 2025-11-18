"""LLM-powered form field detector using Gemini."""

from typing import List, Dict, Optional
from bs4 import BeautifulSoup
import json
import logging

from ..resume_generator.gemini_client import GeminiClient

logger = logging.getLogger(__name__)


class FormDetector:
    """Uses Gemini AI to detect and identify form fields in HTML."""
    
    def __init__(self, gemini_client: GeminiClient):
        """
        Initialize form detector.
        
        Args:
            gemini_client: GeminiClient instance
        """
        self.gemini_client = gemini_client
    
    def detect_form_fields(self, html_content: str) -> List[Dict[str, any]]:
        """
        Detect form fields in HTML using Gemini AI.
        
        Args:
            html_content: HTML content of the page
        
        Returns:
            List of detected form fields with metadata
        """
        try:
            # Parse HTML to extract form elements
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Get all form elements
            forms = soup.find_all('form')
            if not forms:
                logger.warning("No forms found in HTML")
                return []
            
            # Extract form HTML (limit size to avoid token limits)
            form_html = str(forms[0])[:5000]  # Limit to first 5000 chars
            
            prompt = self._create_detection_prompt(form_html)
            
            response = self.gemini_client.generate_text(
                prompt,
                system_instruction="You are an expert at analyzing HTML forms and identifying form fields. "
                                 "Your task is to identify all input fields, text areas, file uploads, "
                                 "and submit buttons in the provided HTML.",
                max_tokens=2000
            )
            
            # Parse JSON response
            fields = self._parse_response(response)
            logger.info(f"Detected {len(fields)} form fields")
            return fields
        
        except Exception as e:
            logger.error(f"Error detecting form fields: {e}")
            return []
    
    def _create_detection_prompt(self, form_html: str) -> str:
        """Create prompt for form field detection."""
        prompt = f"""Analyze the following HTML form and identify all form fields.

HTML Form:
{form_html}

For each form field, identify:
1. Field type (text, email, phone, textarea, file upload, checkbox, radio, select, submit button)
2. Field name/ID/class
3. Field label or placeholder text
4. Whether it's required
5. XPath or CSS selector if possible

Return your response as a JSON array with the following structure:
[
  {{
    "type": "text|email|phone|textarea|file|checkbox|radio|select|submit",
    "identifier": "name/id/class attribute",
    "label": "field label or placeholder",
    "required": true/false,
    "selector": "xpath or css selector",
    "value": "suggested value if type is known"
  }}
]

Only include actual form fields. Be specific about field types based on the HTML attributes and context.
"""
        return prompt
    
    def _parse_response(self, response: str) -> List[Dict[str, any]]:
        """Parse Gemini response into structured field list."""
        try:
            # Try to extract JSON from response
            # Remove markdown code blocks if present
            response = response.strip()
            if response.startswith("```"):
                # Extract JSON from code block
                lines = response.split('\n')
                json_start = None
                json_end = None
                for i, line in enumerate(lines):
                    if 'json' in line.lower() or '{' in line:
                        json_start = i + 1
                        break
                for i in range(len(lines) - 1, -1, -1):
                    if '}' in lines[i] and ']' in lines[i]:
                        json_end = i + 1
                        break
                
                if json_start and json_end:
                    response = '\n'.join(lines[json_start:json_end])
            
            # Parse JSON
            fields = json.loads(response)
            if isinstance(fields, list):
                return fields
            elif isinstance(fields, dict) and 'fields' in fields:
                return fields['fields']
            else:
                return [fields]
        
        except json.JSONDecodeError:
            logger.warning("Could not parse JSON response, attempting manual extraction")
            return self._manual_extraction(response)
        except Exception as e:
            logger.error(f"Error parsing response: {e}")
            return []
    
    def _manual_extraction(self, response: str) -> List[Dict[str, any]]:
        """Manually extract field information from text response."""
        fields = []
        # Basic extraction logic (can be enhanced)
        lines = response.split('\n')
        current_field = {}
        
        for line in lines:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            
            # Try to identify field information
            if 'type' in line.lower():
                # Extract type
                pass
            elif 'name' in line.lower() or 'id' in line.lower():
                # Extract identifier
                pass
        
        return fields
    
    def identify_field_type(self, field_html: str) -> str:
        """
        Identify the type of a specific field.
        
        Args:
            field_html: HTML of a single form field
        
        Returns:
            Field type (text, email, file, etc.)
        """
        prompt = f"""Identify the type of this form field:

{field_html}

Respond with only the field type: text, email, phone, textarea, file, checkbox, radio, select, or submit.
"""
        try:
            response = self.gemini_client.generate_text(prompt, max_tokens=10)
            return response.strip().lower()
        except Exception as e:
            logger.warning(f"Error identifying field type: {e}")
            return "text"

