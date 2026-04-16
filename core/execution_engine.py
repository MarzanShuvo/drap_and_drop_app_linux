from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, Optional

from core.graph_manager import GraphError, GraphManager
from core.node_base import NodeExecutionError
from nodes.preview_node import PreviewNode


@dataclass
class ExecutionResult:
    outputs: Dict[str, object]
    errors: list[str]


class ExecutionEngine:
    """Runs the graph in topological order and caches node outputs."""

    def __init__(self, graph: GraphManager) -> None:
        self.graph = graph
        self.cache: Dict[str, object] = {}

    def clear_cache(self) -> None:
        self.cache.clear()

    def execute(
        self,
        changed_node_id: Optional[str] = None,
        on_preview: Optional[Callable[[str, object], None]] = None,
        skip_node_types: Optional[set[str]] = None,
    ) -> ExecutionResult:
        errors: list[str] = []

        try:
            ordered = self.graph.topological_order()
        except GraphError as exc:
            return ExecutionResult(outputs=dict(self.cache), errors=[str(exc)])

        affected: set[str]
        if changed_node_id and changed_node_id in self.graph.nodes:
            affected = {changed_node_id}
            affected.update(self.graph.get_downstream_nodes(changed_node_id))
        else:
            affected = set(ordered)

        for node_id in ordered:
            if node_id not in affected and node_id in self.cache:
                continue

            node = self.graph.get_node(node_id)
            if node is None:
                continue

            if skip_node_types and node.type_name in skip_node_types:
                continue

            src_id = self.graph.get_input_source(node_id)
            input_image = self.cache.get(src_id) if src_id else None

            try:
                output = node.execute(input_image)
                self.cache[node_id] = output

                if isinstance(node, PreviewNode) and on_preview:
                    on_preview(node_id, output)
            except NodeExecutionError as exc:
                self.cache[node_id] = None
                errors.append(str(exc))

        return ExecutionResult(outputs=dict(self.cache), errors=errors)
