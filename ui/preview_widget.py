from __future__ import annotations

import numpy as np

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QLabel, QTextEdit, QVBoxLayout, QWidget


class PreviewWidget(QWidget):
    def __init__(self) -> None:
        super().__init__()

        self._preview_label = QLabel("Preview")
        self._preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._preview_label.setMinimumHeight(220)
        self._preview_label.setStyleSheet("background: #0f172a; color: #cbd5e1; border: 1px solid #334155;")

        self._log = QTextEdit()
        self._log.setReadOnly(True)
        self._log.setMaximumHeight(140)

        self._last_qimage: QImage | None = None

        root = QVBoxLayout(self)
        root.addWidget(self._preview_label, 1)
        root.addWidget(self._log)

    def set_image(self, image: object) -> None:
        if image is None:
            self._preview_label.setText("No image")
            self._preview_label.setPixmap(QPixmap())
            self._last_qimage = None
            return

        if not isinstance(image, np.ndarray):
            self.append_log("Preview error: unsupported image type.")
            return

        qimg = self._to_qimage(image)
        self._last_qimage = qimg
        self._update_pixmap()

    def append_log(self, message: str) -> None:
        self._log.append(message)

    def _to_qimage(self, img: np.ndarray) -> QImage:
        if len(img.shape) == 2:
            h, w = img.shape
            bytes_per_line = w
            return QImage(img.data, w, h, bytes_per_line, QImage.Format.Format_Grayscale8).copy()

        h, w, ch = img.shape
        if ch == 3:
            rgb = img[:, :, ::-1].copy()
            bytes_per_line = ch * w
            return QImage(rgb.data, w, h, bytes_per_line, QImage.Format.Format_RGB888).copy()

        rgba = img[:, :, [2, 1, 0, 3]].copy()
        bytes_per_line = 4 * w
        return QImage(rgba.data, w, h, bytes_per_line, QImage.Format.Format_RGBA8888).copy()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._update_pixmap()

    def _update_pixmap(self) -> None:
        if self._last_qimage is None:
            return

        pix = QPixmap.fromImage(self._last_qimage)
        scaled = pix.scaled(
            self._preview_label.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self._preview_label.setPixmap(scaled)
