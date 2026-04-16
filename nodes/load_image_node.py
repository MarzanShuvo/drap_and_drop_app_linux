from __future__ import annotations

import cv2

from core.node_base import Node, NodeExecutionError, ParameterSpec


class LoadImageNode(Node):
    type_name = "load_image"
    display_name = "Load Image"

    def __init__(self) -> None:
        super().__init__()
        self.params = {
            "file_path": "",
        }

    def get_parameter_specs(self) -> list[ParameterSpec]:
        return [
            ParameterSpec("file_path", "text", "File Path"),
        ]

    def validate(self, input_image: object) -> None:
        path = str(self.params.get("file_path", "")).strip()
        if not path:
            raise NodeExecutionError("Load Image: file path is empty.")

    def process(self, input_image: object) -> object:
        path = str(self.params.get("file_path", ""))
        image = cv2.imread(path, cv2.IMREAD_COLOR)
        if image is None:
            raise NodeExecutionError(f"Load Image: unable to load image from '{path}'.")
        return image
