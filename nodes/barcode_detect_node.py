from __future__ import annotations

import cv2
import numpy as np

from core.node_base import Node, NodeExecutionError, ParameterSpec


class BarcodeDetectNode(Node):
    """Detects barcode regions in an image using morphological operations and contour detection."""

    type_name = "barcode_detect"
    display_name = "Barcode Detect"

    def __init__(self) -> None:
        super().__init__()
        self.params = {
            "blur_kernel": 1,
            "threshold_value": 225,
            "morph_close_kernel": 7,
            "morph_close_height": 2,
            "erode_iterations": 4,
            "dilate_iterations": 0,
            "min_area": 500.0,
            "max_area": 200000.0,
            "padding": 10,
            "draw_boxes": 1,
            "show_gradient": 0,
        }

    def get_parameter_specs(self) -> list[ParameterSpec]:
        return [
            ParameterSpec("blur_kernel", "int", "Blur Kernel Size", minimum=1, maximum=51, step=2),
            ParameterSpec("threshold_value", "int", "Threshold Value", minimum=0, maximum=255, step=1),
            ParameterSpec("morph_close_kernel", "int", "Morph Close Kernel Width", minimum=3, maximum=101, step=2),
            ParameterSpec("morph_close_height", "int", "Morph Close Kernel Height", minimum=1, maximum=51, step=2),
            ParameterSpec("erode_iterations", "int", "Erode Iterations", minimum=0, maximum=20, step=1),
            ParameterSpec("dilate_iterations", "int", "Dilate Iterations", minimum=0, maximum=20, step=1),
            ParameterSpec("min_area", "float", "Min Contour Area", minimum=10.0, maximum=50000.0, step=100.0),
            ParameterSpec("max_area", "float", "Max Contour Area", minimum=100.0, maximum=2000000.0, step=1000.0),
            ParameterSpec("padding", "int", "ROI Padding", minimum=0, maximum=100, step=5),
            ParameterSpec("draw_boxes", "int", "Draw Boxes (0=no, 1=yes)", minimum=0, maximum=1, step=1),
            ParameterSpec("show_gradient", "int", "Show Gradient (0=no, 1=yes)", minimum=0, maximum=1, step=1),
        ]

    def validate(self, input_image: object) -> None:
        if input_image is None:
            raise NodeExecutionError("Input image is None")

    def process(self, input_image: object) -> object:
        image = input_image.copy()

        blur_kernel = int(self.params.get("blur_kernel", 1))
        threshold_value = int(self.params.get("threshold_value", 225))
        morph_close_kernel = int(self.params.get("morph_close_kernel", 21))
        morph_close_height = int(self.params.get("morph_close_height", 7))
        erode_iterations = int(self.params.get("erode_iterations", 4))
        dilate_iterations = int(self.params.get("dilate_iterations", 4))
        min_area = float(self.params.get("min_area", 500.0))
        max_area = float(self.params.get("max_area", 200000.0))
        padding = int(self.params.get("padding", 10))
        draw_boxes = int(self.params.get("draw_boxes", 1))
        show_gradient = int(self.params.get("show_gradient", 0))

        if max_area < min_area:
            max_area = min_area

        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        grad_x = cv2.Scharr(gray, cv2.CV_32F, 1, 0)
        grad_y = cv2.Scharr(gray, cv2.CV_32F, 0, 1)

        gradient = cv2.subtract(grad_x, grad_y)
        gradient = cv2.convertScaleAbs(gradient)

        if blur_kernel > 1:
            if blur_kernel % 2 == 0:
                blur_kernel += 1
            blurred = cv2.blur(gradient, (blur_kernel, blur_kernel))
        else:
            blurred = gradient

        _, thresh = cv2.threshold(blurred, threshold_value, 255, cv2.THRESH_BINARY)

        if show_gradient:
            viz_gradient = cv2.convertScaleAbs(gradient)
            viz_gradient_color = cv2.cvtColor(viz_gradient, cv2.COLOR_GRAY2BGR)
            cv2.putText(
                viz_gradient_color,
                "Gradient Visualization",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 0),
                2,
            )
            image = cv2.addWeighted(image, 0.7, viz_gradient_color, 0.3, 0)

        if morph_close_kernel % 2 == 0:
            morph_close_kernel += 1
        if morph_close_height % 2 == 0:
            morph_close_height += 1

        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (morph_close_kernel, morph_close_height))
        closed = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)

        if erode_iterations > 0:
            erode_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
            closed = cv2.erode(closed, erode_kernel, iterations=erode_iterations)

        if dilate_iterations > 0:
            dilate_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
            closed = cv2.dilate(closed, dilate_kernel, iterations=dilate_iterations)

        contours, _ = cv2.findContours(closed.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        if not contours:
            if draw_boxes:
                cv2.putText(
                    image,
                    "No barcode contours detected",
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 0, 255),
                    2,
                )
            return image

        largest_contour = max(contours, key=cv2.contourArea, default=None)
        largest_area = cv2.contourArea(largest_contour) if largest_contour is not None else 0.0
        if largest_contour is None or largest_area < min_area or largest_area > max_area:
            if draw_boxes:
                cv2.putText(
                    image,
                    f"Contour out of range ({int(min_area)}-{int(max_area)})",
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 165, 255),
                    2,
                )
            return image

        rect = cv2.minAreaRect(largest_contour)
        vertices = cv2.boxPoints(rect)
        vertices = np.intp(vertices)

        if draw_boxes:
            cv2.drawContours(image, [vertices], 0, (0, 255, 0), 3)

            roi = cv2.boundingRect(largest_contour)
            x, y, w, h = roi
            x = max(0, x - padding)
            y = max(0, y - padding)
            w = min(image.shape[1] - x, w + (2 * padding))
            h = min(image.shape[0] - y, h + (2 * padding))

            cv2.rectangle(image, (x, y), (x + w, y + h), (255, 0, 0), 2)

            area = int(cv2.contourArea(largest_contour))
            cv2.putText(
                image,
                f"Area: {area} | Contours: {len(contours)}",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 0),
                2,
            )

        return image
