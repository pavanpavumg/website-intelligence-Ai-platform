import json
from typing import Any


class JsonSerializer:

    @staticmethod
    def dumps(
        value: Any,
    ) -> str:

        return json.dumps(
            value,
            default=str,
        )

    @staticmethod
    def loads(
        value: str,
    ) -> Any:

        return json.loads(value)
