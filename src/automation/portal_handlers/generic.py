"""Generic portal handler for unknown application portals."""

from typing import Optional, Dict
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
import time
import logging

from .base_handler import BasePortalHandler

logger = logging.getLogger(__name__)


class GenericHandler(BasePortalHandler):
    """Generic handler for unknown application portals using AI form detection."""
    
    def submit(
        self,
        job_url: str,
        resume_path: str,
        cover_letter_path: Optional[str] = None
    ) -> Dict[str, any]:
        """Submit application to generic portal using AI form detection."""
        driver = self.driver_manager.get_driver()
        
        try:
            logger.info(f"Submitting to generic portal: {job_url}")
            driver.get(job_url)
            time.sleep(3)
            
            # Use form detector to identify fields
            html = driver.page_source
            fields = self.form_detector.detect_form_fields(html)
            
            logger.info(f"Detected {len(fields)} form fields")
            
            # Fill detected fields
            for field in fields:
                field_type = field.get('type', '')
                identifier = field.get('identifier', '')
                label = field.get('label', '').lower()
                
                # Determine value based on field type and label
                value = self._get_field_value(field_type, identifier, label)
                
                if value:
                    try:
                        # Try to find and fill the field
                        element = None
                        
                        # Try by name
                        if identifier:
                            try:
                                element = driver.find_element(By.NAME, identifier)
                            except:
                                try:
                                    element = driver.find_element(By.ID, identifier)
                                except:
                                    pass
                        
                        if element:
                            if field_type == 'file':
                                element.send_keys(value)
                            elif field_type in ['checkbox', 'radio']:
                                if not element.is_selected():
                                    element.click()
                            else:
                                element.clear()
                                element.send_keys(value)
                            
                            logger.info(f"Filled field: {identifier or label}")
                            time.sleep(0.5)
                    except Exception as e:
                        logger.warning(f"Could not fill field {identifier}: {e}")
            
            # Upload resume
            try:
                resume_inputs = driver.find_elements(By.CSS_SELECTOR, "input[type='file']")
                if resume_inputs:
                    resume_inputs[0].send_keys(resume_path)
                    logger.info("Resume uploaded")
                    time.sleep(2)
            except Exception as e:
                logger.warning(f"Could not upload resume: {e}")
            
            # Fill cover letter if provided
            if cover_letter_path:
                try:
                    from ...utils.file_utils import read_text_from_file
                    cover_letter_text = read_text_from_file(cover_letter_path)
                    
                    if cover_letter_text:
                        # Look for textarea fields that might be for cover letter
                        textareas = driver.find_elements(By.TAG_NAME, "textarea")
                        for textarea in textareas:
                            placeholder = textarea.get_attribute('placeholder', '').lower()
                            name = textarea.get_attribute('name', '').lower()
                            if 'cover' in placeholder or 'letter' in placeholder or 'cover' in name:
                                textarea.send_keys(cover_letter_text)
                                logger.info("Cover letter filled")
                                break
                except Exception as e:
                    logger.warning(f"Could not fill cover letter: {e}")
            
            # Find and click submit button
            try:
                submit_selectors = [
                    "//button[contains(text(), 'Submit')]",
                    "//button[contains(text(), 'Apply')]",
                    "//input[@type='submit']",
                    "//button[@type='submit']",
                    "button[type='submit']",
                    "input[type='submit']"
                ]
                
                submit_button = None
                for selector in submit_selectors:
                    try:
                        if selector.startswith('//'):
                            submit_button = driver.find_element(By.XPATH, selector)
                        else:
                            submit_button = driver.find_element(By.CSS_SELECTOR, selector)
                        break
                    except:
                        continue
                
                if submit_button:
                    submit_button.click()
                    time.sleep(3)
                    
                    # Check for success
                    if "thank" in driver.page_source.lower() or "submitted" in driver.page_source.lower():
                        logger.info("Application submitted successfully")
                        return {'success': True, 'portal_type': 'generic'}
                else:
                    logger.warning("Could not find Submit button")
            except Exception as e:
                logger.warning(f"Error submitting: {e}")
            
            return {'success': False, 'error': 'Could not complete submission', 'portal_type': 'generic'}
        
        except Exception as e:
            logger.error(f"Error submitting to generic portal: {e}")
            return {'success': False, 'error': str(e), 'portal_type': 'generic'}
    
    def _get_field_value(self, field_type: str, identifier: str, label: str) -> Optional[str]:
        """Determine appropriate value for a field based on its type and label."""
        identifier_lower = identifier.lower()
        label_lower = label.lower()
        
        # Name fields
        if field_type == 'text' and ('name' in identifier_lower or 'name' in label_lower):
            return self.contact_info.get('name', '')
        
        # Email fields
        if field_type == 'email' or 'email' in identifier_lower or 'email' in label_lower:
            return self.contact_info.get('email', '')
        
        # Phone fields
        if field_type == 'phone' or 'phone' in identifier_lower or 'phone' in label_lower:
            return self.contact_info.get('phone', '')
        
        # Address fields
        if 'address' in identifier_lower or 'address' in label_lower:
            return self.contact_info.get('address', '')
        
        # File upload fields
        if field_type == 'file':
            # This will be handled separately
            return None
        
        return None

