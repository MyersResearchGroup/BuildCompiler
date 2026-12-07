"""Walk a design in recorded feature order without recursive calls."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Literal

from ..catalog import target_key
from ..design import DesignComponent, Feature

Resolution = Literal["resolved", "missing_reference", "unresolved", "cycle"]


class WalkNode:
    """One position in a design, identified by the feature path from the root."""

    def __init__(
        self,
        node: DesignComponent | None,
        *,
        parent: WalkNode | None = None,
        feature: Feature | None = None,
        resolve: Callable[[str], DesignComponent | None] | None = None,
    ) -> None:
        self.node = node
        self.parent = parent
        self.feature = feature
        self.resolve = resolve

    @property
    def definition(self) -> DesignComponent | None:
        ancestor = self.cyclic_ancestor()
        return ancestor.node if ancestor is not None else self.node

    @property
    def definition_uri(self) -> str | None:
        if self.feature is not None:
            key = target_key(self.feature, {})
            if isinstance(key, str):
                return key
        return self.node.identity if self.node is not None else None

    def cyclic_ancestor(self) -> WalkNode | None:
        uri = self.definition_uri
        ancestor = self.parent
        while ancestor is not None:
            if ancestor.node is not None and (
                ancestor.node is self.node
                or (uri is not None and ancestor.node.identity == uri)
            ):
                return ancestor
            ancestor = ancestor.parent
        return None

    @property
    def resolution(self) -> Resolution:
        if self.cyclic_ancestor() is not None:
            return "cycle"
        if self.node is not None:
            return "resolved"
        if self.definition_uri is None:
            return "missing_reference"
        return "unresolved"

    @property
    def path(self) -> tuple[str, ...]:
        features: list[str] = []
        node: WalkNode | None = self
        while node is not None:
            if node.feature is not None and node.feature.identity is not None:
                features.append(node.feature.identity)
            node = node.parent
        return tuple(reversed(features))

    @property
    def depth(self) -> int:
        return len(self.path)

    @property
    def child_order(self) -> str | None:
        if self.resolution != "resolved" or self.node is None:
            return None
        return self.node.order.value

    def children(self) -> tuple[WalkNode, ...]:
        """Direct child features in recorded order. A cycle has no children."""
        if self.resolution == "cycle" or self.node is None:
            return ()
        children: list[WalkNode] = []
        for feature in self.node.features:
            child = feature.part
            if child is None and feature.ref is not None and self.resolve is not None:
                child = self.resolve(feature.ref)
            children.append(
                WalkNode(child, parent=self, feature=feature, resolve=self.resolve)
            )
        return tuple(children)

    def walk(self) -> Iterator[WalkNode]:
        """Yield this node and its descendants in preorder."""
        pending: list[WalkNode] = [self]
        while pending:
            node = pending.pop()
            yield node
            pending.extend(reversed(node.children()))
