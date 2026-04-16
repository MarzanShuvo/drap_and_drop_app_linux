from __future__ import annotations

import cv2

from core.node_base import Node, NodeExecutionError, ParameterSpec


class ThresholdNode(Node):
    type_name = "threshold"
    display_name = "Threshold"

    def __init__(self) -> None:
        super().__init__()
        self.params = {
            "threshold_value": 127,
            "max_value": 255,
        }

    def get_parameter_specs(self) -> list[ParameterSpec]:
        return [
            ParameterSpec("threshold_value", "int", "Threshold Value", minimum=0, maximum=255, step=1),
            ParameterSpec("max_value", "int", "Max Value", minimum=0, maximum=255, step=1),
        ]

    def validate(self, input_image: object) -> None:
        if input_image is None:
            raise NodeExecutionError("Threshold: missing input image.")

    def process(self, input_image: object) -> object:
        gray = input_image
        if len(gray.shape) == 3:
            gray = cv2.cvtColor(gray, cv2.COLOR_BGR2GRAY)

        t = int(self.params.get("threshold_value", 127))
        m = int(self.params.get("max_value", 255))
        _, out = cv2.threshold(gray, t, m, cv2.THRESH_BINARY)
        return out
