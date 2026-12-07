"""Walk a design in recorded feature order without recursive calls."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Literal

from ..design import DesignComponent, Feature, features_of

Resolution = Literal["resolved", "missing_reference", "unresolved", "cycle"]


class WalkNode:
    """One position in a design, identified by the feature path from the root."""

    def __init__(
        self,
        node: DesignComponent | None,
        *,
        parent: WalkNode | None = None,
        feature: Feature | None = None,
    ) -> None:
        self.node = node
        self.parent = parent
        self.feature = feature

    @property
    def definition(self) -> DesignComponent | None:
        if self.resolution == "cycle":
            ref = self.feature.ref if self.feature is not None else None
            ancestor: WalkNode | None = self.parent
            while ancestor is not None:
                if ancestor.node is not None and ancestor.node.identity == ref:
                    return ancestor.node
                ancestor = ancestor.parent
            return None
        if self.resolution != "resolved":
            return None
        return self.node

    @property
    def definition_uri(self) -> str | None:
        if self.resolution == "missing_reference":
            return None
        if self.resolution == "cycle":
            return self.feature.ref if self.feature is not None else None
        if self.resolution == "unresolved":
            return self.feature.ref if self.feature is not None else None
        if self.node is None:
            return None
        return self.node.identity

    @property
    def resolution(self) -> Resolution:
        if self.feature is None:
            return "resolved" if self.node is not None else "missing_reference"
        identity = self.node.identity if self.node is not None else self.feature.ref
        if identity is not None:
            ancestor = self.parent
            while ancestor is not None:
                if ancestor.node is not None and ancestor.node.identity == identity:
                    return "cycle"
                ancestor = ancestor.parent
        if self.node is not None:
            return "resolved"
        if self.feature.ref is None:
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
        return tuple(
            WalkNode(feature.part, parent=self, feature=feature)
            for feature in features_of(self.node)
        )

    def walk(self) -> Iterator[WalkNode]:
        """Yield this node and its descendants in preorder."""
        pending: list[WalkNode] = [self]
        while pending:
            node = pending.pop()
            yield node
            pending.extend(reversed(node.children()))
