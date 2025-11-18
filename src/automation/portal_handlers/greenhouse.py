"""Greenhouse portal handler."""

from typing import Optional, Dict
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
import time
import logging

from .base_handler import BasePortalHandler

logger = logging.getLogger(__name__)


class GreenhouseHandler(BasePortalHandler):
    """Handler for Greenhouse application portals."""
    
    def submit(
        self,
        job_url: str,
        resume_path: str,
        cover_letter_path: Optional[str] = None
    ) -> Dict[str, any]:
        """Submit application to Greenhouse portal."""
        driver = self.driver_manager.get_driver()
        
        try:
            logger.info(f"Submitting to Greenhouse: {job_url}")
            driver.get(job_url)
            time.sleep(3)
            
            # Greenhouse typically has straightforward form fields
            # Fill name
            try:
                first_name = WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.ID, "first_name"))
                )
                first_name.send_keys(self.contact_info.get('name', '').split()[0] if self.contact_info.get('name') else '')
            except TimeoutException:
                logger.warning("Could not find first_name field")
            
            try:
                last_name = driver.find_element(By.ID, "last_name")
                name_parts = self.contact_info.get('name', '').split()
                if len(name_parts) > 1:
                    last_name.send_keys(' '.join(name_parts[1:]))
            except:
                pass
            
            # Fill email
            try:
                email = driver.find_element(By.ID, "email")
                email.send_keys(self.contact_info.get('email', ''))
            except:
                try:
                    email = driver.find_element(By.NAME, "email")
                    email.send_keys(self.contact_info.get('email', ''))
                except:
                    logger.warning("Could not find email field")
            
            # Fill phone
            try:
                phone = driver.find_element(By.ID, "phone")
                phone.send_keys(self.contact_info.get('phone', ''))
            except:
                pass
            
            # Upload resume
            try:
                resume_input = WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='file']"))
                )
                resume_input.send_keys(resume_path)
                logger.info("Resume uploaded")
                time.sleep(2)
            except TimeoutException:
                logger.warning("Could not find resume upload field")
            
            # Fill cover letter if provided
            if cover_letter_path:
                try:
                    from ...utils.file_utils import read_text_from_file
                    cover_letter_text = read_text_from_file(cover_letter_path)
                    
                    if cover_letter_text:
                        # Try to find cover letter textarea
                        cover_letter_field = driver.find_element(By.ID, "cover_letter")
                        cover_letter_field.send_keys(cover_letter_text)
                except:
                    try:
                        from ...utils.file_utils import read_text_from_file
                        cover_letter_text = read_text_from_file(cover_letter_path)
                        if cover_letter_text:
                            cover_letter_field = driver.find_element(By.NAME, "cover_letter")
                            cover_letter_field.send_keys(cover_letter_text)
                    except:
                        logger.warning("Could not find cover letter field")
            
            # Submit application
            try:
                submit_button = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, "input[type='submit'], button[type='submit']"))
                )
                submit_button.click()
                time.sleep(3)
                
                # Check for success
                if "thank" in driver.page_source.lower() or "submitted" in driver.page_source.lower():
                    logger.info("Application submitted successfully to Greenhouse")
                    return {'success': True, 'portal_type': 'greenhouse'}
            except TimeoutException:
                logger.warning("Could not find Submit button")
            
            return {'success': False, 'error': 'Could not complete submission', 'portal_type': 'greenhouse'}
        
        except Exception as e:
            logger.error(f"Error submitting to Greenhouse: {e}")
            return {'success': False, 'error': str(e), 'portal_type': 'greenhouse'}

