import json
from pathlib import Path
from typing import Any

from .base import BaseStorage


class LocalStorage(BaseStorage):

    def save_json(self, path: Path, data: dict[str, Any]) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=2, ensure_ascii=False)
        return path

    def load_json(self, path: Path) -> dict[str, Any]:
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)

    def save_text(self, path: Path, text: str) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as file:
            file.write(text)
        return path

    def load_text(self, path: Path) -> str:
        with open(path, "r", encoding="utf-8") as file:
            return file.read()

    def save_binary(self, path: Path, content: bytes) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "wb") as file:
            file.write(content)
        return path

    def load_binary(self, path: Path) -> bytes:
        with open(path, "rb") as file:
            return file.read()

    def delete(self, path: Path) -> None:
        if path.exists():
            path.unlink()
