from __future__ import annotations

import cv2

from core.node_base import Node, NodeExecutionError, ParameterSpec


class WebcamCaptureNode(Node):
    type_name = "webcam_capture"
    display_name = "Webcam Capture"

    def __init__(self) -> None:
        super().__init__()
        self.params = {
            "device_index": 0,
        }
        self._capture: cv2.VideoCapture | None = None
        self._open_device_index: int = -1
        self._last_failed_source: int = -1
        self._last_failed_error: str = ""

    def get_parameter_specs(self) -> list[ParameterSpec]:
        return [
            ParameterSpec("device_index", "int", "Device Index", minimum=0, maximum=32, step=1),
        ]

    def validate(self, input_image: object) -> None:
        device_index = int(self.params.get("device_index", 0))
        if device_index < 0:
            raise NodeExecutionError("Webcam Capture: device index must be 0 or greater.")

    def process(self, input_image: object) -> object:
        device_index = int(self.params.get("device_index", 0))

        if device_index == self._last_failed_source and self._last_failed_error:
            raise NodeExecutionError(self._last_failed_error)

        if self._capture is None or self._open_device_index != device_index:
            self.release()
            self._capture = cv2.VideoCapture(device_index)
            self._open_device_index = device_index

        if self._capture is None or not self._capture.isOpened():
            error_message = (
                f"Webcam Capture: unable to open camera device {device_index}. "
                f"Try 0, 1, 2, etc."
            )

            self._last_failed_source = device_index
            self._last_failed_error = error_message
            self.release()
            raise NodeExecutionError(error_message)

        ok, frame = self._capture.read()

        if not ok or frame is None:
            error_message = f"Webcam Capture: unable to read a frame from device {device_index}."
            self._last_failed_source = device_index
            self._last_failed_error = error_message
            raise NodeExecutionError(error_message)

        self._last_failed_source = -1
        self._last_failed_error = ""

        return frame

    def release(self) -> None:
        if self._capture is not None:
            self._capture.release()
            self._capture = None
        self._open_device_index = -1
