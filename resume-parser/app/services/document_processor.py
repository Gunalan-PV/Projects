"""
Document processing service for extracting text from PDF and DOCX files.
Handles file format detection, text extraction, and basic preprocessing.
"""

import os
from pathlib import Path
from typing import Tuple
import logging

# PDF processing with PyMuPDF (will be installed)
try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None

# DOCX processing (will be installed)
try:
    from docx import Document
except ImportError:
    Document = None

# Models
from app.models import FileFormat


class DocumentProcessingError(Exception):
    """Custom exception for document processing errors."""
    pass


class DocumentProcessor:
    """
    Service for processing resume documents and extracting text content.
    Supports PDF and DOCX formats with multiple extraction methods for robustness.
    """
    
    def __init__(self):
        """Initialize the document processor."""
        self.logger = logging.getLogger(__name__)
        self.supported_formats = [FileFormat.PDF, FileFormat.DOCX]
    
    def detect_file_format(self, file_path: str) -> FileFormat:
        """
        Detect file format based on file extension.
        
        Args:
            file_path (str): Path to the file
            
        Returns:
            FileFormat: Detected file format
            
        Raises:
            DocumentProcessingError: If file format is not supported
        """
        file_extension = Path(file_path).suffix.lower()
        
        if file_extension == '.pdf':
            return FileFormat.PDF
        elif file_extension in ['.docx', '.doc']:
            return FileFormat.DOCX
        else:
            raise DocumentProcessingError(f"Unsupported file format: {file_extension}")
    
    def extract_text_from_pdf(self, file_path: str) -> str:
        """
        Extract text from PDF file using PyMuPDF.
        
        Args:
            file_path (str): Path to the PDF file
            
        Returns:
            str: Extracted text content
            
        Raises:
            DocumentProcessingError: If text extraction fails
        """
        if fitz is None:
            raise DocumentProcessingError("PyMuPDF not installed. Please install with: pip install PyMuPDF")
        
        try:
            text_content = []
            
            # Open PDF with PyMuPDF
            with fitz.open(file_path) as pdf_doc:
                # Extract text from each page
                for page_num in range(pdf_doc.page_count):
                    page = pdf_doc[page_num]
                    
                    try:
                        # Extract text from page
                        page_text = page.get_text()
                        if page_text.strip():
                            text_content.append(page_text)
                        
                        # Also try to extract text from tables if present
                        tables = page.find_tables()
                        for table in tables:
                            try:
                                table_data = table.extract()
                                for row in table_data:
                                    if row:
                                        row_text = ' | '.join([str(cell) if cell else '' for cell in row])
                                        if row_text.strip():
                                            text_content.append(row_text)
                            except Exception as e:
                                self.logger.warning(f"Failed to extract table from page {page_num + 1}: {str(e)}")
                                continue
                                
                    except Exception as e:
                        self.logger.warning(f"Failed to extract text from page {page_num + 1}: {str(e)}")
                        continue
            
            extracted_text = '\n\n'.join(text_content)
            
            if not extracted_text.strip():
                raise DocumentProcessingError("No text could be extracted from PDF")
            
            self.logger.info(f"Successfully extracted text from PDF using PyMuPDF: {len(extracted_text)} characters")
            return extracted_text
            
        except Exception as e:
            self.logger.error(f"Failed to extract text from PDF {file_path}: {str(e)}")
            raise DocumentProcessingError(f"PDF text extraction failed: {str(e)}")
    
    def extract_text_from_docx(self, file_path: str) -> str:
        """
        Extract text from DOCX file using python-docx.
        
        Args:
            file_path (str): Path to the DOCX file
            
        Returns:
            str: Extracted text content
            
        Raises:
            DocumentProcessingError: If text extraction fails
        """
        if Document is None:
            raise DocumentProcessingError("python-docx not installed. Please install with: pip install python-docx")
        
        try:
            doc = Document(file_path)
            text_content = []
            
            # Extract text from paragraphs
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_content.append(paragraph.text)
            
            # Extract text from tables
            for table in doc.tables:
                for row in table.rows:
                    row_text = []
                    for cell in row.cells:
                        if cell.text.strip():
                            row_text.append(cell.text.strip())
                    if row_text:
                        text_content.append(' | '.join(row_text))
            
            extracted_text = '\n\n'.join(text_content)
            
            if not extracted_text.strip():
                raise DocumentProcessingError("No text could be extracted from DOCX")
            
            self.logger.info(f"Successfully extracted text from DOCX: {len(extracted_text)} characters")
            return extracted_text
            
        except Exception as e:
            self.logger.error(f"Failed to extract text from DOCX {file_path}: {str(e)}")
            raise DocumentProcessingError(f"DOCX text extraction failed: {str(e)}")
    
    def preprocess_text(self, text: str) -> str:
        """
        Preprocess extracted text to improve LLM parsing.
        
        Args:
            text (str): Raw extracted text
            
        Returns:
            str: Preprocessed text
        """
        if not text:
            return ""
        
        # Remove excessive whitespace while preserving structure
        lines = [line.strip() for line in text.split('\n')]
        
        # Remove empty lines but keep paragraph breaks
        processed_lines = []
        prev_empty = False
        
        for line in lines:
            if line:
                processed_lines.append(line)
                prev_empty = False
            elif not prev_empty:
                processed_lines.append('')  # Keep one empty line for paragraph break
                prev_empty = True
        
        # Join lines and normalize spacing
        processed_text = '\n'.join(processed_lines)
        
        # Remove excessive spaces within lines
        processed_text = ' '.join(processed_text.split())
        
        # Restore line breaks for better structure
        processed_text = processed_text.replace('. ', '.\n')
        
        return processed_text
    
    def process_document(self, file_path: str) -> Tuple[str, FileFormat]:
        """
        Main method to process a document and extract text.
        
        Args:
            file_path (str): Path to the document file
            
        Returns:
            Tuple[str, FileFormat]: Extracted text and detected file format
            
        Raises:
            DocumentProcessingError: If processing fails
        """
        if not os.path.exists(file_path):
            raise DocumentProcessingError(f"File not found: {file_path}")
        
        # Detect file format
        file_format = self.detect_file_format(file_path)
        self.logger.info(f"Processing {file_format.value.upper()} file: {file_path}")
        
        # Extract text based on format
        if file_format == FileFormat.PDF:
            raw_text = self.extract_text_from_pdf(file_path)
        elif file_format == FileFormat.DOCX:
            raw_text = self.extract_text_from_docx(file_path)
        else:
            raise DocumentProcessingError(f"Unsupported file format: {file_format}")
        
        # Preprocess text
        processed_text = self.preprocess_text(raw_text)
        
        if not processed_text.strip():
            raise DocumentProcessingError("No readable text found in document")
        
        self.logger.info(f"Document processing completed. Extracted {len(processed_text)} characters")
        return processed_text, file_format
    
    def save_uploaded_file(self, file_content: bytes, filename: str, upload_dir: str = "./uploads") -> str:
        """
        Save uploaded file to disk.
        
        Args:
            file_content (bytes): File content
            filename (str): Original filename
            upload_dir (str): Directory to save the file
            
        Returns:
            str: Path to saved file
            
        Raises:
            DocumentProcessingError: If file saving fails
        """
        try:
            # Create upload directory if it doesn't exist
            os.makedirs(upload_dir, exist_ok=True)
            
            # Generate unique filename to avoid conflicts
            import uuid
            unique_id = str(uuid.uuid4())[:8]
            file_extension = Path(filename).suffix
            unique_filename = f"{unique_id}_{filename}"
            file_path = os.path.join(upload_dir, unique_filename)
            
            # Save file
            with open(file_path, 'wb') as f:
                f.write(file_content)
            
            self.logger.info(f"File saved successfully: {file_path}")
            return file_path
            
        except Exception as e:
            self.logger.error(f"Failed to save file {filename}: {str(e)}")
            raise DocumentProcessingError(f"File saving failed: {str(e)}")
    
    def cleanup_temp_file(self, file_path: str) -> None:
        """
        Clean up temporary files.
        
        Args:
            file_path (str): Path to file to delete
        """
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                self.logger.info(f"Cleaned up temporary file: {file_path}")
        except Exception as e:
            self.logger.warning(f"Failed to cleanup file {file_path}: {str(e)}")
    
    def validate_file_size(self, file_size: int, max_size_mb: int = 10) -> bool:
        """
        Validate file size.
        
        Args:
            file_size (int): File size in bytes
            max_size_mb (int): Maximum allowed size in MB
            
        Returns:
            bool: True if file size is valid
        """
        max_size_bytes = max_size_mb * 1024 * 1024
        return file_size <= max_size_bytes


# Create global instance
document_processor = DocumentProcessor()