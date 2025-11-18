"""Workday portal handler."""

from typing import Optional, Dict
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
import time
import logging

from .base_handler import BasePortalHandler

logger = logging.getLogger(__name__)


class WorkdayHandler(BasePortalHandler):
    """Handler for Workday application portals."""
    
    def submit(
        self,
        job_url: str,
        resume_path: str,
        cover_letter_path: Optional[str] = None
    ) -> Dict[str, any]:
        """Submit application to Workday portal."""
        driver = self.driver_manager.get_driver()
        
        try:
            logger.info(f"Submitting to Workday: {job_url}")
            driver.get(job_url)
            time.sleep(3)
            
            # Workday typically has an "Apply" button
            try:
                apply_button = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Apply')]"))
                )
                apply_button.click()
                time.sleep(2)
            except TimeoutException:
                logger.warning("Could not find Apply button, trying alternative selectors")
                # Try alternative selectors
                try:
                    apply_button = driver.find_element(By.CSS_SELECTOR, "button[data-automation-id='applyButton']")
                    apply_button.click()
                    time.sleep(2)
                except:
                    pass
            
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
            
            # Fill additional fields if needed
            # Workday forms can be complex, so we use form detector
            html = driver.page_source
            fields = self.form_detector.detect_form_fields(html)
            
            for field in fields:
                field_type = field.get('type', '')
                identifier = field.get('identifier', '')
                
                if field_type == 'text' and 'name' in identifier.lower():
                    try:
                        element = driver.find_element(By.NAME, identifier)
                        element.send_keys(self.contact_info.get('name', ''))
                    except:
                        pass
            
            # Submit application
            try:
                submit_button = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Submit')]"))
                )
                submit_button.click()
                time.sleep(3)
                
                # Check for success
                if "thank" in driver.page_source.lower() or "submitted" in driver.page_source.lower():
                    logger.info("Application submitted successfully to Workday")
                    return {'success': True, 'portal_type': 'workday'}
            except TimeoutException:
                logger.warning("Could not find Submit button")
            
            return {'success': False, 'error': 'Could not complete submission', 'portal_type': 'workday'}
        
        except Exception as e:
            logger.error(f"Error submitting to Workday: {e}")
            return {'success': False, 'error': str(e), 'portal_type': 'workday'}

