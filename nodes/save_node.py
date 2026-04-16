from __future__ import annotations

import cv2
from pathlib import Path

from core.node_base import Node, NodeExecutionError, ParameterSpec


class SaveNode(Node):
    type_name = "save"
    display_name = "Save"
    _supported_extensions = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"}

    def __init__(self) -> None:
        super().__init__()
        self.params = {
            "output_path": "output.png",
        }

    def get_parameter_specs(self) -> list[ParameterSpec]:
        return [
            ParameterSpec("output_path", "text", "Output Path"),
        ]

    def validate(self, input_image: object) -> None:
        if input_image is None:
            raise NodeExecutionError("Save: missing input image.")
        output_path = self._normalize_output_path(str(self.params.get("output_path", "")).strip())
        if not output_path:
            raise NodeExecutionError("Save: output path is empty.")

    def process(self, input_image: object) -> object:
        output_path = self._normalize_output_path(str(self.params.get("output_path", "output.png")))
        ok = cv2.imwrite(output_path, input_image)
        if not ok:
            raise NodeExecutionError(
                f"Save: failed to write '{output_path}'. Use a supported extension such as .png, .jpg, or .bmp."
            )
        return input_image

    def _normalize_output_path(self, output_path: str) -> str:
        path = Path(output_path).expanduser()
        suffix = path.suffix.lower()

        if not suffix:
            path = path.with_suffix(".png")
        elif suffix not in self._supported_extensions:
            raise NodeExecutionError(
                f"Save: unsupported output extension '{suffix}'. Use .png, .jpg, .jpeg, .bmp, .tif, or .tiff."
            )

        return str(path)
