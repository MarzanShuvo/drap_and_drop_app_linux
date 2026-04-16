from __future__ import annotations

from functools import partial

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from core.node_base import Node, ParameterSpec


class ParameterPanel(QWidget):
    parameter_changed = Signal(str, str, object)
    save_clicked = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self._node: Node | None = None

        self._title = QLabel("No node selected")
        self._title.setAlignment(Qt.AlignmentFlag.AlignLeft)

        self._form_widget = QWidget()
        self._form_layout = QFormLayout(self._form_widget)
        self._form_layout.setContentsMargins(0, 0, 0, 0)

        self._action_button = QPushButton("Save Image")
        self._action_button.clicked.connect(self._emit_save_clicked)
        self._action_button.setVisible(False)

        root = QVBoxLayout(self)
        root.addWidget(self._title)
        root.addWidget(self._form_widget)
        root.addWidget(self._action_button)
        root.addStretch(1)

    def set_node(self, node: Node | None) -> None:
        self._node = node
        self._clear_form()
        self._action_button.setVisible(False)

        if node is None:
            self._title.setText("No node selected")
            return

        self._title.setText(node.display_name)

        if node.type_name == "save":
            self._action_button.setVisible(True)

        specs = node.get_parameter_specs()
        for spec in specs:
            self._add_widget_for_spec(node, spec)

    def _clear_form(self) -> None:
        while self._form_layout.count():
            item = self._form_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _add_widget_for_spec(self, node: Node, spec: ParameterSpec) -> None:
        current_value = node.params.get(spec.key)

        if spec.kind == "int":
            spin = QSpinBox()
            spin.setMinimum(int(spec.minimum if spec.minimum is not None else -1000000))
            spin.setMaximum(int(spec.maximum if spec.maximum is not None else 1000000))
            spin.setSingleStep(int(spec.step if spec.step is not None else 1))
            spin.setValue(int(current_value if current_value is not None else 0))
            spin.valueChanged.connect(partial(self._emit_change, spec.key))
            self._form_layout.addRow(spec.label, spin)
            return

        if spec.kind == "float":
            dspin = QDoubleSpinBox()
            dspin.setMinimum(float(spec.minimum if spec.minimum is not None else -1e9))
            dspin.setMaximum(float(spec.maximum if spec.maximum is not None else 1e9))
            dspin.setSingleStep(float(spec.step if spec.step is not None else 0.1))
            dspin.setDecimals(3)
            dspin.setValue(float(current_value if current_value is not None else 0.0))
            dspin.valueChanged.connect(partial(self._emit_change, spec.key))
            self._form_layout.addRow(spec.label, dspin)
            return

        line = QLineEdit(str(current_value if current_value is not None else ""))
        line.editingFinished.connect(partial(self._emit_line_edit_change, spec.key, line))

        if "path" in spec.key:
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 0, 0, 0)
            browse = QPushButton("...")
            browse.setFixedWidth(32)
            browse.clicked.connect(partial(self._browse_path, spec.key, line))

            row_layout.addWidget(line)
            row_layout.addWidget(browse)
            self._form_layout.addRow(spec.label, row)
        else:
            self._form_layout.addRow(spec.label, line)

    def _browse_path(self, key: str, line: QLineEdit) -> None:
        if key.startswith("output"):
            path, _ = QFileDialog.getSaveFileName(self, "Select output image")
        else:
            path, _ = QFileDialog.getOpenFileName(self, "Select image", filter="Images (*.png *.jpg *.jpeg *.bmp)")

        if path:
            line.setText(path)
            self._emit_change(key, path)

    def _emit_line_edit_change(self, key: str, line: QLineEdit) -> None:
        self._emit_change(key, line.text())

    def _emit_change(self, key: str, value: object) -> None:
        if self._node is None:
            return
        self.parameter_changed.emit(self._node.id, key, value)

    def _emit_save_clicked(self) -> None:
        if self._node is None:
            return
        self.save_clicked.emit(self._node.id)
