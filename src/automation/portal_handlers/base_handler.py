"""Base handler class for portal handlers."""

from abc import ABC, abstractmethod
from typing import Optional, Dict
from selenium.webdriver.common.by import By
import logging

logger = logging.getLogger(__name__)


class BasePortalHandler(ABC):
    """Base class for portal-specific handlers."""
    
    def __init__(self, driver_manager, form_detector, contact_info: Dict[str, str]):
        """
        Initialize base handler.
        
        Args:
            driver_manager: SeleniumDriverManager instance
            form_detector: FormDetector instance
            contact_info: Contact information dictionary
        """
        self.driver_manager = driver_manager
        self.form_detector = form_detector
        self.contact_info = contact_info
    
    @abstractmethod
    def submit(
        self,
        job_url: str,
        resume_path: str,
        cover_letter_path: Optional[str] = None
    ) -> Dict[str, any]:
        """
        Submit application to this portal.
        
        Args:
            job_url: Job application URL
            resume_path: Path to resume file
            cover_letter_path: Path to cover letter file (optional)
        
        Returns:
            Dictionary with submission result
        """
        pass
    
    def fill_contact_fields(self):
        """Fill standard contact information fields."""
        driver = self.driver_manager.get_driver()
        
        # Common field mappings
        field_mappings = {
            'name': ['name', 'full_name', 'first_name', 'firstName'],
            'email': ['email', 'email_address', 'e-mail'],
            'phone': ['phone', 'phone_number', 'telephone', 'mobile'],
            'address': ['address', 'street_address', 'location']
        }
        
        for field_type, possible_names in field_mappings.items():
            value = self.contact_info.get(field_type, '')
            if not value:
                continue
            
            for name in possible_names:
                try:
                    # Try by name attribute
                    element = driver.find_element(By.NAME, name)
                    element.clear()
                    element.send_keys(value)
                    logger.info(f"Filled {field_type} field")
                    break
                except:
                    try:
                        # Try by ID
                        element = driver.find_element(By.ID, name)
                        element.clear()
                        element.send_keys(value)
                        logger.info(f"Filled {field_type} field")
                        break
                    except:
                        continue

