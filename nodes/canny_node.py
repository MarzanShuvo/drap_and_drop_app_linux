from __future__ import annotations

import cv2

from core.node_base import Node, NodeExecutionError, ParameterSpec


class CannyNode(Node):
    type_name = "canny"
    display_name = "Canny"

    def __init__(self) -> None:
        super().__init__()
        self.params = {
            "threshold1": 50,
            "threshold2": 150,
        }

    def get_parameter_specs(self) -> list[ParameterSpec]:
        return [
            ParameterSpec("threshold1", "int", "Threshold 1", minimum=0, maximum=500, step=1),
            ParameterSpec("threshold2", "int", "Threshold 2", minimum=0, maximum=500, step=1),
        ]

    def validate(self, input_image: object) -> None:
        if input_image is None:
            raise NodeExecutionError("Canny: missing input image.")

    def process(self, input_image: object) -> object:
        gray = input_image
        if len(gray.shape) == 3:
            gray = cv2.cvtColor(gray, cv2.COLOR_BGR2GRAY)

        t1 = int(self.params.get("threshold1", 50))
        t2 = int(self.params.get("threshold2", 150))
        return cv2.Canny(gray, t1, t2)
