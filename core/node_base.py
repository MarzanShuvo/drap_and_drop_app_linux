from __future__ import annotations

from dataclasses import dataclass
import uuid
from typing import Any, Dict, Optional


@dataclass
class ParameterSpec:
    """Describes how a node parameter should be edited in the UI."""

    key: str
    kind: str  # text | int | float
    label: str
    minimum: float | None = None
    maximum: float | None = None
    step: float | None = None


class NodeExecutionError(Exception):
    pass


class Node:
    """Base class for all processing nodes."""

    type_name: str = "Base"
    display_name: str = "Base Node"

    def __init__(self) -> None:
        self.id = str(uuid.uuid4())
        self.params: Dict[str, Any] = {}

    def get_parameter_specs(self) -> list[ParameterSpec]:
        return []

    def set_param(self, key: str, value: Any) -> None:
        self.params[key] = value

    def process(self, input_image: Any) -> Any:
        """Execute this node's processing logic and return output image."""
        raise NotImplementedError

    def validate(self, input_image: Any) -> None:
        """Validate node preconditions before execution."""
        return

    def execute(self, input_image: Optional[Any]) -> Any:
        self.validate(input_image)
        try:
            return self.process(input_image)
        except NodeExecutionError:
            raise
        except Exception as exc:
            raise NodeExecutionError(f"{self.display_name}: {exc}") from exc
