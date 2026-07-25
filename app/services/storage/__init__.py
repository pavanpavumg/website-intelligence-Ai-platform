from .base import BaseStorage
from .local import LocalStorage
from .manager import StorageManager, storage
from .paths import (
    BACKUPS,
    CACHE,
    CRAWL_METADATA,
    CRAWLS,
    EXPORTS,
    JSON_REPORTS,
    LOGS,
    MARKDOWN_REPORTS,
    PDF_REPORTS,
    PROCESSED_CRAWLS,
    PROJECT_ROOT,
    RAW_CRAWLS,
    REPORTS,
    STORAGE,
    TEMP,
)
from .serializers import ModelSerializer

storage_manager = storage

__all__ = [
    "BACKUPS",
    "CACHE",
    "CRAWLS",
    "CRAWL_METADATA",
    "EXPORTS",
    "JSON_REPORTS",
    "LOGS",
    "MARKDOWN_REPORTS",
    "PDF_REPORTS",
    "PROCESSED_CRAWLS",
    "PROJECT_ROOT",
    "RAW_CRAWLS",
    "REPORTS",
    "STORAGE",
    "TEMP",
    "BaseStorage",
    "LocalStorage",
    "ModelSerializer",
    "StorageManager",
    "storage",
    "storage_manager",
]
