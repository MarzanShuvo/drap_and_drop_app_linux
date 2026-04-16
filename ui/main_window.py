from __future__ import annotations

from typing import Dict, Type

import cv2
from PySide6.QtCore import QMimeData, Qt, QTimer
from PySide6.QtGui import QDrag
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from core.execution_engine import ExecutionEngine
from core.graph_manager import GraphError, GraphManager
from core.node_base import Node
from nodes.barcode_detect_node import BarcodeDetectNode
from nodes.blur_node import BlurNode
from nodes.canny_node import CannyNode
from nodes.grayscale_node import GrayscaleNode
from nodes.load_image_node import LoadImageNode
from nodes.preview_node import PreviewNode
from nodes.save_node import SaveNode
from nodes.webcam_capture_node import WebcamCaptureNode
from nodes.threshold_node import ThresholdNode
from ui.canvas_widget import CanvasView
from ui.parameter_panel import ParameterPanel
from ui.preview_widget import PreviewWidget


NODE_TYPES: Dict[str, Type[Node]] = {
    "Load Image": LoadImageNode,
    "Webcam Capture": WebcamCaptureNode,
    "Grayscale": GrayscaleNode,
    "Blur": BlurNode,
    "Threshold": ThresholdNode,
    "Canny": CannyNode,
    "Barcode Detect": BarcodeDetectNode,
    "Preview": PreviewNode,
    "Save": SaveNode,
}


class NodeToolboxList(QListWidget):
    """List widget that drags node names as plain text for the canvas drop handler."""

    def startDrag(self, supported_actions) -> None:
        item = self.currentItem()
        if item is None:
            return

        mime = QMimeData()
        mime.setText(item.text())

        drag = QDrag(self)
        drag.setMimeData(mime)
        drag.exec(supported_actions)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Image Pipeline MVP")
        self.resize(1400, 860)

        self.graph = GraphManager()
        self.engine = ExecutionEngine(self.graph)

        self._selected_node_id = ""

        self.toolbox = self._build_toolbox()
        self.canvas = CanvasView()
        self.param_panel = ParameterPanel()
        self.preview = PreviewWidget()

        self.run_btn = QPushButton("Run Graph")
        self.run_btn.clicked.connect(self._run_graph)

        self.save_preview_btn = QPushButton("Save Preview As...")
        self.save_preview_btn.clicked.connect(self._save_current_preview)

        self.live_webcam_btn = QPushButton("Start Live Webcam")
        self.live_webcam_btn.clicked.connect(self._toggle_live_webcam)

        self.live_timer = QTimer(self)
        self.live_timer.setInterval(33)
        self.live_timer.timeout.connect(self._tick_live_webcam)

        connection_hint = QLabel("Click one node, then click another node to connect them.")
        connection_hint.setStyleSheet("color: #cbd5e1; font-weight: 600;")

        top_bar = QWidget()
        top_bar_layout = QHBoxLayout(top_bar)
        top_bar_layout.setContentsMargins(0, 0, 0, 0)
        top_bar_layout.addWidget(self.run_btn)
        top_bar_layout.addWidget(self.save_preview_btn)
        top_bar_layout.addWidget(self.live_webcam_btn)
        top_bar_layout.addWidget(connection_hint)
        top_bar_layout.addStretch(1)

        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        main_splitter.addWidget(self.toolbox)
        main_splitter.addWidget(self.canvas)
        main_splitter.addWidget(self.param_panel)
        main_splitter.setStretchFactor(0, 0)
        main_splitter.setStretchFactor(1, 1)
        main_splitter.setStretchFactor(2, 0)
        main_splitter.setSizes([230, 900, 260])

        vertical_splitter = QSplitter(Qt.Orientation.Vertical)
        vertical_splitter.addWidget(main_splitter)
        vertical_splitter.addWidget(self.preview)
        vertical_splitter.setStretchFactor(0, 3)
        vertical_splitter.setStretchFactor(1, 2)

        central = QWidget()
        root = QVBoxLayout(central)
        root.addWidget(top_bar)
        root.addWidget(vertical_splitter, 1)
        self.setCentralWidget(central)

        self.statusBar().showMessage("Click one node, then click another node to connect them.")

        self.canvas.node_dropped.connect(self._on_node_dropped)
        self.canvas.node_selected.connect(self._on_node_selected)
        self.canvas.connect_requested.connect(self._on_connect_requested)
        self.canvas.disconnect_requested.connect(self._on_disconnect_requested)
        self.canvas.delete_requested.connect(self._on_delete_requested)
        self.canvas.node_moved.connect(self._on_node_moved)
        self.param_panel.parameter_changed.connect(self._on_parameter_changed)
        self.param_panel.save_clicked.connect(self._on_save_clicked)

    def _build_toolbox(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.addWidget(QLabel("Nodes"))

        list_widget = NodeToolboxList()
        list_widget.setDragEnabled(True)
        list_widget.setSelectionMode(QListWidget.SelectionMode.SingleSelection)

        for display_name in NODE_TYPES:
            item = QListWidgetItem(display_name)
            list_widget.addItem(item)

        list_widget.itemDoubleClicked.connect(self._on_toolbox_double_clicked)

        help_label = QLabel("Drag node names to the canvas or double-click to add. Click one node, then click another node to connect them. Right-click a node to remove its incoming connection. Press Delete to remove the selected node.")
        help_label.setWordWrap(True)

        layout.addWidget(list_widget, 1)
        layout.addWidget(help_label)

        self.toolbox_list = list_widget
        return w

    def _on_toolbox_double_clicked(self, item: QListWidgetItem) -> None:
        self._create_node(item.text(), 80.0, 80.0)

    def _on_node_dropped(self, node_type: str, x: float, y: float) -> None:
        self._create_node(node_type, x, y)

    def _create_node(self, node_type: str, x: float, y: float) -> None:
        cls = NODE_TYPES.get(node_type)
        if cls is None:
            self.preview.append_log(f"Unknown node type: {node_type}")
            return

        node = cls()
        self.graph.add_node(node, x, y)
        self.canvas.add_node(node.id, node.display_name, x, y)
        self.preview.append_log(f"Added node: {node.display_name}")

    def _on_connect_requested(self, src_id: str, dst_id: str) -> None:
        try:
            self.graph.connect(src_id, dst_id)
            self.canvas.connect_nodes(src_id, dst_id)
            self.preview.append_log("Connected nodes.")
            self._run_graph(changed_node_id=dst_id)
        except GraphError as exc:
            self.preview.append_log(f"Connection error: {exc}")

    def _on_disconnect_requested(self, node_id: str) -> None:
        if self.graph.get_input_source(node_id) is None:
            self.preview.append_log("No incoming connection to remove.")
            return

        self.graph.disconnect_input(node_id)
        self.canvas.disconnect_input(node_id)
        self.preview.append_log("Connection removed.")
        self._run_graph(changed_node_id=node_id)

    def _on_delete_requested(self, node_id: str) -> None:
        node = self.graph.get_node(node_id)
        if node is None:
            return

        if self.live_timer.isActive() and node.type_name == "webcam_capture":
            self._stop_live_webcam("Live webcam stopped because the webcam node was deleted.")

        release = getattr(node, "release", None)
        if callable(release):
            release()

        self.graph.remove_node(node_id)
        self.canvas.remove_node(node_id)
        self.engine.clear_cache()

        if self._selected_node_id == node_id:
            self._selected_node_id = ""
            self.param_panel.set_node(None)
            self.preview.set_image(None)

        self.preview.append_log("Node deleted.")

    def _on_node_moved(self, node_id: str, x: float, y: float) -> None:
        self.graph.set_node_position(node_id, x, y)

    def _on_node_selected(self, node_id: str) -> None:
        self._selected_node_id = node_id
        node = self.graph.get_node(node_id) if node_id else None
        self.param_panel.set_node(node)

        if node_id and node_id in self.engine.cache:
            self.preview.set_image(self.engine.cache[node_id])

    def _on_parameter_changed(self, node_id: str, key: str, value: object) -> None:
        node = self.graph.get_node(node_id)
        if node is None:
            return

        node.set_param(key, value)
        self.preview.append_log(f"{node.display_name}: updated {key} = {value}")
        self._run_graph(changed_node_id=node_id)

    def _toggle_live_webcam(self) -> None:
        if self.live_timer.isActive():
            self.live_timer.stop()
            self.live_webcam_btn.setText("Start Live Webcam")
            self.preview.append_log("Live webcam stopped.")
            return

        webcam_node_id = self._find_webcam_node_id()
        if webcam_node_id is None:
            self.preview.append_log("Add and select a Webcam Capture node first.")
            return

        self.live_timer.start()
        self.live_webcam_btn.setText("Stop Live Webcam")
        self.preview.append_log(f"Live webcam started from node {webcam_node_id}.")
        self._tick_live_webcam()

    def _tick_live_webcam(self) -> None:
        webcam_node_id = self._find_webcam_node_id()
        if webcam_node_id is None:
            self._stop_live_webcam("No Webcam Capture node available.")
            return

        result = self.engine.execute(
            changed_node_id=webcam_node_id,
            on_preview=self._on_preview_node_output,
            skip_node_types={"save"},
        )

        if result.errors:
            for err in result.errors:
                self.preview.append_log(f"Error: {err}")
            self.statusBar().showMessage("Live webcam running with errors.")
        else:
            self.statusBar().showMessage("Live webcam running.")

        preview_image = self._latest_live_image(webcam_node_id)
        if preview_image is not None:
            self.preview.set_image(preview_image)

    def _stop_live_webcam(self, message: str | None = None) -> None:
        if self.live_timer.isActive():
            self.live_timer.stop()
        self.live_webcam_btn.setText("Start Live Webcam")
        if message:
            self.preview.append_log(message)

    def _find_webcam_node_id(self) -> str | None:
        if self._selected_node_id:
            node = self.graph.get_node(self._selected_node_id)
            if node is not None and node.type_name == "webcam_capture":
                return self._selected_node_id

        for node_id, record in self.graph.nodes.items():
            if record.node.type_name == "webcam_capture":
                return node_id

        return None

    def _latest_live_image(self, webcam_node_id: str) -> object | None:
        for node_id in reversed(self.graph.topological_order()):
            node = self.graph.get_node(node_id)
            if node is None or node.type_name == "save":
                continue

            image = self.engine.cache.get(node_id)
            if image is not None:
                return image

        return self.engine.cache.get(webcam_node_id)

    def _on_save_clicked(self, node_id: str) -> None:
        node = self.graph.get_node(node_id)
        if node is None:
            self.preview.append_log("Save node is missing.")
            return

        if node.type_name != "save":
            self.preview.append_log("Save button is only available for the Save node.")
            return

        self._run_graph(changed_node_id=node_id)
        self.preview.append_log("Save button pressed.")

    def _run_graph(self, changed_node_id: str | None = None) -> None:
        result = self.engine.execute(changed_node_id=changed_node_id, on_preview=self._on_preview_node_output)

        if result.errors:
            for err in result.errors:
                self.preview.append_log(f"Error: {err}")
            self.statusBar().showMessage("Graph executed with errors.")
        else:
            self.statusBar().showMessage("Graph executed successfully.")

        if self._selected_node_id and self._selected_node_id in self.engine.cache:
            self.preview.set_image(self.engine.cache[self._selected_node_id])

    def _on_preview_node_output(self, node_id: str, image: object) -> None:
        _ = node_id
        self.preview.set_image(image)
        self.preview.append_log("Preview node updated.")

    def _save_current_preview(self) -> None:
        if not self._selected_node_id:
            self.preview.append_log("Select a node first to save its output.")
            return

        image = self.engine.cache.get(self._selected_node_id)
        if image is None:
            self.preview.append_log("Selected node has no output to save.")
            return

        from PySide6.QtWidgets import QFileDialog

        path, _ = QFileDialog.getSaveFileName(self, "Save current preview", "preview_output.png")
        if not path:
            return

        ok = cv2.imwrite(path, image)
        if ok:
            self.preview.append_log(f"Saved preview image to: {path}")
        else:
            self.preview.append_log(f"Failed to save image to: {path}")

    def closeEvent(self, event) -> None:
        self._stop_live_webcam()
        for record in self.graph.nodes.values():
            release = getattr(record.node, "release", None)
            if callable(release):
                release()
        super().closeEvent(event)
