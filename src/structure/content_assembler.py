
# content_assembler.py

import logging

from src.models.document import PageRecord
from src.models.section import StructuralMarker, SectionNode

logger = logging.getLogger(__name__)


class SectionContentAssembler:
    """
    Assembles text content for regulatory hierarchy nodes.

    direct_content:
        Text belonging directly to the node, excluding child sections.

    content:
        Complete text belonging to the node, including all descendants.

    Structural markers use one-based line numbering.
    """

    def assemble(
        self,
        page_records: list[PageRecord],
        markers: list[StructuralMarker],
        document_trees: list[SectionNode]
    ) -> list[SectionNode]:

        # Group pages and markers by document.
        pages_by_document = {}
        markers_by_document = {}

        for page in page_records:
            pages_by_document.setdefault(page.document_id, []).append(page)

        for marker in markers:
            markers_by_document.setdefault(marker.document_id, []).append(marker)

        # Assemble each document independently.
        for root in document_trees:
            document_id = root.document_id

            pages = sorted(
                pages_by_document.get(document_id, []),
                key=lambda page: page.page_number or 0
            )

            doc_markers = sorted(
                markers_by_document.get(document_id, []),
                key=lambda marker: (
                    marker.page_number or 0,
                    marker.line_number
                )
            )

            self._assemble_document(root, pages, doc_markers)

        logger.info(
            "Section content assembly completed. Documents: %s",
            len(document_trees)
        )

        return document_trees

    def _assemble_document(
        self,
        root: SectionNode,
        pages: list[PageRecord],
        markers: list[StructuralMarker]
    ) -> None:

        # Map PDF page numbers to their corresponding page records.
        pages_by_number = {
            page.page_number: page
            for page in pages
            if page.page_number is not None
        }

        # Map each hierarchy node to its exact structural marker location.
        node_lookup = {}

        for node in self._walk(root):
            if node.node_type == "DOCUMENT":
                continue

            key = (
                node.node_type,
                node.number,
                node.page_start,
                node.line_start
            )

            node_lookup[key] = node

        # Reset previous assembly results before rebuilding.
        for node in self._walk(root):
            node.direct_content = ""
            node.content = ""
            node.source_pages = []

        # Extract direct content between consecutive structural markers.
        for index, marker in enumerate(markers):

            key = (
                marker.marker_type,
                marker.number,
                marker.page_number,
                marker.line_number
            )

            node = node_lookup.get(key)

            if node is None:
                logger.warning(
                    "No hierarchy node found for marker: %s %s, page %s, line %s",
                    marker.marker_type,
                    marker.number,
                    marker.page_number,
                    marker.line_number
                )
                continue

            next_marker = (
                markers[index + 1]
                if index + 1 < len(markers)
                else None
            )

            extracted_lines, source_pages = self._extract_lines(
                marker=marker,
                next_marker=next_marker,
                pages_by_number=pages_by_number
            )

            node.direct_content = "\n".join(extracted_lines).strip()
            node.source_pages = source_pages

            if source_pages:
                node.page_start = min(source_pages)
                node.page_end = max(source_pages)

        # Build complete content recursively, including descendants.
        self._build_aggregated_content(root)

    @staticmethod
    def _extract_lines(
        marker: StructuralMarker,
        next_marker: StructuralMarker | None,
        pages_by_number: dict
    ) -> tuple[list[str], list[int]]:

        if marker.page_number is None:
            return [], []

        start_page = marker.page_number
        start_line = marker.line_number

        # StructuralMarker line numbers are one-based.
        # Python list indexes are zero-based.
        # Therefore, the first line after heading line L is index L.
        if start_line < 1:
            raise ValueError(
                f"Invalid marker line number: {start_line}"
            )

        extracted_lines = []
        source_pages = []

        for page_number in sorted(pages_by_number):

            if page_number < start_page:
                continue

            if (
                next_marker
                and next_marker.page_number is not None
                and page_number > next_marker.page_number
            ):
                break

            page = pages_by_number[page_number]
            lines = page.raw_text.splitlines()

            # Start after the current structural heading.
            start_index = start_line if page_number == start_page else 0

            # By default, extract through the end of the page.
            end_index = len(lines)

            # Stop immediately before the next structural heading.
            if (
                next_marker
                and page_number == next_marker.page_number
            ):
                end_index = next_marker.line_number - 1

            selected_lines = lines[start_index:end_index]

            if selected_lines:
                extracted_lines.extend(selected_lines)

                # Record the page only when it contributes text.
                if any(line.strip() for line in selected_lines):
                    source_pages.append(page_number)

        return extracted_lines, sorted(set(source_pages))

    def _build_aggregated_content(self, node: SectionNode) -> str:

        # Assemble descendants first.
        child_contents = []

        for child in node.children:
            child_content = self._build_aggregated_content(child)

            if child_content:
                child_contents.append(child_content)

        # Combine this node's direct content with its descendants.
        content_parts = []

        if node.direct_content:
            content_parts.append(node.direct_content)

        content_parts.extend(child_contents)

        node.content = "\n\n".join(content_parts).strip()

        # Include descendant page references.
        all_pages = set(node.source_pages)

        for child in node.children:
            all_pages.update(child.source_pages)

        node.source_pages = sorted(all_pages)

        if node.source_pages:
            node.page_start = min(node.source_pages)
            node.page_end = max(node.source_pages)

        return node.content

    @staticmethod
    def _walk(node: SectionNode):

        yield node

        for child in node.children:
            yield from SectionContentAssembler._walk(child)


# new one above
# old one below

''' 


# content_assembler.py

import logging

from src.models.document import PageRecord
from src.models.section import StructuralMarker, SectionNode

logger = logging.getLogger(__name__)


class SectionContentAssembler:
    """
    Assembles text content for regulatory hierarchy nodes.

    Direct content excludes child sections.
    Aggregated content includes all descendants.
    """

    def assemble(
        self,
        page_records: list[PageRecord],
        markers: list[StructuralMarker],
        document_trees: list[SectionNode]
    ) -> list[SectionNode]:

        # Group pages and markers by document.
        pages_by_document = {}
        markers_by_document = {}

        for page in page_records:
            pages_by_document.setdefault(
                page.document_id, []
            ).append(page)

        for marker in markers:
            markers_by_document.setdefault(
                marker.document_id, []
            ).append(marker)

        # Assemble each document independently.
        for root in document_trees:

            document_id = root.document_id

            pages = sorted(
                pages_by_document.get(document_id, []),
                key=lambda page: page.page_number or 0
            )

            doc_markers = sorted(
                markers_by_document.get(document_id, []),
                key=lambda marker: (
                    marker.page_number or 0,
                    marker.line_number
                )
            )

            self._assemble_document(root, pages, doc_markers)

        logger.info(
            "Section content assembly completed. Documents: %s",
            len(document_trees)
        )

        return document_trees

    def _assemble_document(
        self,
        root: SectionNode,
        pages: list[PageRecord],
        markers: list[StructuralMarker]
    ) -> None:

        # Create a lookup using each marker's exact source location.
        node_lookup = {}

        for node in self._walk(root):
            if node.node_type == "DOCUMENT":
                continue

            key = (
                node.node_type,
                node.number,
                node.page_start,
                node.line_start
            )

            node_lookup[key] = node

        # Map markers to their corresponding hierarchy nodes.
        for marker in markers:

            key = (
                marker.marker_type,
                marker.number,
                marker.page_number,
                marker.line_number
            )

            node = node_lookup.get(key)

            if node is None:
                logger.warning(
                    "No hierarchy node found for marker: %s %s, page %s",
                    marker.marker_type,
                    marker.number,
                    marker.page_number
                )
                continue

        # Build a page lookup.
        pages_by_number = {
            page.page_number: page
            for page in pages
            if page.page_number is not None
        }

        # Extract direct content between consecutive markers.
        for index, marker in enumerate(markers):

            key = (
                marker.marker_type,
                marker.number,
                marker.page_number,
                marker.line_number
            )

            node = node_lookup.get(key)

            if node is None or marker.page_number not in pages_by_number:
                continue

            # Find the next structural marker in document order.
            next_marker = (
                markers[index + 1]
                if index + 1 < len(markers)
                else None
            )

            extracted_lines, source_pages = self._extract_lines(
                marker=marker,
                next_marker=next_marker,
                pages_by_number=pages_by_number
            )

            node.direct_content = "\n".join(extracted_lines).strip()
            node.source_pages = source_pages

            if source_pages:
                node.page_start = min(source_pages)
                node.page_end = max(source_pages)

        # Build complete content recursively, including descendants.
        self._build_aggregated_content(root)

    @staticmethod
    def _extract_lines(
        marker: StructuralMarker,
        next_marker: StructuralMarker | None,
        pages_by_number: dict
    ) -> tuple[list[str], list[int]]:

        start_page = marker.page_number
        start_line = marker.line_number

        if start_page is None:
            return [], []

        extracted_lines = []
        source_pages = []

        for page_number in sorted(pages_by_number):

            if page_number < start_page:
                continue

            if next_marker and next_marker.page_number is not None:
                if page_number > next_marker.page_number:
                    break

            page = pages_by_number[page_number]
            lines = page.raw_text.splitlines()

            if page_number == start_page:
                line_index = start_line
            else:
                line_index = 0

            end_index = len(lines)

            if next_marker and page_number == next_marker.page_number:
                end_index = next_marker.line_number

            # Start after the heading itself.
            selected_lines = lines[line_index + 1:end_index]

            if selected_lines:
                extracted_lines.extend(selected_lines)
                source_pages.append(page_number)

        return extracted_lines, source_pages

    def _build_aggregated_content(self, node: SectionNode) -> str:

        # Assemble children first.
        child_contents = []

        for child in node.children:
            child_content = self._build_aggregated_content(child)

            if child_content:
                child_contents.append(child_content)

        # Combine direct content with descendant content.
        content_parts = []

        if node.direct_content:
            content_parts.append(node.direct_content)

        content_parts.extend(child_contents)

        node.content = "\n\n".join(content_parts).strip()

        # Include descendant page references.
        all_pages = set(node.source_pages)

        for child in node.children:
            all_pages.update(child.source_pages)

        node.source_pages = sorted(all_pages)

        if node.source_pages:
            node.page_start = min(node.source_pages)
            node.page_end = max(node.source_pages)

        return node.content

    @staticmethod
    def _walk(node: SectionNode):

        yield node

        for child in node.children:
            yield from SectionContentAssembler._walk(child)

            '''