"""Walk a design in recorded feature order without recursive calls."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import KW_ONLY, dataclass
from enum import StrEnum

from ..design import DesignComponent, Feature


class WalkState(StrEnum):
    """How a walk reached the definition at one position."""

    RESOLVED = "resolved"
    MISSING_REFERENCE = "missing_reference"
    UNRESOLVED = "unresolved"
    CYCLE = "cycle"


@dataclass(frozen=True, slots=True, eq=False)
class WalkNode:
    """One position in a design, identified by the feature path from the root."""

    node: DesignComponent | None
    _: KW_ONLY
    parent: WalkNode | None = None
    feature: Feature | None = None
    resolve: Callable[[str], DesignComponent | None] | None = None

    @property
    def definition(self) -> DesignComponent | None:
        ancestor = self.cyclic_ancestor()
        return ancestor.node if ancestor is not None else self.node

    @property
    def definition_uri(self) -> str | None:
        if self.feature is not None and self.feature.target is not None:
            return self.feature.target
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
    def resolution(self) -> WalkState:
        if self.cyclic_ancestor() is not None:
            return WalkState.CYCLE
        if self.node is not None:
            return WalkState.RESOLVED
        if self.definition_uri is None:
            return WalkState.MISSING_REFERENCE
        return WalkState.UNRESOLVED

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
        if self.resolution is not WalkState.RESOLVED or self.node is None:
            return None
        return self.node.order.value

    def children(self) -> tuple[WalkNode, ...]:
        """Direct child features in recorded order. A cycle has no children."""
        if self.resolution is WalkState.CYCLE or self.node is None:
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
