from __future__ import annotations

from typing import Dict, Optional

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QApplication,
    QGraphicsItem,
    QGraphicsObject,
    QGraphicsPathItem,
    QGraphicsScene,
    QGraphicsView,
)


class NodeItem(QGraphicsObject):
    moved = Signal(str, float, float)
    selection_changed = Signal(str, bool)
    clicked = Signal(str)
    disconnect_requested = Signal(str)

    WIDTH = 150
    HEIGHT = 80

    def __init__(self, node_id: str, title: str) -> None:
        super().__init__()
        self.node_id = node_id
        self.title = title
        self._armed_for_connection = False
        self._press_scene_pos = QPointF()
        self.setFlags(
            QGraphicsItem.GraphicsItemFlag.ItemIsMovable
            | QGraphicsItem.GraphicsItemFlag.ItemIsSelectable
            | QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges
        )

    def set_armed_for_connection(self, armed: bool) -> None:
        self._armed_for_connection = armed
        self.update()

    def boundingRect(self) -> QRectF:
        return QRectF(0, 0, self.WIDTH, self.HEIGHT)

    def input_port_scene_pos(self) -> QPointF:
        return self.mapToScene(QPointF(0, self.HEIGHT / 2))

    def output_port_scene_pos(self) -> QPointF:
        return self.mapToScene(QPointF(self.WIDTH, self.HEIGHT / 2))

    def paint(self, painter: QPainter, option, widget=None) -> None:
        rect = self.boundingRect()
        bg = QColor("#2f343f") if not self.isSelected() else QColor("#3f5577")
        border = QColor("#fbbf24") if self._armed_for_connection else QColor("#a6b1c2")

        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setBrush(bg)
        painter.setPen(QPen(border, 1.5))
        painter.drawRoundedRect(rect, 8, 8)

        painter.setPen(QColor("#edf2f7"))
        painter.drawText(QRectF(8, 8, rect.width() - 16, 24), Qt.AlignmentFlag.AlignLeft, self.title)

        painter.setBrush(QColor("#6ee7b7"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(QPointF(6, rect.height() / 2), 4, 4)

        painter.setBrush(QColor("#93c5fd"))
        painter.drawEllipse(QPointF(rect.width() - 6, rect.height() / 2), 4, 4)

    def itemChange(self, change: QGraphicsItem.GraphicsItemChange, value):
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged:
            pos = self.scenePos()
            self.moved.emit(self.node_id, pos.x(), pos.y())
        if change == QGraphicsItem.GraphicsItemChange.ItemSelectedHasChanged:
            self.selection_changed.emit(self.node_id, bool(value))
        return super().itemChange(change, value)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._press_scene_pos = event.scenePos()
        elif event.button() == Qt.MouseButton.RightButton:
            self.disconnect_requested.emit(self.node_id)
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        super().mouseReleaseEvent(event)

        if event.button() != Qt.MouseButton.LeftButton:
            return

        if (event.scenePos() - self._press_scene_pos).manhattanLength() <= QApplication.startDragDistance():
            self.clicked.emit(self.node_id)


class EdgeItem(QGraphicsPathItem):
    def __init__(self, src: NodeItem, dst: NodeItem) -> None:
        super().__init__()
        self.src = src
        self.dst = dst
        self.setZValue(-1)
        self.setPen(QPen(QColor("#94a3b8"), 2))
        self.update_path()

    def update_path(self) -> None:
        p1 = self.src.output_port_scene_pos()
        p2 = self.dst.input_port_scene_pos()

        path = QPainterPath(p1)
        dx = max(60.0, abs(p2.x() - p1.x()) * 0.5)
        c1 = QPointF(p1.x() + dx, p1.y())
        c2 = QPointF(p2.x() - dx, p2.y())
        path.cubicTo(c1, c2, p2)
        self.setPath(path)


class CanvasView(QGraphicsView):
    node_dropped = Signal(str, float, float)
    node_selected = Signal(str)
    node_moved = Signal(str, float, float)
    connect_requested = Signal(str, str)
    disconnect_requested = Signal(str)
    delete_requested = Signal(str)

    def __init__(self) -> None:
        scene = QGraphicsScene()
        super().__init__(scene)

        self._scene = scene
        self._node_items: Dict[str, NodeItem] = {}
        self._edges_by_dst: Dict[str, EdgeItem] = {}
        self._temp_line: Optional[QGraphicsPathItem] = None
        self._connect_source_id: Optional[str] = None

        self.setAcceptDrops(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        self.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.FullViewportUpdate)
        self.setBackgroundBrush(QColor("#1a1f2b"))

        self._scene.selectionChanged.connect(self._emit_selection)

    def add_node(self, node_id: str, title: str, x: float, y: float) -> None:
        item = NodeItem(node_id, title)
        item.setPos(x, y)
        item.moved.connect(self._on_node_moved)
        item.clicked.connect(self._on_node_clicked)
        item.disconnect_requested.connect(self.disconnect_requested.emit)
        self._scene.addItem(item)
        self._node_items[node_id] = item

    def connect_nodes(self, src_id: str, dst_id: str) -> None:
        src = self._node_items.get(src_id)
        dst = self._node_items.get(dst_id)
        if not src or not dst:
            return

        self.disconnect_input(dst_id)

        edge = EdgeItem(src, dst)
        self._scene.addItem(edge)
        self._edges_by_dst[dst_id] = edge

    def _set_connection_source(self, node_id: Optional[str]) -> None:
        self._connect_source_id = node_id
        for item in self._node_items.values():
            item.set_armed_for_connection(item.node_id == node_id)

    def _on_node_clicked(self, node_id: str) -> None:
        if self._connect_source_id is None:
            self._set_connection_source(node_id)
            return

        if self._connect_source_id == node_id:
            self._set_connection_source(None)
            return

        self.connect_requested.emit(self._connect_source_id, node_id)
        self._set_connection_source(None)

    def disconnect_input(self, dst_id: str) -> None:
        edge = self._edges_by_dst.pop(dst_id, None)
        if edge is not None:
            self._scene.removeItem(edge)

    def _on_node_moved(self, node_id: str, x: float, y: float) -> None:
        for dst_id, edge in self._edges_by_dst.items():
            if edge.src.node_id == node_id or dst_id == node_id:
                edge.update_path()
        self.node_moved.emit(node_id, x, y)

    def _emit_selection(self) -> None:
        selected = self._scene.selectedItems()
        if not selected:
            self.node_selected.emit("")
            return

        item = selected[0]
        if isinstance(item, NodeItem):
            self.node_selected.emit(item.node_id)
        else:
            self.node_selected.emit("")
            self._set_connection_source(None)

    def dragEnterEvent(self, event) -> None:
        if event.mimeData().hasText():
            event.acceptProposedAction()
            return
        event.ignore()

    def dragMoveEvent(self, event) -> None:
        if event.mimeData().hasText():
            event.acceptProposedAction()
            return
        event.ignore()

    def dropEvent(self, event) -> None:
        if not event.mimeData().hasText():
            event.ignore()
            return
        node_type = event.mimeData().text().strip()
        scene_pos = self.mapToScene(event.position().toPoint())
        self.node_dropped.emit(node_type, scene_pos.x(), scene_pos.y())
        event.acceptProposedAction()

    def mousePressEvent(self, event) -> None:
        item = self.itemAt(event.pos())
        node_item = self._resolve_node_item(item)

        if (
            event.button() == Qt.MouseButton.LeftButton
            and event.modifiers() & Qt.KeyboardModifier.ShiftModifier
            and node_item is not None
        ):
            self._connect_source_id = node_item.node_id
            self._set_connection_source(node_item.node_id)
            start = node_item.output_port_scene_pos()
            path = QPainterPath(start)
            path.lineTo(start)
            self._temp_line = QGraphicsPathItem(path)
            self._temp_line.setPen(QPen(QColor("#fbbf24"), 2, Qt.PenStyle.DashLine))
            self._scene.addItem(self._temp_line)
            event.accept()
            return

        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._temp_line is not None and self._connect_source_id is not None:
            src_item = self._node_items.get(self._connect_source_id)
            if src_item is None:
                return
            start = src_item.output_port_scene_pos()
            end = self.mapToScene(event.pos())

            path = QPainterPath(start)
            path.lineTo(end)
            self._temp_line.setPath(path)
            event.accept()
            return

        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if self._temp_line is not None and self._connect_source_id is not None:
            item = self.itemAt(event.pos())
            target = self._resolve_node_item(item)

            self._scene.removeItem(self._temp_line)
            self._temp_line = None

            if target is not None and target.node_id != self._connect_source_id:
                self.connect_requested.emit(self._connect_source_id, target.node_id)

            self._connect_source_id = None
            self._set_connection_source(None)
            event.accept()
            return

        super().mouseReleaseEvent(event)

    def clear_connection_source(self) -> None:
        self._set_connection_source(None)

    def remove_node(self, node_id: str) -> None:
        node_item = self._node_items.pop(node_id, None)
        if node_item is not None:
            self._scene.removeItem(node_item)

        edges_to_remove = []
        for dst_id, edge in self._edges_by_dst.items():
            if dst_id == node_id or edge.src.node_id == node_id:
                edges_to_remove.append(dst_id)

        for dst_id in edges_to_remove:
            edge = self._edges_by_dst.pop(dst_id, None)
            if edge is not None:
                self._scene.removeItem(edge)

        if self._connect_source_id == node_id:
            self._set_connection_source(None)

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Delete:
            selected = self._scene.selectedItems()
            if selected and isinstance(selected[0], NodeItem):
                self.delete_requested.emit(selected[0].node_id)
                event.accept()
                return

        super().keyPressEvent(event)

    def _resolve_node_item(self, item: Optional[QGraphicsItem]) -> Optional[NodeItem]:
        current = item
        while current is not None:
            if isinstance(current, NodeItem):
                return current
            current = current.parentItem()
        return None
