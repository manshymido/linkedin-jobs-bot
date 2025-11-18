"""Main application submitter orchestrator."""

from typing import Optional, Dict
from pathlib import Path
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import time
import logging

from .selenium_driver import SeleniumDriverManager
from .form_detector import FormDetector
from .portal_handlers.workday import WorkdayHandler
from .portal_handlers.greenhouse import GreenhouseHandler
from .portal_handlers.lever import LeverHandler
from .portal_handlers.taleo import TaleoHandler
from .portal_handlers.generic import GenericHandler
from ..utils.retry_handler import retry_selenium_operation

logger = logging.getLogger(__name__)


class ApplicationSubmitter:
    """Orchestrates the job application submission process."""
    
    def __init__(
        self,
        driver_manager: SeleniumDriverManager,
        form_detector: FormDetector,
        contact_info: Dict[str, str]
    ):
        """
        Initialize application submitter.
        
        Args:
            driver_manager: SeleniumDriverManager instance
            form_detector: FormDetector instance
            contact_info: Dictionary with contact information (name, email, phone, address)
        """
        self.driver_manager = driver_manager
        self.form_detector = form_detector
        self.contact_info = contact_info
        
        # Initialize portal handlers
        self.workday_handler = WorkdayHandler(driver_manager, form_detector, contact_info)
        self.greenhouse_handler = GreenhouseHandler(driver_manager, form_detector, contact_info)
        self.lever_handler = LeverHandler(driver_manager, form_detector, contact_info)
        self.taleo_handler = TaleoHandler(driver_manager, form_detector, contact_info)
        self.generic_handler = GenericHandler(driver_manager, form_detector, contact_info)
    
    def detect_portal_type(self, url: str) -> str:
        """
        Detect the type of application portal from URL.
        
        Args:
            url: Job application URL
        
        Returns:
            Portal type (workday, greenhouse, lever, taleo, generic)
        """
        url_lower = url.lower()
        
        if 'workday' in url_lower or 'myworkdayjobs.com' in url_lower:
            return 'workday'
        elif 'greenhouse' in url_lower or 'boards.greenhouse.io' in url_lower:
            return 'greenhouse'
        elif 'lever' in url_lower or 'jobs.lever.co' in url_lower:
            return 'lever'
        elif 'taleo' in url_lower or 'taleo.net' in url_lower:
            return 'taleo'
        else:
            return 'generic'
    
    @retry_selenium_operation(max_retries=2)
    def submit_application(
        self,
        job_url: str,
        resume_path: str,
        cover_letter_path: Optional[str] = None,
        portal_type: Optional[str] = None
    ) -> Dict[str, any]:
        """
        Submit a job application.
        
        Args:
            job_url: Job application URL
            resume_path: Path to resume file
            cover_letter_path: Path to cover letter file (optional)
            portal_type: Portal type (auto-detected if not provided)
        
        Returns:
            Dictionary with submission result
        """
        driver = self.driver_manager.get_driver()
        
        try:
            # Detect portal type if not provided
            if not portal_type:
                portal_type = self.detect_portal_type(job_url)
            
            logger.info(f"Submitting application to {portal_type} portal: {job_url}")
            
            # Select appropriate handler
            handler = self._get_handler(portal_type)
            
            # Submit application
            result = handler.submit(
                job_url=job_url,
                resume_path=resume_path,
                cover_letter_path=cover_letter_path
            )
            
            return result
        
        except Exception as e:
            logger.error(f"Error submitting application: {e}")
            return {
                'success': False,
                'error': str(e),
                'portal_type': portal_type
            }
    
    def _get_handler(self, portal_type: str):
        """Get the appropriate portal handler."""
        handlers = {
            'workday': self.workday_handler,
            'greenhouse': self.greenhouse_handler,
            'lever': self.lever_handler,
            'taleo': self.taleo_handler,
            'generic': self.generic_handler
        }
        return handlers.get(portal_type, self.generic_handler)
    
    def fill_form_field(
        self,
        field_info: Dict[str, any],
        value: str
    ) -> bool:
        """
        Fill a form field based on detected field information.
        
        Args:
            field_info: Field information from form detector
            value: Value to fill
        
        Returns:
            True if successful
        """
        driver = self.driver_manager.get_driver()
        
        try:
            selector = field_info.get('selector', '')
            identifier = field_info.get('identifier', '')
            field_type = field_info.get('type', 'text')
            
            element = None
            
            # Try different selector strategies
            if selector.startswith('//'):
                # XPath
                element = driver.find_element(By.XPATH, selector)
            elif selector.startswith('#'):
                # ID
                element = driver.find_element(By.ID, selector[1:])
            elif selector.startswith('.'):
                # Class
                element = driver.find_element(By.CLASS_NAME, selector[1:])
            elif identifier:
                # Try by name, id, or class
                try:
                    element = driver.find_element(By.NAME, identifier)
                except:
                    try:
                        element = driver.find_element(By.ID, identifier)
                    except:
                        element = driver.find_element(By.CLASS_NAME, identifier)
            
            if not element:
                logger.warning(f"Could not find element for field: {field_info}")
                return False
            
            # Fill based on field type
            if field_type == 'file':
                element.send_keys(value)  # value should be file path
            elif field_type in ['checkbox', 'radio']:
                if not element.is_selected():
                    element.click()
            else:
                element.clear()
                element.send_keys(value)
            
            return True
        
        except Exception as e:
            logger.error(f"Error filling form field: {e}")
            return False

