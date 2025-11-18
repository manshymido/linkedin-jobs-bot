"""Database manager for PostgreSQL operations."""

from typing import List, Optional
from sqlalchemy import create_engine, and_
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import SQLAlchemyError
from datetime import datetime
import logging

from .models import Base, JobListing, Application, JobStatus, ApplicationStatus

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Manages database connections and operations."""
    
    def __init__(self, connection_string: str):
        """
        Initialize database manager.
        
        Args:
            connection_string: PostgreSQL connection string
        """
        self.engine = create_engine(connection_string, pool_pre_ping=True)
        self.SessionLocal = sessionmaker(bind=self.engine, autocommit=False, autoflush=False)
        self._create_tables()
    
    def _create_tables(self):
        """Create all database tables if they don't exist."""
        try:
            Base.metadata.create_all(bind=self.engine)
            logger.info("Database tables created/verified successfully")
        except SQLAlchemyError as e:
            logger.error(f"Error creating database tables: {e}")
            raise
    
    def get_session(self) -> Session:
        """Get a new database session."""
        return self.SessionLocal()
    
    # Job Listing Operations
    
    def add_job_listing(
        self,
        title: str,
        company: str,
        url: str,
        description: Optional[str] = None,
        location: Optional[str] = None,
        posted_date: Optional[datetime] = None,
        portal_type: Optional[str] = None
    ) -> JobListing:
        """
        Add a new job listing.
        
        Args:
            title: Job title
            company: Company name
            url: Job posting URL
            description: Job description
            location: Job location
            posted_date: Date job was posted
            portal_type: Type of application portal
        
        Returns:
            Created JobListing object
        """
        session = self.get_session()
        try:
            # Check if job already exists
            existing = session.query(JobListing).filter(JobListing.url == url).first()
            if existing:
                logger.info(f"Job listing already exists: {url}")
                return existing
            
            job = JobListing(
                title=title,
                company=company,
                url=url,
                description=description,
                location=location,
                posted_date=posted_date,
                portal_type=portal_type
            )
            session.add(job)
            session.commit()
            session.refresh(job)
            logger.info(f"Added job listing: {title} at {company}")
            return job
        except SQLAlchemyError as e:
            session.rollback()
            logger.error(f"Error adding job listing: {e}")
            raise
        finally:
            session.close()
    
    def get_job_listing(self, job_id: int) -> Optional[JobListing]:
        """Get a job listing by ID."""
        session = self.get_session()
        try:
            return session.query(JobListing).filter(JobListing.id == job_id).first()
        finally:
            session.close()
    
    def get_job_listings_by_status(self, status: JobStatus) -> List[JobListing]:
        """Get all job listings with a specific status."""
        session = self.get_session()
        try:
            return session.query(JobListing).filter(JobListing.status == status).all()
        finally:
            session.close()
    
    def update_job_status(self, job_id: int, status: JobStatus):
        """Update job listing status."""
        session = self.get_session()
        try:
            job = session.query(JobListing).filter(JobListing.id == job_id).first()
            if job:
                job.status = status
                job.updated_at = datetime.utcnow()
                session.commit()
                logger.info(f"Updated job {job_id} status to {status.value}")
        except SQLAlchemyError as e:
            session.rollback()
            logger.error(f"Error updating job status: {e}")
            raise
        finally:
            session.close()
    
    def get_pending_jobs(self) -> List[JobListing]:
        """Get all jobs that need processing."""
        session = self.get_session()
        try:
            return session.query(JobListing).filter(
                JobListing.status.in_([
                    JobStatus.DISCOVERED,
                    JobStatus.PROCESSING,
                    JobStatus.RESUME_GENERATED
                ])
            ).all()
        finally:
            session.close()
    
    # Application Operations
    
    def create_application(
        self,
        job_id: int,
        resume_path: Optional[str] = None,
        cover_letter_path: Optional[str] = None
    ) -> Application:
        """
        Create a new application record.
        
        Args:
            job_id: ID of the job listing
            resume_path: Path to generated resume
            cover_letter_path: Path to generated cover letter
        
        Returns:
            Created Application object
        """
        session = self.get_session()
        try:
            application = Application(
                job_id=job_id,
                resume_path=resume_path,
                cover_letter_path=cover_letter_path
            )
            session.add(application)
            session.commit()
            session.refresh(application)
            logger.info(f"Created application for job {job_id}")
            return application
        except SQLAlchemyError as e:
            session.rollback()
            logger.error(f"Error creating application: {e}")
            raise
        finally:
            session.close()
    
    def update_application_status(
        self,
        application_id: int,
        status: ApplicationStatus,
        error_message: Optional[str] = None
    ):
        """Update application status."""
        session = self.get_session()
        try:
            application = session.query(Application).filter(
                Application.id == application_id
            ).first()
            if application:
                application.status = status
                application.error_message = error_message
                if status == ApplicationStatus.SUBMITTED:
                    application.submitted_at = datetime.utcnow()
                application.updated_at = datetime.utcnow()
                session.commit()
                logger.info(f"Updated application {application_id} status to {status.value}")
        except SQLAlchemyError as e:
            session.rollback()
            logger.error(f"Error updating application status: {e}")
            raise
        finally:
            session.close()
    
    def increment_retry_count(self, application_id: int):
        """Increment retry count for an application."""
        session = self.get_session()
        try:
            application = session.query(Application).filter(
                Application.id == application_id
            ).first()
            if application:
                application.retry_count += 1
                application.updated_at = datetime.utcnow()
                session.commit()
        except SQLAlchemyError as e:
            session.rollback()
            logger.error(f"Error incrementing retry count: {e}")
            raise
        finally:
            session.close()
    
    def get_failed_applications(self, max_retries: int = 3) -> List[Application]:
        """Get applications that failed and can be retried."""
        session = self.get_session()
        try:
            return session.query(Application).filter(
                and_(
                    Application.status == ApplicationStatus.FAILED,
                    Application.retry_count < max_retries
                )
            ).all()
        finally:
            session.close()
    
    def get_application_by_job_id(self, job_id: int) -> Optional[Application]:
        """Get application for a specific job."""
        session = self.get_session()
        try:
            return session.query(Application).filter(
                Application.job_id == job_id
            ).first()
        finally:
            session.close()

