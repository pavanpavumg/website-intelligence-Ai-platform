import json
from typing import Any, Type, TypeVar
from pydantic import BaseModel

ModelVar = TypeVar("ModelVar", bound=BaseModel)


class ModelSerializer:
    @staticmethod
    def to_dict(model: BaseModel) -> dict[str, Any]:
        """Convert a Pydantic model to a dictionary."""
        return model.model_dump()

    @staticmethod
    def to_json(model: BaseModel, indent: int = 2) -> str:
        """Convert a Pydantic model to a JSON string."""
        return model.model_dump_json(indent=indent)

    @staticmethod
    def from_dict(model_class: Type[ModelVar], data: dict[str, Any]) -> ModelVar:
        """Instantiate a Pydantic model from a dictionary."""
        return model_class.model_validate(data)

    @staticmethod
    def from_json(model_class: Type[ModelVar], json_str: str) -> ModelVar:
        """Instantiate a Pydantic model from a JSON string."""
        return model_class.model_validate_json(json_str)
