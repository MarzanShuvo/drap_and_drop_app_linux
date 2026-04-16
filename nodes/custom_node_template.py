from __future__ import annotations

import cv2

from core.node_base import Node, NodeExecutionError, ParameterSpec


class CustomNode(Node):
    """Copy this class and rename it to create a new node."""

    type_name = "custom"
    display_name = "Custom"

    def __init__(self) -> None:
        super().__init__()
        self.params = {
            "enabled": 1,
            "strength": 1.0,
            "note": "",
        }

    def get_parameter_specs(self) -> list[ParameterSpec]:
        return [
            ParameterSpec("enabled", "int", "Enabled", minimum=0, maximum=1, step=1),
            ParameterSpec("strength", "float", "Strength", minimum=0.0, maximum=10.0, step=0.1),
            ParameterSpec("note", "text", "Note"),
        ]

    def validate(self, input_image: object) -> None:
        # Use this for required inputs or parameter checks.
        if input_image is None:
            raise NodeExecutionError("Custom: missing input image.")

    def process(self, input_image: object) -> object:
        # Replace this with your own OpenCV logic.
        # This demo just returns the image unchanged when enabled=1.
        enabled = int(self.params.get("enabled", 1))
        if enabled == 0:
            return input_image

        # Example tiny operation: light blur controlled by strength.
        strength = float(self.params.get("strength", 1.0))
        k = max(1, int(strength * 2) | 1)
        return cv2.GaussianBlur(input_image, (k, k), sigmaX=strength)
