"""
FastAPI routes for resume parsing API.
Provides endpoints for uploading and retrieving resume data.
"""

import logging
import os
import time
import uuid
from pathlib import Path
from typing import Optional

from app.config import get_settings
from app.models import ErrorResponse, ResumeData, UploadResponse
from app.services import (DocumentProcessingError, LLMExtractionError,
                          StorageError, create_llm_service, document_processor,
                          resume_storage)
from fastapi import APIRouter, File, HTTPException, UploadFile, status
from fastapi.responses import JSONResponse

router = APIRouter(prefix="/api", tags=["resume"])
logger = logging.getLogger(__name__)


@router.post("/upload", response_model=UploadResponse)
async def upload_resume(file: UploadFile = File(...)) -> UploadResponse:
    """
    Upload and process a resume file.

    Args:
        file (UploadFile): Resume file (PDF or DOCX)

    Returns:
        UploadResponse: Processing results with extracted data

    Raises:
        HTTPException: If processing fails
    """
    start_time = time.time()
    settings = get_settings()
    temp_file_path = None

    try:
        # Validate file
        if not file.filename:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No filename provided"
            )

        # Check file extension
        file_extension = Path(file.filename).suffix.lower()
        if file_extension not in ['.pdf', '.docx']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file format: {file_extension}. Only PDF and DOCX are supported."
            )

        # Read file content
        file_content = await file.read()

        # Validate file size
        file_size_mb = len(file_content) / (1024 * 1024)
        if file_size_mb > settings.max_file_size_mb:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File too large: {file_size_mb:.1f}MB. Maximum size: {settings.max_file_size_mb}MB"
            )

        # Generate unique document ID
        document_id = str(uuid.uuid4())

        # Save uploaded file temporarily
        temp_file_path = document_processor.save_uploaded_file(
            file_content, file.filename, settings.upload_dir
        )

        logger.info(f"Processing document {document_id}: {file.filename}")

        # Extract text from document
        try:
            extracted_text, file_format = document_processor.process_document(temp_file_path)
        except DocumentProcessingError as e:
            logger.error(f"Document processing failed for {document_id}: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Failed to extract text from document: {str(e)}"
            )

        # Initialize LLM service
        try:
            llm_service = create_llm_service(
                provider=settings.llm_config.provider,
                model_name=settings.llm_config.model_name,
                api_key=settings.llm_config.api_key,
                max_tokens=settings.llm_config.max_tokens,
                temperature=settings.llm_config.temperature
            )
        except Exception as e:
            logger.error(f"Failed to initialize LLM service: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="LLM service initialization failed"
            )

        # Extract structured data using LLM
        try:
            resume_data = llm_service.extract_resume_data(
                extracted_text, document_id, file.filename
            )
        except LLMExtractionError as e:
            logger.error(f"LLM extraction failed for {document_id}: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Failed to extract structured data: {str(e)}"
            )

        # Save to storage
        try:
            resume_storage.save_resume(resume_data)
        except StorageError as e:
            logger.error(f"Storage failed for {document_id}: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to save resume data: {str(e)}"
            )

        processing_time = time.time() - start_time

        logger.info(f"Resume processing completed for {document_id} in {processing_time:.2f}s")

        return UploadResponse(
            success=True,
            document_id=document_id,
            message="Resume processed successfully",
            filename=file.filename,
            processing_time=processing_time,
            resume_data=resume_data
        )

    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Unexpected error during upload processing: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during resume processing"
        )
    finally:
        # Clean up temporary file
        if temp_file_path:
            document_processor.cleanup_temp_file(temp_file_path)


@router.get("/resume/{document_id}", response_model=ResumeData)
async def get_resume(document_id: str) -> ResumeData:
    """
    Retrieve resume data by document ID.

    Args:
        document_id (str): Unique document identifier

    Returns:
        ResumeData: Resume data

    Raises:
        HTTPException: If resume not found or retrieval fails
    """
    try:
        # Validate document ID format
        try:
            uuid.UUID(document_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid document ID format"
            )

        # Retrieve from storage
        resume_data = resume_storage.get_resume(document_id)

        if resume_data is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Resume not found: {document_id}"
            )

        logger.info(f"Resume retrieved successfully: {document_id}")
        return resume_data

    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except StorageError as e:
        logger.error(f"Storage error retrieving {document_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve resume data"
        )
    except Exception as e:
        logger.error(f"Unexpected error retrieving {document_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/resumes", response_model=dict)
async def list_resumes(
    limit: Optional[int] = None,
    offset: int = 0
) -> dict:
    """
    List all resumes with pagination.

    Args:
        limit (Optional[int]): Maximum number of resumes to return
        offset (int): Number of resumes to skip

    Returns:
        dict: List of resume summaries with metadata
    """
    try:
        # Validate parameters
        if offset < 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Offset must be non-negative"
            )

        if limit is not None and limit <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Limit must be positive"
            )

        # Get resume list
        resumes = resume_storage.list_resumes(limit=limit, offset=offset)

        # Get storage stats for metadata
        stats = resume_storage.get_storage_stats()

        return {
            "resumes": resumes,
            "total_count": stats["total_documents"],
            "returned_count": len(resumes),
            "offset": offset,
            "limit": limit
        }

    except HTTPException:
        raise
    except StorageError as e:
        logger.error(f"Storage error listing resumes: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list resumes"
        )
    except Exception as e:
        logger.error(f"Unexpected error listing resumes: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.delete("/resume/{document_id}")
async def delete_resume(document_id: str) -> dict:
    """
    Delete resume data by document ID.

    Args:
        document_id (str): Unique document identifier

    Returns:
        dict: Deletion result
    """
    try:
        # Validate document ID format
        try:
            uuid.UUID(document_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid document ID format"
            )

        # Delete from storage
        deleted = resume_storage.delete_resume(document_id)

        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Resume not found: {document_id}"
            )

        logger.info(f"Resume deleted successfully: {document_id}")
        return {
            "success": True,
            "message": f"Resume {document_id} deleted successfully"
        }

    except HTTPException:
        raise
    except StorageError as e:
        logger.error(f"Storage error deleting {document_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete resume"
        )
    except Exception as e:
        logger.error(f"Unexpected error deleting {document_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/stats", response_model=dict)
async def get_stats() -> dict:
    """
    Get application statistics.

    Returns:
        dict: Application statistics
    """
    try:
        settings = get_settings()
        storage_stats = resume_storage.get_storage_stats()

        stats = {
            "storage": storage_stats,
            "configuration": {
                "max_file_size_mb": settings.max_file_size_mb,
                "allowed_extensions": settings.allowed_extensions,
                "llm_provider": settings.llm_config.provider,
                "llm_model": settings.llm_config.model_name
            },
            "server_info": {
                "version": "1.0.0",
                "status": "running"
            }
        }

        return stats

    except Exception as e:
        logger.error(f"Error getting stats: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get statistics"
        )
