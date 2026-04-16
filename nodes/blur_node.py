from __future__ import annotations

import cv2

from core.node_base import Node, NodeExecutionError, ParameterSpec


class BlurNode(Node):
    type_name = "blur"
    display_name = "Blur"

    def __init__(self) -> None:
        super().__init__()
        self.params = {
            "kernel_size": 5,
            "sigma": 1.0,
        }

    def get_parameter_specs(self) -> list[ParameterSpec]:
        return [
            ParameterSpec("kernel_size", "int", "Kernel Size", minimum=1, maximum=51, step=2),
            ParameterSpec("sigma", "float", "Sigma", minimum=0.0, maximum=50.0, step=0.1),
        ]

    def validate(self, input_image: object) -> None:
        if input_image is None:
            raise NodeExecutionError("Blur: missing input image.")

    def process(self, input_image: object) -> object:
        k = int(self.params.get("kernel_size", 5))
        if k % 2 == 0:
            k += 1
        sigma = float(self.params.get("sigma", 1.0))
        return cv2.GaussianBlur(input_image, (k, k), sigmaX=sigma)
