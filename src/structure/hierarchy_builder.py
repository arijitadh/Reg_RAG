
# hierarchy_builder.py

import logging
from collections import defaultdict

from src.models.section import StructuralMarker, SectionNode

logger = logging.getLogger(__name__)


class SectionHierarchyBuilder:
    """
    Converts detected structural markers into a hierarchical tree.

    Main rules:
    1. Each document gets its own root node.
    2. Articles are children of the document.
    3. Numbered clauses are assigned to their closest numbered parent.
    4. Nested clauses retain their numbering hierarchy.
    5. Source page and line references are preserved.
    """

    def build(self, markers: list[StructuralMarker]) -> list[SectionNode]:

        # Separate markers by document to prevent cross-document relationships.
        document_markers = defaultdict(list)

        for marker in markers:
            document_markers[marker.document_id].append(marker)

        document_trees = []

        for document_id, doc_markers in document_markers.items():

            # Preserve original document order.
            doc_markers.sort(
                key=lambda marker: (
                    marker.page_number or 0,
                    marker.line_number
                )
            )

            document_root = SectionNode(
                node_id=f"{document_id}_ROOT",
                document_id=document_id,
                node_type="DOCUMENT",
                title=document_id
            )

            nodes_by_number = {}
            current_article = None

            for marker in doc_markers:

                node = self._create_node(marker)

                if marker.marker_type == "ARTICLE":

                    document_root.children.append(node)
                    current_article = node

                    if marker.number:
                        nodes_by_number[marker.number] = node

                    continue

                parent = self._find_parent(
                    marker=marker,
                    nodes_by_number=nodes_by_number,
                    current_article=current_article
                )

                node.parent_id = parent.node_id
                node.parent_path = parent.parent_path + [
                    parent.number or parent.node_type
                ]

                parent.children.append(node)

                if marker.number:
                    nodes_by_number[marker.number] = node

            document_trees.append(document_root)

        logger.info(
            "Hierarchy construction completed. Documents: %s",
            len(document_trees)
        )

        return document_trees

    @staticmethod
    def _create_node(marker: StructuralMarker) -> SectionNode:

        # Page and line numbers make node IDs unique, even when a heading
        # is detected more than once or the same number appears elsewhere.
        location = (
            f"P{marker.page_number or 0}_L{marker.line_number}"
        )

        node_id = (
            f"{marker.document_id}_"
            f"{marker.marker_type}_"
            f"{marker.number or 'UNNUMBERED'}_"
            f"{location}"
        )

        return SectionNode(
            node_id=node_id,
            document_id=marker.document_id,
            node_type=marker.marker_type,
            number=marker.number,
            title=marker.title,
            page_start=marker.page_number,
            page_end=marker.page_number,
            line_start=marker.line_number,
            line_end=marker.line_number,
            source_pages=[marker.page_number] if marker.page_number else []
        )

    @staticmethod
    def _find_parent(
        marker: StructuralMarker,
        nodes_by_number: dict,
        current_article: SectionNode | None
    ) -> SectionNode:

        number = marker.number

        # For numbered clauses, search for the closest existing parent.
        if number and "." in number:

            parts = number.split(".")

            # Example: 2.3.1 searches for 2.3, then 2.
            for i in range(len(parts) - 1, 0, -1):

                parent_number = ".".join(parts[:i])

                if parent_number in nodes_by_number:
                    return nodes_by_number[parent_number]

            if current_article:
                return current_article

        if current_article:
            return current_article

        raise ValueError(
            f"Cannot determine parent for marker: "
            f"{marker.marker_type} {marker.number}"
        )

# new one above with line_start, line_end, direct_content, and source_pages fields added to SectionNode class.
# old one below without those fields.

'''

# hierarchy_builder.py

import logging
from collections import defaultdict

from src.models.section import StructuralMarker, SectionNode

logger = logging.getLogger(__name__)


class SectionHierarchyBuilder:
    """
    Converts detected structural markers into a hierarchical tree.

    Main rules:
    1. Each document gets its own root node.
    2. Articles are children of the document.
    3. Numbered clauses are assigned to their closest numbered parent.
    4. Nested clauses retain their numbering hierarchy.
    5. Source page numbers are preserved.
    """

    def build(self, markers: list[StructuralMarker]) -> list[SectionNode]:

        # Separate markers by document to prevent cross-document relationships.
        document_markers = defaultdict(list)

        for marker in markers:
            document_markers[marker.document_id].append(marker)

        document_trees = []

        for document_id, doc_markers in document_markers.items():

            # Preserve original document order.
            doc_markers.sort(
                key=lambda marker: (
                    marker.page_number or 0,
                    marker.line_number
                )
            )

            document_root = SectionNode(
                node_id=f"{document_id}_ROOT",
                document_id=document_id,
                node_type="DOCUMENT",
                title=document_id
            )

            # Stores nodes by their structural number.
            nodes_by_number = {}

            # Stores the most recently created article.
            current_article = None

            for marker in doc_markers:

                node = self._create_node(marker)

                if marker.marker_type == "ARTICLE":

                    document_root.children.append(node)
                    current_article = node

                    if marker.number:
                        nodes_by_number[marker.number] = node

                    continue

                parent = self._find_parent(
                    marker=marker,
                    nodes_by_number=nodes_by_number,
                    current_article=current_article
                )

                node.parent_id = parent.node_id
                node.parent_path = parent.parent_path + [
                    parent.number or parent.node_type
                ]

                parent.children.append(node)

                # Register numbered nodes for subsequent children.
                if marker.number:
                    nodes_by_number[marker.number] = node

            document_trees.append(document_root)

        logger.info(
            "Hierarchy construction completed. Documents: %s",
            len(document_trees)
        )

        return document_trees

    @staticmethod
    def _create_node(marker: StructuralMarker) -> SectionNode:

        node_id = (
            f"{marker.document_id}_"
            f"{marker.marker_type}_"
            f"{marker.number or marker.line_number}"
        )

        return SectionNode(
            node_id=node_id,
            document_id=marker.document_id,
            node_type=marker.marker_type,
            number=marker.number,
            title=marker.title,
            page_start=marker.page_number,
            page_end=marker.page_number
        )

    @staticmethod
    def _find_parent(
        marker: StructuralMarker,
        nodes_by_number: dict,
        current_article: SectionNode | None
    ) -> SectionNode:

        number = marker.number

        # For numbered clauses, search for the closest existing parent.
        if number and "." in number:

            parts = number.split(".")

            # Example: 2.3.1 searches for 2.3, then 2.
            for i in range(len(parts) - 1, 0, -1):

                parent_number = ".".join(parts[:i])

                if parent_number in nodes_by_number:
                    return nodes_by_number[parent_number]

            # If no nested parent exists, attach to the current article.
            if current_article:
                return current_article

        # Non-numbered structural markers or unmatched clauses.
        if current_article:
            return current_article

        # Fallback: document root is assigned by build().
        raise ValueError(
            f"Cannot determine parent for marker: "
            f"{marker.marker_type} {marker.number}"
        )


        '''