"""
Logging configuration for the resume parser application.
Provides structured logging with file and console outputs.
"""

import logging
import logging.handlers
import os
import sys
from pathlib import Path
from typing import Optional

from app.config import get_settings


class ColoredFormatter(logging.Formatter):
    """Colored formatter for console output."""
    
    # Color codes
    COLORS = {
        'DEBUG': '\033[36m',    # Cyan
        'INFO': '\033[32m',     # Green
        'WARNING': '\033[33m',  # Yellow
        'ERROR': '\033[31m',    # Red
        'CRITICAL': '\033[35m', # Magenta
        'ENDC': '\033[0m',      # End color
        'BOLD': '\033[1m',      # Bold
    }
    
    def format(self, record):
        """Format log record with colors."""
        if hasattr(record, 'levelname'):
            color = self.COLORS.get(record.levelname, self.COLORS['ENDC'])
            record.levelname = f"{color}{record.levelname}{self.COLORS['ENDC']}"
        
        return super().format(record)


def setup_logging(
    log_level: str = "INFO",
    log_file: Optional[str] = None,
    max_bytes: int = 10 * 1024 * 1024,  # 10MB
    backup_count: int = 5
) -> None:
    """
    Setup application logging configuration.
    
    Args:
        log_level (str): Logging level
        log_file (Optional[str]): Log file path
        max_bytes (int): Maximum log file size before rotation
        backup_count (int): Number of backup files to keep
    """
    # Create logs directory if specified
    if log_file:
        log_dir = Path(log_file).parent
        log_dir.mkdir(parents=True, exist_ok=True)
    
    # Root logger configuration
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper()))
    
    # Remove existing handlers
    root_logger.handlers.clear()
    
    # Console handler with colors
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, log_level.upper()))
    
    console_formatter = ColoredFormatter(
        fmt='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(console_formatter)
    root_logger.addHandler(console_handler)
    
    # File handler with rotation if log file specified
    if log_file:
        file_handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding='utf-8'
        )
        file_handler.setLevel(getattr(logging, log_level.upper()))
        
        file_formatter = logging.Formatter(
            fmt='%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_formatter)
        root_logger.addHandler(file_handler)
    
    # Configure specific loggers
    configure_loggers()
    
    # Log startup message
    logger = logging.getLogger(__name__)
    logger.info(f"Logging configured - Level: {log_level}, File: {log_file or 'Console only'}")


def configure_loggers() -> None:
    """Configure specific logger levels."""
    logger_configs = {
        # Third-party libraries
        'uvicorn': logging.INFO,
        'uvicorn.access': logging.WARNING,
        'uvicorn.error': logging.INFO,
        'fastapi': logging.INFO,
        'requests': logging.WARNING,
        'urllib3': logging.WARNING,
        'openai': logging.WARNING,
        'anthropic': logging.WARNING,
        'streamlit': logging.WARNING,
        
        # Application loggers
        'app': logging.DEBUG,
        'app.services': logging.DEBUG,
        'app.api': logging.DEBUG,
        'app.models': logging.INFO,
        'app.config': logging.INFO,
    }
    
    for logger_name, level in logger_configs.items():
        logging.getLogger(logger_name).setLevel(level)


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance.
    
    Args:
        name (str): Logger name
        
    Returns:
        logging.Logger: Logger instance
    """
    return logging.getLogger(name)


class StructuredLogger:
    """
    Structured logging helper for consistent log formatting.
    """
    
    def __init__(self, name: str):
        """Initialize structured logger."""
        self.logger = logging.getLogger(name)
    
    def log_request(self, method: str, path: str, status_code: int, 
                   processing_time: float, **kwargs) -> None:
        """Log HTTP request information."""
        self.logger.info(
            f"HTTP {method} {path} - {status_code} - {processing_time:.3f}s",
            extra={
                'method': method,
                'path': path,
                'status_code': status_code,
                'processing_time': processing_time,
                **kwargs
            }
        )
    
    def log_processing(self, operation: str, duration: float, 
                      success: bool, **kwargs) -> None:
        """Log processing operation information."""
        level = logging.INFO if success else logging.ERROR
        status = "SUCCESS" if success else "FAILED"
        
        self.logger.log(
            level,
            f"{operation} - {status} - {duration:.3f}s",
            extra={
                'operation': operation,
                'duration': duration,
                'success': success,
                **kwargs
            }
        )
    
    def log_error(self, error: Exception, context: str = "", **kwargs) -> None:
        """Log error with context."""
        self.logger.error(
            f"Error in {context}: {str(error)}",
            exc_info=True,
            extra={
                'error_type': type(error).__name__,
                'error_message': str(error),
                'context': context,
                **kwargs
            }
        )
    
    def log_document_processing(self, document_id: str, filename: str, 
                              stage: str, success: bool, duration: float = None,
                              **kwargs) -> None:
        """Log document processing stages."""
        level = logging.INFO if success else logging.ERROR
        status = "SUCCESS" if success else "FAILED"
        
        message = f"Document {document_id[:8]}... - {stage} - {status}"
        if duration is not None:
            message += f" - {duration:.3f}s"
        
        self.logger.log(
            level,
            message,
            extra={
                'document_id': document_id,
                'filename': filename,
                'stage': stage,
                'success': success,
                'duration': duration,
                **kwargs
            }
        )


# Application-specific loggers
def get_api_logger() -> StructuredLogger:
    """Get API logger."""
    return StructuredLogger('app.api')


def get_service_logger(service_name: str) -> StructuredLogger:
    """Get service logger."""
    return StructuredLogger(f'app.services.{service_name}')


def log_startup_info() -> None:
    """Log application startup information."""
    logger = get_logger(__name__)
    settings = get_settings()
    
    logger.info("=" * 50)
    logger.info("Resume Parser Application Starting")
    logger.info("=" * 50)
    logger.info(f"Environment: {settings.environment}")
    logger.info(f"Debug Mode: {settings.debug}")
    logger.info(f"Server: {settings.server_host}:{settings.server_port}")
    logger.info(f"LLM Provider: {settings.llm_provider}")
    logger.info(f"Model: {settings.model_name}")
    logger.info(f"Max File Size: {settings.max_file_size_mb}MB")
    logger.info(f"Allowed Extensions: {', '.join(settings.allowed_extensions)}")
    logger.info(f"Storage Path: {settings.data_storage_path}")
    logger.info("=" * 50)


def log_shutdown_info() -> None:
    """Log application shutdown information."""
    logger = get_logger(__name__)
    logger.info("Resume Parser Application Shutting Down")


# Initialize logging on module import
def init_logging() -> None:
    """Initialize logging with settings."""
    try:
        settings = get_settings()
        setup_logging(
            log_level=settings.log_level,
            log_file=settings.log_file if hasattr(settings, 'log_file') else None
        )
    except Exception as e:
        # Fallback to basic logging if settings fail
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        logging.getLogger(__name__).error(f"Failed to initialize logging with settings: {e}")


# Performance logging decorator
def log_performance(operation_name: str):
    """
    Decorator to log function performance.
    
    Args:
        operation_name (str): Name of the operation being logged
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            import time
            logger = get_service_logger(func.__module__)
            
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                logger.log_processing(operation_name, duration, True)
                return result
            except Exception as e:
                duration = time.time() - start_time
                logger.log_processing(operation_name, duration, False)
                logger.log_error(e, f"{operation_name} in {func.__name__}")
                raise
        
        return wrapper
    return decorator