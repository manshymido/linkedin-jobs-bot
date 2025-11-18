"""Main entry point for the Job Search Automation Tool."""

import sys
import time
from pathlib import Path
from datetime import datetime
import logging

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.utils.config_loader import ConfigLoader
from src.utils.logger import setup_logger
from src.database.db_manager import DatabaseManager
from src.database.models import JobStatus, ApplicationStatus
from src.resume_generator.gemini_client import GeminiClient
from src.resume_generator.resume_generator import ResumeGenerator
from src.resume_generator.cover_letter_generator import CoverLetterGenerator
from src.resume_generator.document_exporter import DocumentExporter
from src.job_scraper.linkedin_scraper import LinkedInScraper
from src.automation.selenium_driver import SeleniumDriverManager
from src.automation.form_detector import FormDetector
from src.automation.application_submitter import ApplicationSubmitter
from src.automation.easy_apply_handler import EasyApplyHandler

logger = None


class JobSearchAutomation:
    """Main orchestrator for job search automation."""
    
    def __init__(self, config_path: str = "config/config.yaml"):
        """Initialize the automation system."""
        # Load configuration
        self.config = ConfigLoader(config_path)
        
        # Setup logging
        global logger
        log_file = self.config.get('logging.file', 'logs/job_search.log')
        log_level = self.config.get('logging.level', 'INFO')
        logger = setup_logger('JobSearchAutomation', log_file, log_level)
        
        logger.info("Initializing Job Search Automation Tool...")
        
        # Initialize database
        db_config = self.config.get_section('database')
        connection_string = (
            f"postgresql://{db_config['user']}:{db_config['password']}@"
            f"{db_config['host']}:{db_config['port']}/{db_config['name']}"
        )
        self.db_manager = DatabaseManager(connection_string)
        
        # Initialize Gemini client
        gemini_config = self.config.get_section('gemini')
        self.gemini_client = GeminiClient(
            api_key=gemini_config['api_key'],
            model=gemini_config.get('model', 'gemini-pro'),
            temperature=gemini_config.get('temperature', 0.7)
        )
        
        # Initialize resume generator components
        base_resume_path = self.config.get('paths.base_resume')
        self.resume_generator = ResumeGenerator(self.gemini_client, base_resume_path)
        
        contact_config = self.config.get_section('contact')
        self.cover_letter_generator = CoverLetterGenerator(
            self.gemini_client,
            contact_config['name'],
            contact_config['email'],
            contact_config.get('phone'),
            contact_config.get('address')
        )
        
        self.document_exporter = DocumentExporter(
            self.config.get('paths.generated_resumes', 'generated/resumes')
        )
        
        # Initialize Selenium components
        selenium_config = self.config.get_section('selenium')
        self.driver_manager = SeleniumDriverManager(
            headless=selenium_config.get('headless', False),
            implicit_wait=selenium_config.get('implicit_wait', 10),
            page_load_timeout=selenium_config.get('page_load_timeout', 30),
            user_agent=selenium_config.get('user_agent'),
            window_size=selenium_config.get('window_size', '1920,1080')
        )
        
        self.form_detector = FormDetector(self.gemini_client)
        
        self.application_submitter = ApplicationSubmitter(
            self.driver_manager,
            self.form_detector,
            contact_config
        )
        
        # Initialize Easy Apply handler
        self.easy_apply_handler = EasyApplyHandler(
            self.driver_manager.get_driver(),
            contact_config
        )
        
        # Initialize LinkedIn scraper
        linkedin_config = self.config.get_section('linkedin')
        self.linkedin_scraper = LinkedInScraper(
            self.driver_manager.get_driver(),
            linkedin_config['email'],
            linkedin_config['password'],
            max_pages=linkedin_config.get('max_pages', 5),
            delay_between_pages=linkedin_config.get('delay_between_pages', 3.0)
        )
        
        logger.info("Initialization complete")
    
    def scrape_linkedin_jobs(self, keywords: str = None, location: str = None):
        """
        Scrape jobs from LinkedIn.
        
        Args:
            keywords: Search keywords (uses config if not provided)
            location: Search location (uses config if not provided)
        """
        linkedin_config = self.config.get_section('linkedin')
        keywords = keywords or linkedin_config.get('search_keywords', 'Software Engineer')
        location = location or linkedin_config.get('search_location', 'United States')
        
        logger.info(f"Scraping LinkedIn jobs: keywords='{keywords}', location='{location}'")
        
        try:
            # Step 1: Scrape all jobs
            jobs = self.linkedin_scraper.search_jobs(keywords, location)
            logger.info(f"Scraped {len(jobs)} total jobs")
            
            # Step 2: Filter for Easy Apply jobs only
            logger.info("Filtering for Easy Apply jobs...")
            easy_apply_jobs = self.linkedin_scraper.filter_easy_apply_jobs(jobs)
            logger.info(f"Found {len(easy_apply_jobs)} Easy Apply jobs")
            
            # Step 3: Save only Easy Apply jobs to database
            for job_data in easy_apply_jobs:
                try:
                    # Get full job description
                    description = self.linkedin_scraper.get_job_description(job_data.get('url', ''))
                    
                    # Mark as Easy Apply in portal type
                    portal_type = 'linkedin_easy_apply'
                    
                    # Save to database
                    self.db_manager.add_job_listing(
                        title=job_data.get('title', ''),
                        company=job_data.get('company', ''),
                        url=job_data.get('url', ''),
                        description=description,
                        location=job_data.get('location'),
                        portal_type=portal_type
                    )
                    logger.info(f"Saved Easy Apply job: {job_data.get('title')} at {job_data.get('company')}")
                except Exception as e:
                    logger.error(f"Error saving job {job_data.get('url')}: {e}")
            
            logger.info(f"Scraped and saved {len(easy_apply_jobs)} Easy Apply jobs")
        
        except Exception as e:
            logger.error(f"Error scraping LinkedIn jobs: {e}")
            raise
    
    def process_jobs(self, auto_submit: bool = None):
        """
        Process pending jobs: generate resumes, cover letters, and submit applications.
        
        Args:
            auto_submit: Whether to automatically submit applications (uses config if not provided)
        """
        app_config = self.config.get_section('application')
        auto_submit = auto_submit if auto_submit is not None else app_config.get('auto_submit', True)
        
        # Get pending jobs
        pending_jobs = self.db_manager.get_pending_jobs()
        logger.info(f"Processing {len(pending_jobs)} pending jobs")
        
        for job in pending_jobs:
            try:
                logger.info(f"Processing job: {job.title} at {job.company}")
                
                # Update status to processing
                self.db_manager.update_job_status(job.id, JobStatus.PROCESSING)
                
                # Generate resume
                logger.info("Generating resume...")
                resume_text = self.resume_generator.generate_resume(
                    job_description=job.description or '',
                    job_title=job.title,
                    company_name=job.company
                )
                
                # Export resume
                resume_files = self.document_exporter.export_resume(
                    resume_text,
                    f"resume_{job.id}",
                    job.title,
                    job.company
                )
                logger.info(f"Resume exported: {resume_files['docx']}")
                
                # Update status
                self.db_manager.update_job_status(job.id, JobStatus.RESUME_GENERATED)
                
                # Generate cover letter
                logger.info("Generating cover letter...")
                cover_letter_text = self.cover_letter_generator.generate_cover_letter(
                    job_description=job.description or '',
                    job_title=job.title,
                    company_name=job.company,
                    resume_text=resume_text[:1000]  # Limit for context
                )
                
                # Export cover letter
                cover_letter_files = self.document_exporter.export_cover_letter(
                    cover_letter_text,
                    f"cover_letter_{job.id}",
                    job.title,
                    job.company
                )
                logger.info(f"Cover letter exported: {cover_letter_files['docx']}")
                
                # Update status
                self.db_manager.update_job_status(job.id, JobStatus.COVER_LETTER_GENERATED)
                
                # Create application record
                application = self.db_manager.create_application(
                    job_id=job.id,
                    resume_path=resume_files.get('pdf') or resume_files['docx'],
                    cover_letter_path=cover_letter_files.get('pdf') or cover_letter_files['docx']
                )
                
                # Submit application if auto_submit is enabled
                if auto_submit:
                    logger.info("Submitting application...")
                    
                    # Check if this is an Easy Apply job
                    if job.portal_type == 'linkedin_easy_apply':
                        # Use Easy Apply handler
                        result = self.easy_apply_handler.apply_easy_apply(
                            job_url=job.url,
                            resume_path=resume_files.get('pdf') or resume_files['docx'],
                            cover_letter_path=cover_letter_files.get('pdf') or cover_letter_files['docx']
                        )
                    else:
                        # Use regular application submitter for external portals
                        result = self.application_submitter.submit_application(
                            job_url=job.url,
                            resume_path=resume_files.get('pdf') or resume_files['docx'],
                            cover_letter_path=cover_letter_files.get('pdf') or cover_letter_files['docx'],
                            portal_type=job.portal_type
                        )
                    
                    if result.get('success'):
                        self.db_manager.update_application_status(
                            application.id,
                            ApplicationStatus.SUBMITTED
                        )
                        self.db_manager.update_job_status(job.id, JobStatus.APPLICATION_SUBMITTED)
                        logger.info(f"Successfully submitted application for {job.title}")
                    else:
                        self.db_manager.update_application_status(
                            application.id,
                            ApplicationStatus.FAILED,
                            error_message=result.get('error', 'Unknown error')
                        )
                        self.db_manager.update_job_status(job.id, JobStatus.APPLICATION_FAILED)
                        logger.error(f"Failed to submit application: {result.get('error')}")
                    
                    # Delay between applications
                    delay = app_config.get('delay_between_applications', 5)
                    time.sleep(delay)
                else:
                    logger.info("Auto-submit disabled, skipping application submission")
                    self.db_manager.update_application_status(
                        application.id,
                        ApplicationStatus.PENDING
                    )
            
            except Exception as e:
                logger.error(f"Error processing job {job.id}: {e}")
                self.db_manager.update_job_status(job.id, JobStatus.APPLICATION_FAILED)
                continue
    
    def retry_failed_applications(self):
        """Retry failed applications."""
        app_config = self.config.get_section('application')
        max_retries = app_config.get('max_retries', 3)
        
        failed_applications = self.db_manager.get_failed_applications(max_retries)
        logger.info(f"Retrying {len(failed_applications)} failed applications")
        
        for application in failed_applications:
            try:
                job = self.db_manager.get_job_listing(application.job_id)
                if not job:
                    continue
                
                logger.info(f"Retrying application for {job.title} at {job.company}")
                
                # Increment retry count
                self.db_manager.increment_retry_count(application.id)
                
                # Submit application
                result = self.application_submitter.submit_application(
                    job_url=job.url,
                    resume_path=application.resume_path,
                    cover_letter_path=application.cover_letter_path,
                    portal_type=job.portal_type
                )
                
                if result.get('success'):
                    self.db_manager.update_application_status(
                        application.id,
                        ApplicationStatus.SUBMITTED
                    )
                    logger.info(f"Successfully retried application for {job.title}")
                else:
                    self.db_manager.update_application_status(
                        application.id,
                        ApplicationStatus.FAILED,
                        error_message=result.get('error', 'Unknown error')
                    )
                    logger.error(f"Retry failed: {result.get('error')}")
            
            except Exception as e:
                logger.error(f"Error retrying application {application.id}: {e}")
                continue
    
    def run_full_workflow(self):
        """Run the complete workflow: scrape, generate, and submit."""
        try:
            logger.info("Starting full workflow...")
            
            # Step 1: Scrape LinkedIn jobs
            self.scrape_linkedin_jobs()
            
            # Step 2: Process jobs (generate resumes, cover letters, submit)
            self.process_jobs()
            
            # Step 3: Retry failed applications
            app_config = self.config.get_section('application')
            if app_config.get('retry_failed', True):
                self.retry_failed_applications()
            
            logger.info("Workflow completed successfully")
        
        except Exception as e:
            logger.error(f"Error in workflow: {e}")
            raise
        finally:
            # Cleanup
            self.driver_manager.close_driver()
    
    def cleanup(self):
        """Cleanup resources."""
        self.driver_manager.close_driver()


def main():
    """Main entry point."""
    automation = None
    try:
        automation = JobSearchAutomation()
        automation.run_full_workflow()
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)
    finally:
        if automation:
            automation.cleanup()


if __name__ == "__main__":
    main()

