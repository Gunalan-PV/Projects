"""
Configuration management for the resume parser application.
Handles environment variables and application settings.
"""

import os
from functools import lru_cache
from typing import List

from app.models import AppConfig, LLMConfig
from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Server Configuration
    server_host: str = Field(default="127.0.0.1", env="SERVER_HOST")
    server_port: int = Field(default=8000, env="SERVER_PORT")

    # File Upload Configuration
    max_file_size_mb: int = Field(default=10, env="MAX_FILE_SIZE_MB")
    allowed_extensions: List[str] = Field(default=["pdf", "docx"], env="ALLOWED_EXTENSIONS")
    upload_dir: str = Field(default="./uploads", env="UPLOAD_DIR")

    # Storage Configuration
    data_storage_path: str = Field(default="./data/resumes.json", env="DATA_STORAGE_PATH")

    # Logging Configuration
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    log_file: str = Field(default="./logs/app.log", env="LOG_FILE")

    # LLM Configuration
    llm_provider: str = Field(default="openai", env="LLM_PROVIDER")
    model_name: str = Field(default="gpt-3.5-turbo", env="MODEL_NAME")
    max_tokens: int = Field(default=2000, env="MAX_TOKENS")
    temperature: float = Field(default=0.1, env="TEMPERATURE")
    request_timeout: int = Field(default=600, env="REQUEST_TIMEOUT")  # 10 minutes for LLM processing

    # API Keys
    openai_api_key: str = Field(default="", env="OPENAI_API_KEY")
    anthropic_api_key: str = Field(default="", env="ANTHROPIC_API_KEY")

    # Ollama Configuration
    ollama_base_url: str = Field(default="http://localhost:11434", env="OLLAMA_BASE_URL")
    ollama_model: str = Field(default="mistral", env="OLLAMA_MODEL")

    # Fallback LLM Configuration (optional)
    fallback_provider: str = Field(default="", env="FALLBACK_PROVIDER")
    fallback_model: str = Field(default="", env="FALLBACK_MODEL")

    # Environment
    environment: str = Field(default="development", env="ENVIRONMENT")
    debug: bool = Field(default=False, env="DEBUG")

    class Config:
        """Pydantic configuration."""
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        protected_namespaces = ()

    @property
    def llm_config(self) -> LLMConfig:
        """Get LLM configuration based on provider."""
        api_key = ""

        if self.llm_provider.lower() == "openai":
            api_key = self.openai_api_key
            if not api_key:
                raise ValueError(f"API key not found for LLM provider: {self.llm_provider}")
        elif self.llm_provider.lower() == "anthropic":
            api_key = self.anthropic_api_key
            if not api_key:
                raise ValueError(f"API key not found for LLM provider: {self.llm_provider}")
        elif self.llm_provider.lower() == "ollama":
            # Ollama doesn't require API keys
            api_key = ""
        else:
            raise ValueError(f"Unsupported LLM provider: {self.llm_provider}")

        return LLMConfig(
            provider=self.llm_provider,
            model_name=self.model_name,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
            api_key=api_key
        )

    def to_app_config(self) -> AppConfig:
        """Convert to AppConfig model."""
        return AppConfig(
            server_host=self.server_host,
            server_port=self.server_port,
            max_file_size_mb=self.max_file_size_mb,
            allowed_extensions=self.allowed_extensions,
            data_storage_path=self.data_storage_path,
            log_level=self.log_level,
            llm_config=self.llm_config
        )


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached application settings.

    Returns:
        Settings: Application settings
    """
    return Settings()


def setup_directories() -> None:
    """Create necessary directories if they don't exist."""
    settings = get_settings()

    directories = [
        settings.upload_dir,
        os.path.dirname(settings.data_storage_path),
        os.path.dirname(settings.log_file)
    ]

    for directory in directories:
        if directory and not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)


def validate_configuration() -> None:
    """Validate configuration settings."""
    settings = get_settings()

    # Validate LLM provider
    supported_providers = ["openai", "anthropic", "ollama"]
    if settings.llm_provider.lower() not in supported_providers:
        raise ValueError(f"Unsupported LLM provider: {settings.llm_provider}")

    # Validate API key
    try:
        settings.llm_config  # This will raise if API key is missing
    except ValueError as e:
        raise ValueError(f"Configuration error: {str(e)}")

    # Validate file extensions
    supported_extensions = ["pdf", "docx"]
    for ext in settings.allowed_extensions:
        if ext.lower() not in supported_extensions:
            raise ValueError(f"Unsupported file extension: {ext}")

    # Validate numeric settings
    if settings.max_file_size_mb <= 0:
        raise ValueError("Max file size must be positive")

    if settings.max_tokens <= 0:
        raise ValueError("Max tokens must be positive")

    if not (0 <= settings.temperature <= 2):
        raise ValueError("Temperature must be between 0 and 2")
