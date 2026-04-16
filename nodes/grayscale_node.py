from __future__ import annotations

import cv2

from core.node_base import Node, NodeExecutionError


class GrayscaleNode(Node):
    type_name = "grayscale"
    display_name = "Grayscale"

    def validate(self, input_image: object) -> None:
        if input_image is None:
            raise NodeExecutionError("Grayscale: missing input image.")

    def process(self, input_image: object) -> object:
        return cv2.cvtColor(input_image, cv2.COLOR_BGR2GRAY)
