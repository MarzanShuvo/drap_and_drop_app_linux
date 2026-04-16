from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Dict, Optional

from core.node_base import Node


class GraphError(Exception):
    pass


@dataclass
class GraphNodeRecord:
    node: Node
    x: float = 0.0
    y: float = 0.0


class GraphManager:
    """Stores nodes and single-input edges for the MVP pipeline."""

    def __init__(self) -> None:
        self.nodes: Dict[str, GraphNodeRecord] = {}
        self.input_edges: Dict[str, str] = {}  # dst_id -> src_id

    def add_node(self, node: Node, x: float, y: float) -> None:
        self.nodes[node.id] = GraphNodeRecord(node=node, x=x, y=y)

    def remove_node(self, node_id: str) -> None:
        if node_id not in self.nodes:
            return
        self.nodes.pop(node_id)

        to_remove = [dst for dst, src in self.input_edges.items() if dst == node_id or src == node_id]
        for dst in to_remove:
            self.input_edges.pop(dst, None)

    def set_node_position(self, node_id: str, x: float, y: float) -> None:
        if node_id in self.nodes:
            self.nodes[node_id].x = x
            self.nodes[node_id].y = y

    def connect(self, src_id: str, dst_id: str) -> None:
        if src_id == dst_id:
            raise GraphError("Cannot connect a node to itself.")
        if src_id not in self.nodes or dst_id not in self.nodes:
            raise GraphError("Connection includes unknown node.")
        if dst_id in self.input_edges and self.input_edges[dst_id] == src_id:
            raise GraphError("Connection already exists.")
        if dst_id in self.input_edges and self.input_edges[dst_id] != src_id:
            raise GraphError("Destination already has an input connection.")

        self.input_edges[dst_id] = src_id
        if self.has_cycle():
            self.input_edges.pop(dst_id, None)
            raise GraphError("Connection would create a cycle.")

    def disconnect_input(self, dst_id: str) -> None:
        self.input_edges.pop(dst_id, None)

    def get_node(self, node_id: str) -> Optional[Node]:
        rec = self.nodes.get(node_id)
        return rec.node if rec else None

    def get_input_source(self, node_id: str) -> Optional[str]:
        return self.input_edges.get(node_id)

    def get_downstream_nodes(self, node_id: str) -> set[str]:
        downstream: set[str] = set()
        queue = deque([node_id])
        while queue:
            current = queue.popleft()
            for dst, src in self.input_edges.items():
                if src == current and dst not in downstream:
                    downstream.add(dst)
                    queue.append(dst)
        return downstream

    def has_cycle(self) -> bool:
        try:
            self.topological_order()
            return False
        except GraphError:
            return True

    def topological_order(self) -> list[str]:
        indegree: Dict[str, int] = {node_id: 0 for node_id in self.nodes}
        adjacency: Dict[str, list[str]] = {node_id: [] for node_id in self.nodes}

        for dst, src in self.input_edges.items():
            if src not in self.nodes or dst not in self.nodes:
                continue
            adjacency[src].append(dst)
            indegree[dst] += 1

        q = deque([node_id for node_id, deg in indegree.items() if deg == 0])
        ordered: list[str] = []

        while q:
            node_id = q.popleft()
            ordered.append(node_id)
            for neighbor in adjacency[node_id]:
                indegree[neighbor] -= 1
                if indegree[neighbor] == 0:
                    q.append(neighbor)

        if len(ordered) != len(self.nodes):
            raise GraphError("Graph contains a cycle or disconnected invalid edge state.")

        return ordered
