from pathlib import Path
from typing import Any, Type, TypeVar
from pydantic import BaseModel

from app.utils import get_logger
from .paths import ALL_DIRECTORIES
from .local import LocalStorage
from .base import BaseStorage
from .serializers import ModelSerializer

logger = get_logger("StorageManager")
ModelVar = TypeVar("ModelVar", bound=BaseModel)


class StorageManager:
    def __init__(self, backend: BaseStorage | None = None):
        # Default to LocalStorage if no backend is provided
        self.backend = backend or LocalStorage()

    def initialize(self) -> None:
        """
        Create directories, check write permissions, and log setup status.
        """
        logger.info("Initializing storage directory structure...")
        
        for directory in ALL_DIRECTORIES:
            try:
                directory.mkdir(parents=True, exist_ok=True)
                
                # Verify write access by writing and deleting a temporary test file
                test_file = directory / ".storage_test"
                test_file.write_text("write_test", encoding="utf-8")
                test_file.unlink()
                
            except Exception as e:
                logger.error(f"Storage permission or initialization error for directory {directory}: {e}")
                raise RuntimeError(f"Storage initialization failed for {directory}") from e
                
        logger.success("All storage directories initialized and verified writable.")

    def save_json(self, path: Path, data: dict[str, Any]) -> Path:
        return self.backend.save_json(path, data)

    def load_json(self, path: Path) -> dict[str, Any]:
        return self.backend.load_json(path)

    def save_text(self, path: Path, text: str) -> Path:
        return self.backend.save_text(path, text)

    def load_text(self, path: Path) -> str:
        return self.backend.load_text(path)

    def save_binary(self, path: Path, content: bytes) -> Path:
        return self.backend.save_binary(path, content)

    def load_binary(self, path: Path) -> bytes:
        return self.backend.load_binary(path)

    def delete(self, path: Path) -> None:
        self.backend.delete(path)

    # Pydantic model serialization integration
    def save_model(self, path: Path, model: BaseModel) -> Path:
        """Serialize and save a Pydantic model to a JSON file."""
        json_str = ModelSerializer.to_json(model)
        return self.save_text(path, json_str)

    def load_model(self, path: Path, model_class: Type[ModelVar]) -> ModelVar:
        """Load and deserialize a JSON file into a Pydantic model."""
        json_str = self.load_text(path)
        return ModelSerializer.from_json(model_class, json_str)

    async def save_crawl(self, result: Any) -> Path:
        """Save crawl results asynchronously to the RAW_CRAWLS path."""
        from .paths import RAW_CRAWLS
        import asyncio
        
        domain = result.root_url.host or "unknown"
        timestamp_str = result.started_at.strftime("%Y%m%d_%H%M%S")
        filename = f"crawl_{domain}_{timestamp_str}.json"
        path = RAW_CRAWLS / filename
        
        await asyncio.to_thread(self.save_model, path, result)
        return path


# Expose a default instance of the StorageManager
storage = StorageManager()
