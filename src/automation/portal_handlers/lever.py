"""Lever portal handler."""

from typing import Optional, Dict
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
import time
import logging

from .base_handler import BasePortalHandler

logger = logging.getLogger(__name__)


class LeverHandler(BasePortalHandler):
    """Handler for Lever application portals."""
    
    def submit(
        self,
        job_url: str,
        resume_path: str,
        cover_letter_path: Optional[str] = None
    ) -> Dict[str, any]:
        """Submit application to Lever portal."""
        driver = self.driver_manager.get_driver()
        
        try:
            logger.info(f"Submitting to Lever: {job_url}")
            driver.get(job_url)
            time.sleep(3)
            
            # Lever forms are typically straightforward
            # Fill name
            try:
                name_field = WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.NAME, "name"))
                )
                name_field.send_keys(self.contact_info.get('name', ''))
            except TimeoutException:
                try:
                    name_field = driver.find_element(By.ID, "name")
                    name_field.send_keys(self.contact_info.get('name', ''))
                except:
                    logger.warning("Could not find name field")
            
            # Fill email
            try:
                email_field = driver.find_element(By.NAME, "email")
                email_field.send_keys(self.contact_info.get('email', ''))
            except:
                try:
                    email_field = driver.find_element(By.ID, "email")
                    email_field.send_keys(self.contact_info.get('email', ''))
                except:
                    logger.warning("Could not find email field")
            
            # Fill phone (optional)
            try:
                phone_field = driver.find_element(By.NAME, "phone")
                phone_field.send_keys(self.contact_info.get('phone', ''))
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
                        cover_letter_field = driver.find_element(By.NAME, "comments")
                        cover_letter_field.send_keys(cover_letter_text)
                except:
                    try:
                        from ...utils.file_utils import read_text_from_file
                        cover_letter_text = read_text_from_file(cover_letter_path)
                        if cover_letter_text:
                            cover_letter_field = driver.find_element(By.ID, "comments")
                            cover_letter_field.send_keys(cover_letter_text)
                    except:
                        logger.warning("Could not find cover letter field")
            
            # Submit application
            try:
                submit_button = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, "button[type='submit'], input[type='submit']"))
                )
                submit_button.click()
                time.sleep(3)
                
                # Check for success
                if "thank" in driver.page_source.lower() or "submitted" in driver.page_source.lower():
                    logger.info("Application submitted successfully to Lever")
                    return {'success': True, 'portal_type': 'lever'}
            except TimeoutException:
                logger.warning("Could not find Submit button")
            
            return {'success': False, 'error': 'Could not complete submission', 'portal_type': 'lever'}
        
        except Exception as e:
            logger.error(f"Error submitting to Lever: {e}")
            return {'success': False, 'error': str(e), 'portal_type': 'lever'}

