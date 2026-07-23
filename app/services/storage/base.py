from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any


class BaseStorage(ABC):

    @abstractmethod
    def save_json(self, path: Path, data: dict[str, Any]) -> Path:
        pass

    @abstractmethod
    def load_json(self, path: Path) -> dict[str, Any]:
        pass

    @abstractmethod
    def save_text(self, path: Path, text: str) -> Path:
        pass

    @abstractmethod
    def load_text(self, path: Path) -> str:
        pass

    @abstractmethod
    def save_binary(self, path: Path, content: bytes) -> Path:
        pass

    @abstractmethod
    def load_binary(self, path: Path) -> bytes:
        pass

    @abstractmethod
    def delete(self, path: Path) -> None:
        pass
