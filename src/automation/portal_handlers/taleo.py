"""Taleo portal handler."""

from typing import Optional, Dict
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
import time
import logging

from .base_handler import BasePortalHandler

logger = logging.getLogger(__name__)


class TaleoHandler(BasePortalHandler):
    """Handler for Taleo application portals."""
    
    def submit(
        self,
        job_url: str,
        resume_path: str,
        cover_letter_path: Optional[str] = None
    ) -> Dict[str, any]:
        """Submit application to Taleo portal."""
        driver = self.driver_manager.get_driver()
        
        try:
            logger.info(f"Submitting to Taleo: {job_url}")
            driver.get(job_url)
            time.sleep(3)
            
            # Taleo portals can be complex with multiple steps
            # Look for "Apply" or "Apply Now" button
            try:
                apply_button = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, "//a[contains(text(), 'Apply')] | //button[contains(text(), 'Apply')]"))
                )
                apply_button.click()
                time.sleep(3)
            except TimeoutException:
                logger.warning("Could not find Apply button")
            
            # Fill contact information
            self.fill_contact_fields()
            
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
            
            # Taleo forms can have multiple pages, so we navigate through them
            # Look for "Next" or "Continue" buttons
            try:
                next_button = driver.find_element(By.XPATH, "//button[contains(text(), 'Next')] | //button[contains(text(), 'Continue')]")
                next_button.click()
                time.sleep(2)
            except:
                pass
            
            # Submit application
            try:
                submit_button = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Submit')] | //input[@type='submit']"))
                )
                submit_button.click()
                time.sleep(3)
                
                # Check for success
                if "thank" in driver.page_source.lower() or "submitted" in driver.page_source.lower():
                    logger.info("Application submitted successfully to Taleo")
                    return {'success': True, 'portal_type': 'taleo'}
            except TimeoutException:
                logger.warning("Could not find Submit button")
            
            return {'success': False, 'error': 'Could not complete submission', 'portal_type': 'taleo'}
        
        except Exception as e:
            logger.error(f"Error submitting to Taleo: {e}")
            return {'success': False, 'error': str(e), 'portal_type': 'taleo'}

