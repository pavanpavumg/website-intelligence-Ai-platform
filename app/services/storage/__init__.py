from .paths import (
    PROJECT_ROOT,
    STORAGE,
    CACHE,
    CRAWLS,
    RAW_CRAWLS,
    PROCESSED_CRAWLS,
    CRAWL_METADATA,
    REPORTS,
    PDF_REPORTS,
    MARKDOWN_REPORTS,
    JSON_REPORTS,
    LOGS,
    TEMP,
    EXPORTS,
    BACKUPS,
)
from .base import BaseStorage
from .local import LocalStorage
from .serializers import ModelSerializer
from .manager import StorageManager, storage

storage_manager = storage

__all__ = [
    "PROJECT_ROOT",
    "STORAGE",
    "CACHE",
    "CRAWLS",
    "RAW_CRAWLS",
    "PROCESSED_CRAWLS",
    "CRAWL_METADATA",
    "REPORTS",
    "PDF_REPORTS",
    "MARKDOWN_REPORTS",
    "JSON_REPORTS",
    "LOGS",
    "TEMP",
    "EXPORTS",
    "BACKUPS",
    "BaseStorage",
    "LocalStorage",
    "ModelSerializer",
    "StorageManager",
    "storage",
    "storage_manager",
]
