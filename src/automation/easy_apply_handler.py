"""Handler for LinkedIn Easy Apply automation."""

from typing import Optional, Dict
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import time
import logging

logger = logging.getLogger(__name__)


class EasyApplyHandler:
    """Handles LinkedIn Easy Apply automation."""
    
    def __init__(self, driver, contact_info: Dict[str, str]):
        """
        Initialize Easy Apply handler.
        
        Args:
            driver: Selenium WebDriver instance
            contact_info: Contact information dictionary
        """
        self.driver = driver
        self.contact_info = contact_info
    
    def check_easy_apply_available(self, job_url: str) -> bool:
        """
        Check if a job has Easy Apply available.
        
        Args:
            job_url: LinkedIn job URL
        
        Returns:
            True if Easy Apply is available
        """
        try:
            self.driver.get(job_url)
            time.sleep(3)
            
            # Look for Easy Apply button
            easy_apply_selectors = [
                "//button[contains(@aria-label, 'Easy Apply')]",
                "//button[contains(text(), 'Easy Apply')]",
                "//button[@data-control-name='jobdetails_topcard_inapply']",
                "button[data-control-name='jobdetails_topcard_inapply']"
            ]
            
            for selector in easy_apply_selectors:
                try:
                    if selector.startswith('//'):
                        element = self.driver.find_element(By.XPATH, selector)
                    else:
                        element = self.driver.find_element(By.CSS_SELECTOR, selector)
                    
                    if element.is_displayed():
                        logger.info(f"Easy Apply available for job: {job_url}")
                        return True
                except:
                    continue
            
            logger.info(f"Easy Apply not available for job: {job_url}")
            return False
        
        except Exception as e:
            logger.error(f"Error checking Easy Apply availability: {e}")
            return False
    
    def apply_easy_apply(
        self,
        job_url: str,
        resume_path: str,
        cover_letter_path: Optional[str] = None
    ) -> Dict[str, any]:
        """
        Apply to a job using LinkedIn Easy Apply.
        
        Args:
            job_url: LinkedIn job URL
            resume_path: Path to resume file
            cover_letter_path: Path to cover letter file (optional)
        
        Returns:
            Dictionary with application result
        """
        try:
            logger.info(f"Starting Easy Apply for: {job_url}")
            self.driver.get(job_url)
            time.sleep(3)
            
            # Click Easy Apply button
            easy_apply_button = WebDriverWait(self.driver, 15).until(
                EC.element_to_be_clickable((
                    By.XPATH,
                    "//button[contains(@aria-label, 'Easy Apply')] | //button[contains(text(), 'Easy Apply')] | //button[@data-control-name='jobdetails_topcard_inapply']"
                ))
            )
            easy_apply_button.click()
            time.sleep(2)
            
            # Handle multi-step Easy Apply form
            step = 1
            max_steps = 10  # Safety limit
            
            while step <= max_steps:
                logger.info(f"Processing Easy Apply step {step}...")
                
                # Check if we're on the review/submit step
                try:
                    submit_button = self.driver.find_element(
                        By.XPATH,
                        "//button[contains(@aria-label, 'Submit application')] | //button[contains(text(), 'Submit application')]"
                    )
                    if submit_button.is_displayed():
                        # We're on the final step
                        break
                except:
                    pass
                
                # Fill form fields in current step
                self._fill_easy_apply_fields(cover_letter_path)
                
                # Look for Next/Continue button
                try:
                    next_button = WebDriverWait(self.driver, 5).until(
                        EC.element_to_be_clickable((
                            By.XPATH,
                            "//button[contains(@aria-label, 'Continue')] | //button[contains(text(), 'Next')] | //button[contains(text(), 'Continue to next step')]"
                        ))
                    )
                    next_button.click()
                    time.sleep(2)
                    step += 1
                except TimeoutException:
                    # No next button, might be on last step
                    break
                
                # Check for error messages
                try:
                    error_element = self.driver.find_element(By.CLASS_NAME, "error")
                    if error_element.is_displayed():
                        error_text = error_element.text
                        logger.warning(f"Error in Easy Apply form: {error_text}")
                        return {
                            'success': False,
                            'error': error_text,
                            'step': step
                        }
                except:
                    pass
            
            # Submit application
            try:
                submit_button = WebDriverWait(self.driver, 10).until(
                    EC.element_to_be_clickable((
                        By.XPATH,
                        "//button[contains(@aria-label, 'Submit application')] | //button[contains(text(), 'Submit application')]"
                    ))
                )
                submit_button.click()
                time.sleep(3)
                
                # Check for success message
                try:
                    success_indicator = self.driver.find_element(
                        By.XPATH,
                        "//div[contains(text(), 'application')] | //div[contains(text(), 'submitted')]"
                    )
                    if success_indicator:
                        logger.info("Easy Apply submitted successfully")
                        return {'success': True, 'method': 'easy_apply'}
                except:
                    # Check URL change or other indicators
                    if "view" in self.driver.current_url.lower():
                        logger.info("Easy Apply appears to be submitted (URL changed)")
                        return {'success': True, 'method': 'easy_apply'}
                
                return {'success': True, 'method': 'easy_apply'}
            
            except TimeoutException:
                logger.warning("Could not find submit button")
                return {'success': False, 'error': 'Submit button not found'}
        
        except Exception as e:
            logger.error(f"Error in Easy Apply: {e}")
            return {'success': False, 'error': str(e), 'method': 'easy_apply'}
    
    def _fill_easy_apply_fields(self, cover_letter_path: Optional[str] = None):
        """Fill form fields in Easy Apply form."""
        try:
            # Fill phone number
            try:
                phone_field = self.driver.find_element(By.NAME, "phoneNumber")
                if not phone_field.get_attribute('value'):
                    phone_field.clear()
                    phone_field.send_keys(self.contact_info.get('phone', ''))
            except:
                pass
            
            # Fill resume upload (if not already uploaded)
            try:
                resume_inputs = self.driver.find_elements(By.CSS_SELECTOR, "input[type='file']")
                for resume_input in resume_inputs:
                    if resume_input.is_displayed():
                        resume_input.send_keys(resume_path)
                        time.sleep(2)
                        break
            except:
                pass
            
            # Fill cover letter if provided
            if cover_letter_path:
                try:
                    from ..utils.file_utils import read_text_from_file
                    cover_letter_text = read_text_from_file(cover_letter_path)
                    
                    if cover_letter_text:
                        # Look for cover letter textarea
                        cover_letter_fields = self.driver.find_elements(By.TAG_NAME, "textarea")
                        for field in cover_letter_fields:
                            placeholder = field.get_attribute('placeholder', '').lower()
                            if 'cover' in placeholder or 'letter' in placeholder or 'message' in placeholder:
                                field.clear()
                                field.send_keys(cover_letter_text)
                                break
                except Exception as e:
                    logger.warning(f"Could not fill cover letter: {e}")
            
            # Answer any questions (yes/no, dropdowns)
            self._answer_questions()
        
        except Exception as e:
            logger.warning(f"Error filling Easy Apply fields: {e}")
    
    def _answer_questions(self):
        """Answer common questions in Easy Apply form."""
        try:
            # Handle yes/no questions - default to "Yes" or first option
            radio_buttons = self.driver.find_elements(By.CSS_SELECTOR, "input[type='radio']")
            for radio in radio_buttons:
                if radio.is_displayed() and not radio.is_selected():
                    # Select first option (usually "Yes")
                    try:
                        radio.click()
                    except:
                        pass
            
            # Handle dropdowns - select first option
            selects = self.driver.find_elements(By.TAG_NAME, "select")
            for select in selects:
                if select.is_displayed():
                    try:
                        options = select.find_elements(By.TAG_NAME, "option")
                        if len(options) > 1:  # Skip if only placeholder
                            options[1].click()  # Select first real option
                    except:
                        pass
        
        except Exception as e:
            logger.warning(f"Error answering questions: {e}")

