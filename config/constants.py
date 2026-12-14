
# constants.py


APP_NAME = "Reg_RAG"

SUPPORTED_EXTENSIONS = {
    ".pdf",
    ".txt",
    ".docx",
    ".html",
    ".htm",
    ".xlsx",
}

DOCUMENT_STATUS_ACTIVE = "ACTIVE"
DOCUMENT_STATUS_INACTIVE = "INACTIVE"

EXTRACTION_METHOD_PDF = "pymupdf"
EXTRACTION_METHOD_TEXT = "utf-8"

TRACE_OPERATIONS = [
    "query_normalization",
    "dense_retrieval",
    "sparse_retrieval",
    "rrf_fusion",
    "reranking",
    "evidence_assembly",
    "generation",
    "citation_validation",
]