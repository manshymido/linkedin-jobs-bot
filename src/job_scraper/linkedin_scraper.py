"""LinkedIn job scraper using Selenium."""

import time
from typing import List, Dict, Optional
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from bs4 import BeautifulSoup
import logging

from ..utils.retry_handler import retry_selenium_operation
from .linkedin_api_client import LinkedInAPIClient

logger = logging.getLogger(__name__)


class LinkedInScraper:
    """Scraper for LinkedIn job listings."""
    
    def __init__(
        self,
        driver: webdriver.Chrome,
        email: str,
        password: str,
        max_pages: int = 5,
        delay_between_pages: float = 3.0
    ):
        """
        Initialize LinkedIn scraper.
        
        Args:
            driver: Selenium WebDriver instance
            email: LinkedIn email
            password: LinkedIn password
            max_pages: Maximum pages to scrape
            delay_between_pages: Delay between page loads (seconds)
        """
        self.driver = driver
        self.email = email
        self.password = password
        self.max_pages = max_pages
        self.delay_between_pages = delay_between_pages
        self.logged_in = False
        self.api_client = None  # Will be initialized after login
    
    def login(self):
        """Log in to LinkedIn."""
        if self.logged_in:
            return
        
        try:
            logger.info("Logging in to LinkedIn...")
            self.driver.get("https://www.linkedin.com/login")
            time.sleep(3)  # Increased wait time
            
            # Enter email
            email_field = WebDriverWait(self.driver, 15).until(
                EC.presence_of_element_located((By.ID, "username"))
            )
            email_field.clear()
            email_field.send_keys(self.email)
            time.sleep(1)
            
            # Enter password
            password_field = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.ID, "password"))
            )
            password_field.clear()
            password_field.send_keys(self.password)
            time.sleep(1)
            
            # Click login button
            login_button = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, "//button[@type='submit']"))
            )
            login_button.click()
            
            # Wait for login to complete (longer wait for potential CAPTCHA)
            logger.info("Waiting for login to complete...")
            time.sleep(8)
            
            # Check if login was successful
            current_url = self.driver.current_url
            if "feed" in current_url or "linkedin.com/in" in current_url or "linkedin.com/feed" in current_url:
                self.logged_in = True
                logger.info("Successfully logged in to LinkedIn")
                # Initialize API client with session cookies
                self._initialize_api_client()
            elif "challenge" in current_url or "captcha" in current_url.lower():
                logger.warning("LinkedIn may require CAPTCHA verification. Please complete it manually in the browser.")
                input("Press Enter after completing CAPTCHA/verification...")
                self.logged_in = True
                self._initialize_api_client()
            else:
                logger.warning(f"Login status unclear. Current URL: {current_url}")
                logger.warning("If login failed, you may need to complete CAPTCHA manually")
                # Try to initialize API client anyway
                self._initialize_api_client()
        except TimeoutException as e:
            logger.error(f"Timeout during LinkedIn login: {e}")
            logger.info("Please check the browser window and complete login manually if needed")
            input("Press Enter after completing login manually...")
            self.logged_in = True
            self._initialize_api_client()
        except Exception as e:
            logger.error(f"Error logging in to LinkedIn: {e}")
            logger.info("Please check the browser window and complete login manually if needed")
            input("Press Enter after completing login manually...")
            self.logged_in = True
            self._initialize_api_client()
    
    def _initialize_api_client(self):
        """Initialize API client with cookies from Selenium session."""
        try:
            # Extract cookies from Selenium session
            selenium_cookies = {}
            for cookie in self.driver.get_cookies():
                selenium_cookies[cookie['name']] = cookie['value']
            
            # Initialize API client with cookies
            self.api_client = LinkedInAPIClient(session_cookies=selenium_cookies)
            self.api_client.update_cookies(selenium_cookies)  # Update CSRF token
            logger.info("LinkedIn API client initialized with session cookies")
        except Exception as e:
            logger.warning(f"Could not initialize API client: {e}")
            self.api_client = None
    
    @retry_selenium_operation(max_retries=3)
    def search_jobs(
        self,
        keywords: str,
        location: str = "United States",
        use_api: bool = True
    ) -> List[Dict[str, any]]:
        """
        Search for jobs on LinkedIn using hybrid approach (API + Selenium fallback).
        
        Args:
            keywords: Job search keywords
            location: Location for job search
            use_api: Whether to try API first (falls back to Selenium if API fails)
        
        Returns:
            List of job dictionaries
        """
        if not self.logged_in:
            self.login()
        
        # Try API first if available
        if use_api and self.api_client:
            try:
                logger.info("Attempting to fetch jobs via LinkedIn API...")
                api_jobs = self.api_client.search_jobs(
                    keywords=keywords,
                    location=location,
                    limit=self.max_pages * 25
                )
                
                if api_jobs:
                    logger.info(f"Successfully fetched {len(api_jobs)} jobs via API")
                    # Convert API format to our format and verify Easy Apply
                    jobs = self._process_api_jobs(api_jobs)
                    return jobs
                else:
                    logger.warning("API returned no jobs, falling back to Selenium scraping")
            except Exception as e:
                logger.warning(f"API fetch failed: {e}, falling back to Selenium scraping")
        
        # Fallback to Selenium scraping
        logger.info("Using Selenium scraping method...")
        jobs = []
        base_url = "https://www.linkedin.com/jobs/search"
        
        try:
            for page in range(self.max_pages):
                logger.info(f"Scraping LinkedIn page {page + 1}/{self.max_pages}")
                
                # Construct search URL
                url = f"{base_url}?keywords={keywords.replace(' ', '%20')}&location={location.replace(' ', '%20')}&start={page * 25}"
                
                self.driver.get(url)
                time.sleep(self.delay_between_pages)
                
                # Scroll to load more jobs
                self._scroll_page()
                
                # Extract job listings from current page
                page_jobs = self._extract_jobs_from_page()
                jobs.extend(page_jobs)
                
                logger.info(f"Found {len(page_jobs)} jobs on page {page + 1}")
                
                # Check if there are more pages
                if len(page_jobs) < 25:
                    break
            
            logger.info(f"Total jobs scraped via Selenium: {len(jobs)}")
            return jobs
        
        except Exception as e:
            logger.error(f"Error searching LinkedIn jobs: {e}")
            raise
    
    def _process_api_jobs(self, api_jobs: List[Dict[str, any]]) -> List[Dict[str, any]]:
        """
        Process API jobs and verify Easy Apply status using Selenium.
        
        Args:
            api_jobs: Jobs fetched from API
        
        Returns:
            Processed job list with Easy Apply status verified
        """
        processed_jobs = []
        
        for job in api_jobs:
            # Ensure URL is complete
            if not job.get('url', '').startswith('http'):
                job_id = job.get('job_id', '')
                if job_id:
                    job['url'] = f"https://www.linkedin.com/jobs/view/{job_id}"
            
            # Verify Easy Apply status by checking the page
            try:
                self.driver.get(job.get('url', ''))
                time.sleep(1)
                
                # Check for Easy Apply button
                easy_apply_selectors = [
                    "//button[contains(@aria-label, 'Easy Apply')]",
                    "//button[contains(text(), 'Easy Apply')]",
                    "//button[@data-control-name='jobdetails_topcard_inapply']"
                ]
                
                has_easy_apply = False
                for selector in easy_apply_selectors:
                    try:
                        element = self.driver.find_element(By.XPATH, selector)
                        if element.is_displayed():
                            has_easy_apply = True
                            break
                    except:
                        continue
                
                job['easy_apply'] = has_easy_apply
                processed_jobs.append(job)
            
            except Exception as e:
                logger.warning(f"Error verifying Easy Apply for {job.get('url')}: {e}")
                # Add job anyway, will be checked later during filtering
                job['easy_apply'] = False
                processed_jobs.append(job)
        
        return processed_jobs
    
    def _scroll_page(self):
        """Scroll page to load dynamic content."""
        try:
            # Scroll down gradually
            for i in range(3):
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(1)
            
            # Scroll back to top
            self.driver.execute_script("window.scrollTo(0, 0);")
            time.sleep(1)
        except Exception as e:
            logger.warning(f"Error scrolling page: {e}")
    
    def _extract_jobs_from_page(self) -> List[Dict[str, any]]:
        """Extract job listings from current page."""
        jobs = []
        
        try:
            # Wait for job listings to load (increased timeout)
            WebDriverWait(self.driver, 20).until(
                EC.presence_of_element_located((By.CLASS_NAME, "jobs-search-results-list"))
            )
            
            # Get page source and parse with BeautifulSoup
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            
            # Find job cards (LinkedIn structure may vary)
            job_cards = soup.find_all('div', {'class': 'job-search-card'}) or \
                       soup.find_all('li', {'class': 'jobs-search-results__list-item'}) or \
                       soup.find_all('div', {'data-job-id': True})
            
            for card in job_cards:
                try:
                    job_data = self._parse_job_card(card)
                    if job_data:
                        jobs.append(job_data)
                except Exception as e:
                    logger.warning(f"Error parsing job card: {e}")
                    continue
        
        except TimeoutException:
            logger.warning("Timeout waiting for job listings")
        except Exception as e:
            logger.error(f"Error extracting jobs from page: {e}")
        
        return jobs
    
    def _parse_job_card(self, card) -> Optional[Dict[str, any]]:
        """Parse a single job card element."""
        try:
            job_data = {}
            
            # Extract job title
            title_elem = card.find('a', {'class': 'job-search-card__link'}) or \
                        card.find('h3', {'class': 'base-search-card__title'}) or \
                        card.find('a', {'data-tracking-control-name': True})
            if title_elem:
                job_data['title'] = title_elem.get_text(strip=True)
                # Extract URL
                href = title_elem.get('href', '')
                if href:
                    if href.startswith('/'):
                        job_data['url'] = f"https://www.linkedin.com{href}"
                    else:
                        job_data['url'] = href
            
            # Extract company name
            company_elem = card.find('a', {'class': 'job-search-card__subtitle-link'}) or \
                          card.find('h4', {'class': 'base-search-card__subtitle'}) or \
                          card.find('a', {'data-tracking-control-name': 'public_jobs_jserp-result_job-search-card-subtitle'})
            if company_elem:
                job_data['company'] = company_elem.get_text(strip=True)
            
            # Extract location
            location_elem = card.find('span', {'class': 'job-search-card__location'}) or \
                           card.find('span', {'class': 'job-search-card__metadata-item'})
            if location_elem:
                job_data['location'] = location_elem.get_text(strip=True)
            
            # Extract posted date (if available)
            date_elem = card.find('time') or card.find('span', {'class': 'job-search-card__listdate'})
            if date_elem:
                job_data['posted_date'] = date_elem.get('datetime') or date_elem.get_text(strip=True)
            
            # Check for Easy Apply indicator
            easy_apply_elem = card.find('span', string=lambda text: text and 'Easy Apply' in text) or \
                            card.find('li-icon', {'type': 'easy-apply-icon'}) or \
                            card.find('span', {'class': 'job-search-card__easy-apply-label'})
            job_data['easy_apply'] = easy_apply_elem is not None
            
            # Only return if we have essential data
            if job_data.get('title') and job_data.get('url'):
                return job_data
        
        except Exception as e:
            logger.warning(f"Error parsing job card: {e}")
        
        return None
    
    def filter_easy_apply_jobs(self, jobs: List[Dict[str, any]]) -> List[Dict[str, any]]:
        """
        Filter jobs to only include Easy Apply jobs.
        Also checks Easy Apply availability by visiting each job page.
        
        Args:
            jobs: List of job dictionaries
        
        Returns:
            Filtered list containing only Easy Apply jobs
        """
        easy_apply_jobs = []
        
        for job in jobs:
            url = job.get('url', '')
            if not url:
                continue
            
            # First check if marked as Easy Apply in card
            if job.get('easy_apply', False):
                easy_apply_jobs.append(job)
                continue
            
            # Verify by checking the job page
            try:
                self.driver.get(url)
                time.sleep(2)
                
                # Look for Easy Apply button
                easy_apply_selectors = [
                    "//button[contains(@aria-label, 'Easy Apply')]",
                    "//button[contains(text(), 'Easy Apply')]",
                    "//button[@data-control-name='jobdetails_topcard_inapply']"
                ]
                
                for selector in easy_apply_selectors:
                    try:
                        element = self.driver.find_element(By.XPATH, selector)
                        if element.is_displayed():
                            job['easy_apply'] = True
                            easy_apply_jobs.append(job)
                            logger.info(f"Confirmed Easy Apply for: {job.get('title')}")
                            break
                    except:
                        continue
            
            except Exception as e:
                logger.warning(f"Error checking Easy Apply for {url}: {e}")
                continue
        
        logger.info(f"Filtered {len(easy_apply_jobs)} Easy Apply jobs from {len(jobs)} total jobs")
        return easy_apply_jobs
    
    def get_job_description(self, job_url: str) -> Optional[str]:
        """
        Get full job description from job URL.
        
        Args:
            job_url: LinkedIn job URL
        
        Returns:
            Job description text
        """
        try:
            logger.info(f"Fetching job description from {job_url}")
            self.driver.get(job_url)
            time.sleep(3)
            
            # Wait for job description to load
            try:
                description_elem = WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.CLASS_NAME, "description__text"))
                )
                return description_elem.text
            except TimeoutException:
                # Try alternative selectors
                soup = BeautifulSoup(self.driver.page_source, 'html.parser')
                description_elem = soup.find('div', {'class': 'description__text'}) or \
                                 soup.find('div', {'class': 'show-more-less-html__markup'})
                if description_elem:
                    return description_elem.get_text(strip=True)
            
            logger.warning(f"Could not find job description for {job_url}")
            return None
        
        except Exception as e:
            logger.error(f"Error fetching job description: {e}")
            return None

