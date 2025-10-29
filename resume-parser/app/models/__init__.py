"""
Pydantic models for resume parsing application.
Defines data structures for resume data, API requests, and responses.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, EmailStr, Field, validator


class FileFormat(str, Enum):
    """Supported file formats for resume upload."""
    PDF = "pdf"
    DOCX = "docx"


class ContactInfo(BaseModel):
    """Contact information model."""
    name: Optional[str] = Field(None, description="Full name of the candidate")
    email: Optional[EmailStr] = Field(None, description="Email address")
    phone: Optional[str] = Field(None, description="Phone number")
    location: Optional[str] = Field(None, description="Location/Address")
    linkedin: Optional[str] = Field(None, description="LinkedIn profile URL")
    github: Optional[str] = Field(None, description="GitHub profile URL")
    website: Optional[str] = Field(None, description="Personal website URL")


class WorkExperience(BaseModel):
    """Work experience model."""
    company: Optional[str] = Field(None, description="Company/Organization name")
    role: Optional[str] = Field(None, description="Job title/position")
    start_date: Optional[str] = Field(None, description="Start date (flexible format)")
    end_date: Optional[str] = Field(None, description="End date or 'Present'")
    duration: Optional[str] = Field(None, description="Duration of employment")
    location: Optional[str] = Field(None, description="Work location")
    responsibilities: List[str] = Field(default_factory=list, description="List of responsibilities and achievements")
    technologies: List[str] = Field(default_factory=list, description="Technologies/tools used")


class Education(BaseModel):
    """Education model."""
    institution: Optional[str] = Field(None, description="Educational institution name")
    degree: Optional[str] = Field(None, description="Degree type and field of study")
    field_of_study: Optional[str] = Field(None, description="Major/specialization")
    start_date: Optional[str] = Field(None, description="Start date")
    end_date: Optional[str] = Field(None, description="End date or expected graduation")
    gpa: Optional[str] = Field(None, description="GPA if mentioned")
    location: Optional[str] = Field(None, description="Institution location")
    achievements: List[str] = Field(default_factory=list, description="Academic achievements")


class Certification(BaseModel):
    """Certification model."""
    name: str = Field(..., description="Certification name")
    issuer: Optional[str] = Field(None, description="Issuing organization")
    date_issued: Optional[str] = Field(None, description="Date issued")
    expiry_date: Optional[str] = Field(None, description="Expiry date if applicable")
    credential_id: Optional[str] = Field(None, description="Credential ID")
    url: Optional[str] = Field(None, description="Verification URL")


class Skills(BaseModel):
    """Skills model."""
    technical_skills: List[str] = Field(default_factory=list, description="Technical skills")
    programming_languages: List[str] = Field(default_factory=list, description="Programming languages")
    frameworks: List[str] = Field(default_factory=list, description="Frameworks and libraries")
    tools: List[str] = Field(default_factory=list, description="Tools and software")
    databases: List[str] = Field(default_factory=list, description="Database systems")
    soft_skills: List[str] = Field(default_factory=list, description="Soft skills")
    languages: List[str] = Field(default_factory=list, description="Spoken languages")


class ResumeData(BaseModel):
    """Complete resume data model."""
    document_id: str = Field(..., description="Unique document identifier")
    filename: str = Field(..., description="Original filename")
    file_format: FileFormat = Field(..., description="File format")
    upload_timestamp: datetime = Field(default_factory=datetime.utcnow, description="Upload timestamp")
    processing_timestamp: Optional[datetime] = Field(None, description="Processing completion timestamp")

    # Extracted information
    contact_info: ContactInfo = Field(default_factory=ContactInfo, description="Contact information")
    professional_summary: Optional[str] = Field(None, description="Professional summary or objective")
    work_experience: List[WorkExperience] = Field(default_factory=list, description="Work experience")
    education: List[Education] = Field(default_factory=list, description="Education history")
    skills: Skills = Field(default_factory=Skills, description="Skills information")
    certifications: List[Certification] = Field(default_factory=list, description="Certifications")

    # Additional fields
    languages: List[str] = Field(default_factory=list, description="Spoken languages")
    projects: List[Dict[str, Any]] = Field(default_factory=list, description="Projects (flexible structure)")
    awards: List[str] = Field(default_factory=list, description="Awards and achievements")
    publications: List[str] = Field(default_factory=list, description="Publications")
    volunteer_work: List[Dict[str, Any]] = Field(default_factory=list, description="Volunteer work")

    # Metadata
    raw_text: Optional[str] = Field(None, description="Extracted raw text from document")
    confidence_score: Optional[float] = Field(None, ge=0, le=1, description="Extraction confidence score")
    processing_notes: List[str] = Field(default_factory=list, description="Processing notes and warnings")


class UploadResponse(BaseModel):
    """Response model for file upload."""
    success: bool = Field(..., description="Whether upload was successful")
    document_id: Optional[str] = Field(None, description="Unique document identifier")
    message: str = Field(..., description="Response message")
    filename: Optional[str] = Field(None, description="Original filename")
    processing_time: Optional[float] = Field(None, description="Processing time in seconds")
    resume_data: Optional[ResumeData] = Field(None, description="Extracted resume data")


class ErrorResponse(BaseModel):
    """Error response model."""
    success: bool = Field(False, description="Always false for errors")
    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Error message")
    details: Optional[Dict[str, Any]] = Field(None, description="Additional error details")


class ProcessingStats(BaseModel):
    """Processing statistics model."""
    total_documents: int = Field(..., description="Total number of documents processed")
    successful_extractions: int = Field(..., description="Number of successful extractions")
    failed_extractions: int = Field(..., description="Number of failed extractions")
    average_processing_time: Optional[float] = Field(None, description="Average processing time in seconds")
    supported_formats: List[str] = Field(..., description="List of supported file formats")


# Configuration models
class LLMConfig(BaseModel):
    """LLM configuration model."""
    provider: str = Field(..., description="LLM provider (openai, anthropic, ollama)")
    model_name: str = Field(..., description="Model name")
    max_tokens: int = Field(2000, description="Maximum tokens for response")
    temperature: float = Field(0.1, ge=0, le=2, description="Temperature for generation")
    api_key: str = Field("", description="API key for the LLM service (not required for ollama)")

    class Config:
        """Pydantic configuration."""
        protected_namespaces = ()

    @validator('provider')
    def validate_provider(cls, v):
        """Validate LLM provider."""
        allowed_providers = ['openai', 'anthropic', 'ollama']
        if v.lower() not in allowed_providers:
            raise ValueError(f"Unsupported LLM provider: {v}. Allowed: {', '.join(allowed_providers)}")
        return v.lower()


class AppConfig(BaseModel):
    """Application configuration model."""
    server_host: str = Field("127.0.0.1", description="Server host")
    server_port: int = Field(8000, description="Server port")
    max_file_size_mb: int = Field(10, description="Maximum file size in MB")
    allowed_extensions: List[str] = Field(["pdf", "docx"], description="Allowed file extensions")
    data_storage_path: str = Field("./data/resumes.json", description="Path to data storage file")
    log_level: str = Field("INFO", description="Logging level")
    llm_config: LLMConfig = Field(..., description="LLM configuration")

    @validator('allowed_extensions')
    def validate_extensions(cls, v):
        """Validate that only supported extensions are allowed."""
        supported = [fmt.value for fmt in FileFormat]
        for ext in v:
            if ext.lower() not in supported:
                raise ValueError(f"Unsupported file extension: {ext}")
        return [ext.lower() for ext in v]
