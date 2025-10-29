"""
Storage service for persisting and retrieving resume data.
Provides file-based JSON storage with atomic operations and data integrity.
"""

import json
import os
import threading
import logging
from typing import Dict, List, Optional
from datetime import datetime
from pathlib import Path

from app.models import ResumeData


class StorageError(Exception):
    """Custom exception for storage operations."""
    pass


class ResumeStorage:
    """
    File-based storage service for resume data with thread-safe operations.
    Uses JSON format for human-readable data persistence.
    """
    
    def __init__(self, storage_path: str = "./data/resumes.json"):
        """
        Initialize storage service.
        
        Args:
            storage_path (str): Path to storage file
        """
        self.storage_path = Path(storage_path)
        self.logger = logging.getLogger(__name__)
        self._lock = threading.Lock()
        
        # Ensure storage directory exists
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Initialize storage file if it doesn't exist
        self._init_storage()
    
    def _init_storage(self) -> None:
        """Initialize storage file if it doesn't exist."""
        if not self.storage_path.exists():
            initial_data = {
                "metadata": {
                    "created_at": datetime.utcnow().isoformat(),
                    "version": "1.0",
                    "total_documents": 0
                },
                "resumes": {}
            }
            self._write_data(initial_data)
            self.logger.info(f"Initialized storage file: {self.storage_path}")
    
    def _read_data(self) -> Dict:
        """
        Read data from storage file with error handling.
        
        Returns:
            Dict: Storage data
            
        Raises:
            StorageError: If reading fails
        """
        try:
            with open(self.storage_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            self.logger.warning("Storage file not found, initializing new storage")
            self._init_storage()
            return self._read_data()
        except json.JSONDecodeError as e:
            self.logger.error(f"JSON decode error: {str(e)}")
            raise StorageError(f"Corrupted storage file: {str(e)}")
        except Exception as e:
            self.logger.error(f"Failed to read storage: {str(e)}")
            raise StorageError(f"Storage read error: {str(e)}")
    
    def _write_data(self, data: Dict) -> None:
        """
        Write data to storage file atomically.
        
        Args:
            data (Dict): Data to write
            
        Raises:
            StorageError: If writing fails
        """
        try:
            # Write to temporary file first for atomic operation
            temp_path = self.storage_path.with_suffix('.tmp')
            
            with open(temp_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False, default=str)
            
            # Atomic move to final location
            temp_path.replace(self.storage_path)
            
        except Exception as e:
            self.logger.error(f"Failed to write storage: {str(e)}")
            # Clean up temporary file if it exists
            if temp_path.exists():
                temp_path.unlink()
            raise StorageError(f"Storage write error: {str(e)}")
    
    def save_resume(self, resume_data: ResumeData) -> bool:
        """
        Save resume data to storage.
        
        Args:
            resume_data (ResumeData): Resume data to save
            
        Returns:
            bool: True if saved successfully
            
        Raises:
            StorageError: If saving fails
        """
        with self._lock:
            try:
                # Read current data
                data = self._read_data()
                
                # Convert ResumeData to dict for JSON serialization
                resume_dict = resume_data.model_dump()
                
                # Add to storage
                data["resumes"][resume_data.document_id] = resume_dict
                
                # Update metadata
                data["metadata"]["total_documents"] = len(data["resumes"])
                data["metadata"]["last_updated"] = datetime.utcnow().isoformat()
                
                # Write back to file
                self._write_data(data)
                
                self.logger.info(f"Resume saved successfully: {resume_data.document_id}")
                return True
                
            except Exception as e:
                self.logger.error(f"Failed to save resume {resume_data.document_id}: {str(e)}")
                raise StorageError(f"Failed to save resume: {str(e)}")
    
    def get_resume(self, document_id: str) -> Optional[ResumeData]:
        """
        Retrieve resume data by document ID.
        
        Args:
            document_id (str): Document ID to retrieve
            
        Returns:
            Optional[ResumeData]: Resume data if found, None otherwise
            
        Raises:
            StorageError: If retrieval fails
        """
        try:
            data = self._read_data()
            
            if document_id not in data["resumes"]:
                return None
            
            resume_dict = data["resumes"][document_id]
            
            # Convert dict back to ResumeData model
            return ResumeData(**resume_dict)
            
        except Exception as e:
            self.logger.error(f"Failed to retrieve resume {document_id}: {str(e)}")
            raise StorageError(f"Failed to retrieve resume: {str(e)}")
    
    def list_resumes(self, limit: Optional[int] = None, 
                    offset: int = 0) -> List[Dict]:
        """
        List all resumes with basic information.
        
        Args:
            limit (Optional[int]): Maximum number of resumes to return
            offset (int): Number of resumes to skip
            
        Returns:
            List[Dict]: List of resume summaries
            
        Raises:
            StorageError: If listing fails
        """
        try:
            data = self._read_data()
            resumes = data["resumes"]
            
            # Create summary list
            resume_summaries = []
            for doc_id, resume_data in resumes.items():
                summary = {
                    "document_id": doc_id,
                    "filename": resume_data.get("filename"),
                    "upload_timestamp": resume_data.get("upload_timestamp"),
                    "processing_timestamp": resume_data.get("processing_timestamp"),
                    "contact_name": resume_data.get("contact_info", {}).get("name"),
                    "contact_email": resume_data.get("contact_info", {}).get("email"),
                    "confidence_score": resume_data.get("confidence_score"),
                    "file_format": resume_data.get("file_format")
                }
                resume_summaries.append(summary)
            
            # Sort by upload timestamp (newest first)
            resume_summaries.sort(
                key=lambda x: x.get("upload_timestamp", ""), 
                reverse=True
            )
            
            # Apply pagination
            if offset > 0:
                resume_summaries = resume_summaries[offset:]
            
            if limit is not None:
                resume_summaries = resume_summaries[:limit]
            
            return resume_summaries
            
        except Exception as e:
            self.logger.error(f"Failed to list resumes: {str(e)}")
            raise StorageError(f"Failed to list resumes: {str(e)}")
    
    def delete_resume(self, document_id: str) -> bool:
        """
        Delete resume data by document ID.
        
        Args:
            document_id (str): Document ID to delete
            
        Returns:
            bool: True if deleted successfully, False if not found
            
        Raises:
            StorageError: If deletion fails
        """
        with self._lock:
            try:
                data = self._read_data()
                
                if document_id not in data["resumes"]:
                    return False
                
                # Remove resume
                del data["resumes"][document_id]
                
                # Update metadata
                data["metadata"]["total_documents"] = len(data["resumes"])
                data["metadata"]["last_updated"] = datetime.utcnow().isoformat()
                
                # Write back to file
                self._write_data(data)
                
                self.logger.info(f"Resume deleted successfully: {document_id}")
                return True
                
            except Exception as e:
                self.logger.error(f"Failed to delete resume {document_id}: {str(e)}")
                raise StorageError(f"Failed to delete resume: {str(e)}")
    
    def get_storage_stats(self) -> Dict:
        """
        Get storage statistics.
        
        Returns:
            Dict: Storage statistics
            
        Raises:
            StorageError: If stats retrieval fails
        """
        try:
            data = self._read_data()
            metadata = data["metadata"]
            resumes = data["resumes"]
            
            # Calculate additional stats
            total_size = sum(
                len(json.dumps(resume_data)) 
                for resume_data in resumes.values()
            )
            
            # Count by file format
            format_counts = {}
            for resume_data in resumes.values():
                file_format = resume_data.get("file_format", "unknown")
                format_counts[file_format] = format_counts.get(file_format, 0) + 1
            
            # Calculate average confidence score
            confidence_scores = [
                resume_data.get("confidence_score", 0) 
                for resume_data in resumes.values()
                if resume_data.get("confidence_score") is not None
            ]
            avg_confidence = (
                sum(confidence_scores) / len(confidence_scores) 
                if confidence_scores else 0
            )
            
            stats = {
                "total_documents": metadata.get("total_documents", 0),
                "storage_file_size": self.storage_path.stat().st_size if self.storage_path.exists() else 0,
                "data_size_bytes": total_size,
                "created_at": metadata.get("created_at"),
                "last_updated": metadata.get("last_updated"),
                "format_distribution": format_counts,
                "average_confidence_score": round(avg_confidence, 3),
                "storage_version": metadata.get("version", "1.0")
            }
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Failed to get storage stats: {str(e)}")
            raise StorageError(f"Failed to get storage stats: {str(e)}")
    
    def backup_storage(self, backup_path: Optional[str] = None) -> str:
        """
        Create a backup of the storage file.
        
        Args:
            backup_path (Optional[str]): Custom backup path
            
        Returns:
            str: Path to backup file
            
        Raises:
            StorageError: If backup fails
        """
        try:
            if backup_path is None:
                timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
                backup_path = f"{self.storage_path}.backup_{timestamp}"
            
            backup_path = Path(backup_path)
            
            # Copy current storage to backup
            import shutil
            shutil.copy2(self.storage_path, backup_path)
            
            self.logger.info(f"Storage backed up to: {backup_path}")
            return str(backup_path)
            
        except Exception as e:
            self.logger.error(f"Failed to backup storage: {str(e)}")
            raise StorageError(f"Failed to backup storage: {str(e)}")
    
    def restore_from_backup(self, backup_path: str) -> bool:
        """
        Restore storage from backup file.
        
        Args:
            backup_path (str): Path to backup file
            
        Returns:
            bool: True if restored successfully
            
        Raises:
            StorageError: If restore fails
        """
        with self._lock:
            try:
                backup_path = Path(backup_path)
                
                if not backup_path.exists():
                    raise StorageError(f"Backup file not found: {backup_path}")
                
                # Validate backup file
                with open(backup_path, 'r', encoding='utf-8') as f:
                    backup_data = json.load(f)
                
                # Required structure validation
                if "metadata" not in backup_data or "resumes" not in backup_data:
                    raise StorageError("Invalid backup file structure")
                
                # Create backup of current storage
                current_backup = self.backup_storage()
                
                try:
                    # Replace current storage with backup
                    import shutil
                    shutil.copy2(backup_path, self.storage_path)
                    
                    self.logger.info(f"Storage restored from backup: {backup_path}")
                    self.logger.info(f"Previous storage backed up to: {current_backup}")
                    return True
                    
                except Exception as e:
                    # Try to restore previous storage if restore failed
                    try:
                        shutil.copy2(current_backup, self.storage_path)
                        self.logger.warning("Restore failed, reverted to previous storage")
                    except:
                        pass
                    raise e
                
            except Exception as e:
                self.logger.error(f"Failed to restore from backup: {str(e)}")
                raise StorageError(f"Failed to restore from backup: {str(e)}")


# Global storage instance
resume_storage = ResumeStorage()


def get_storage(storage_path: Optional[str] = None) -> ResumeStorage:
    """
    Get storage instance.
    
    Args:
        storage_path (Optional[str]): Custom storage path
        
    Returns:
        ResumeStorage: Storage instance
    """
    if storage_path:
        return ResumeStorage(storage_path)
    return resume_storage