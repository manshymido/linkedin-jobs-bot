"""Selenium WebDriver manager with configuration and error handling."""

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
from webdriver_manager.chrome import ChromeDriverManager
import logging

logger = logging.getLogger(__name__)


class SeleniumDriverManager:
    """Manages Selenium WebDriver instances with proper configuration."""
    
    def __init__(
        self,
        headless: bool = True,
        implicit_wait: int = 10,
        page_load_timeout: int = 30,
        script_timeout: int = 30,
        user_agent: str = None,
        window_size: str = "1920,1080"
    ):
        """
        Initialize Selenium driver manager.
        
        Args:
            headless: Run browser in headless mode
            implicit_wait: Implicit wait time in seconds
            page_load_timeout: Page load timeout in seconds
            script_timeout: Script timeout in seconds
            user_agent: Custom user agent string
            window_size: Window size as "width,height"
        """
        self.headless = headless
        self.implicit_wait = implicit_wait
        self.page_load_timeout = page_load_timeout
        self.script_timeout = script_timeout
        self.user_agent = user_agent
        self.window_size = window_size
        self.driver = None
    
    def create_driver(self) -> webdriver.Chrome:
        """
        Create and configure a Chrome WebDriver instance.
        
        Returns:
            Configured Chrome WebDriver
        """
        try:
            chrome_options = Options()
            
            if self.headless:
                chrome_options.add_argument("--headless")
            
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-blink-features=AutomationControlled")
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            if self.user_agent:
                chrome_options.add_argument(f"--user-agent={self.user_agent}")
            
            # Set window size
            width, height = self.window_size.split(',')
            chrome_options.add_argument(f"--window-size={width},{height}")
            
            # Additional options for stability
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--disable-extensions")
            chrome_options.add_argument("--disable-logging")
            chrome_options.add_argument("--log-level=3")
            
            # Initialize driver with ChromeDriverManager
            # Try multiple strategies to handle driver issues
            driver_initialized = False
            
            # Strategy 1: Try without specifying service (let Selenium auto-detect)
            # This is often more reliable on Windows
            try:
                logger.info("Attempting to use system ChromeDriver (auto-detect)...")
                self.driver = webdriver.Chrome(options=chrome_options)
                driver_initialized = True
                logger.info("ChromeDriver initialized successfully via auto-detect")
            
            except Exception as e1:
                logger.warning(f"Auto-detect failed: {e1}")
                
                # Strategy 2: Use ChromeDriverManager with cache clearing
                try:
                    import os
                    import shutil
                    from pathlib import Path
                    
                    # Clear webdriver-manager cache to force fresh download
                    cache_path = Path.home() / ".wdm"
                    if cache_path.exists():
                        logger.info("Clearing webdriver-manager cache to fix corrupted driver...")
                        try:
                            shutil.rmtree(cache_path)
                            logger.info("Cache cleared successfully")
                        except Exception as cache_error:
                            logger.warning(f"Could not clear cache: {cache_error}")
                    
                    driver_path = ChromeDriverManager().install()
                    logger.info(f"ChromeDriver downloaded to: {driver_path}")
                    
                    # Verify the driver file exists
                    if not os.path.exists(driver_path):
                        raise FileNotFoundError(f"ChromeDriver not found at {driver_path}")
                    
                    # Verify it's a valid executable (check file size)
                    file_size = os.path.getsize(driver_path)
                    if file_size < 1000:  # ChromeDriver should be at least a few KB
                        raise ValueError(f"ChromeDriver file appears corrupted (size: {file_size} bytes)")
                    
                    service = Service(driver_path)
                    self.driver = webdriver.Chrome(service=service, options=chrome_options)
                    driver_initialized = True
                    logger.info("ChromeDriver initialized successfully via ChromeDriverManager")
                
                except Exception as e2:
                    logger.error(f"ChromeDriverManager failed: {e2}")
                    
                    # Strategy 3: Try with explicit path if ChromeDriver is in PATH
                    try:
                        import subprocess
                        # Check if chromedriver is in PATH
                        result = subprocess.run(['where', 'chromedriver'], 
                                              capture_output=True, text=True, shell=True)
                        if result.returncode == 0 and result.stdout.strip():
                            chromedriver_path = result.stdout.strip().split('\n')[0]
                            logger.info(f"Found ChromeDriver in PATH: {chromedriver_path}")
                            service = Service(chromedriver_path)
                            self.driver = webdriver.Chrome(service=service, options=chrome_options)
                            driver_initialized = True
                            logger.info("ChromeDriver initialized successfully via PATH")
                    except Exception as e3:
                        logger.error(f"PATH detection failed: {e3}")
            
            if not driver_initialized:
                raise RuntimeError(
                    "Failed to initialize ChromeDriver. Please try:\n"
                    "1. Ensure Chrome browser is installed and up-to-date\n"
                    "2. Run: pip install --upgrade webdriver-manager selenium\n"
                    "3. Delete C:\\ChromeDriver\\chromedriver.exe if it exists (it may be corrupted)\n"
                    "4. Delete the cache folder: %USERPROFILE%\\.wdm\n"
                    "5. Restart and try again"
                )
            
            # Set timeouts
            self.driver.implicitly_wait(self.implicit_wait)
            self.driver.set_page_load_timeout(self.page_load_timeout)
            self.driver.set_script_timeout(self.script_timeout)
            
            # Execute script to hide webdriver property
            self.driver.execute_script(
                "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
            )
            
            logger.info("Chrome WebDriver created successfully")
            return self.driver
        
        except WebDriverException as e:
            logger.error(f"Error creating WebDriver: {e}")
            raise
    
    def get_driver(self) -> webdriver.Chrome:
        """Get existing driver or create a new one."""
        if self.driver is None:
            self.driver = self.create_driver()
        return self.driver
    
    def close_driver(self):
        """Close and cleanup WebDriver."""
        if self.driver:
            try:
                self.driver.quit()
                logger.info("WebDriver closed successfully")
            except Exception as e:
                logger.warning(f"Error closing WebDriver: {e}")
            finally:
                self.driver = None
    
    def wait_for_element(
        self,
        by,
        value,
        timeout: int = 10
    ):
        """
        Wait for an element to be present.
        
        Args:
            by: Selenium By locator
            value: Locator value
            timeout: Timeout in seconds
        
        Returns:
            WebElement if found
        """
        if not self.driver:
            raise RuntimeError("Driver not initialized")
        
        try:
            wait = WebDriverWait(self.driver, timeout)
            return wait.until(EC.presence_of_element_located((by, value)))
        except TimeoutException:
            logger.warning(f"Timeout waiting for element: {by}={value}")
            return None
    
    def wait_for_clickable(
        self,
        by,
        value,
        timeout: int = 10
    ):
        """
        Wait for an element to be clickable.
        
        Args:
            by: Selenium By locator
            value: Locator value
            timeout: Timeout in seconds
        
        Returns:
            WebElement if found and clickable
        """
        if not self.driver:
            raise RuntimeError("Driver not initialized")
        
        try:
            wait = WebDriverWait(self.driver, timeout)
            return wait.until(EC.element_to_be_clickable((by, value)))
        except TimeoutException:
            logger.warning(f"Timeout waiting for clickable element: {by}={value}")
            return None
    
    def __enter__(self):
        """Context manager entry."""
        self.get_driver()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close_driver()

