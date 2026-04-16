from __future__ import annotations

from core.node_base import Node, NodeExecutionError


class PreviewNode(Node):
    type_name = "preview"
    display_name = "Preview"

    def validate(self, input_image: object) -> None:
        if input_image is None:
            raise NodeExecutionError("Preview: missing input image.")

    def process(self, input_image: object) -> object:
        return input_image
