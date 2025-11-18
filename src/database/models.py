"""SQLAlchemy models for job search tracking."""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
import enum

Base = declarative_base()


class JobStatus(enum.Enum):
    """Job listing status."""
    DISCOVERED = "discovered"
    PROCESSING = "processing"
    RESUME_GENERATED = "resume_generated"
    COVER_LETTER_GENERATED = "cover_letter_generated"
    APPLICATION_SUBMITTED = "application_submitted"
    APPLICATION_FAILED = "application_failed"
    SKIPPED = "skipped"


class ApplicationStatus(enum.Enum):
    """Application status."""
    PENDING = "pending"
    SUBMITTED = "submitted"
    FAILED = "failed"
    REJECTED = "rejected"
    INTERVIEW = "interview"
    OFFER = "offer"


class JobListing(Base):
    """Job listing model."""
    __tablename__ = "job_listings"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(500), nullable=False)
    company = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    url = Column(String(1000), unique=True, nullable=False)
    location = Column(String(200), nullable=True)
    posted_date = Column(DateTime, nullable=True)
    portal_type = Column(String(50), nullable=True)  # workday, greenhouse, lever, taleo, custom
    status = Column(SQLEnum(JobStatus), default=JobStatus.DISCOVERED, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    applications = relationship("Application", back_populates="job", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<JobListing(id={self.id}, title='{self.title}', company='{self.company}')>"


class Application(Base):
    """Application tracking model."""
    __tablename__ = "applications"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(Integer, ForeignKey("job_listings.id"), nullable=False)
    resume_path = Column(String(500), nullable=True)
    cover_letter_path = Column(String(500), nullable=True)
    status = Column(SQLEnum(ApplicationStatus), default=ApplicationStatus.PENDING, nullable=False)
    submitted_at = Column(DateTime, nullable=True)
    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0, nullable=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    job = relationship("JobListing", back_populates="applications")
    
    def __repr__(self):
        return f"<Application(id={self.id}, job_id={self.job_id}, status='{self.status.value}')>"

