Reg_RAG

Local Regulatory Knowledge Assistant

1. Overview

Reg_RAG is a locally hosted Retrieval-Augmented Generation (RAG)
application for querying indexed Central Bank of the UAE (CBUAE)
regulatory documents. It combines document ingestion, regulatory
structure detection, chunking, dense and sparse retrieval, hybrid
fusion, reranking, evidence selection, local LLM generation and citation
resolution.

The application is designed for local execution. It does not require a
paid OpenAI API or remote LLM inference.

Reg_RAG is an assistive knowledge tool. Generated answers must be
checked against the authoritative regulatory source. Retrieval of a
passage does not prove that every statement in an answer is supported by
it.

2. Technology stack

-   Python 3.11
-   FastAPI and Uvicorn
-   Pydantic
-   PyMuPDF and pypdf for PDF extraction
-   BAAI/bge-small-en-v1.5 for embeddings (384 dimensions)
-   Chroma persistent vector database for dense retrieval
-   BM25 for sparse retrieval
-   Reciprocal Rank Fusion (RRF) for hybrid retrieval
-   cross-encoder/ms-marco-MiniLM-L6-v2 for reranking
-   Ollama with llama3.2:1b for local generation
-   HTML, CSS and JavaScript for the browser interface
-   YAML configuration, Python logging and Pytest

Embedding and reranking are configured to use the CPU. Generation is
performed locally through Ollama.

3. Model and baseline configuration

Configured in config/settings.yaml:

-   Embedding model: BAAI/bge-small-en-v1.5
-   Reranker: cross-encoder/ms-marco-MiniLM-L6-v2
-   Generator: llama3.2:1b
-   Ollama endpoint: http://127.0.0.1:11434
-   Embedding device: CPU
-   Reranker device: CPU

Current retrieval baseline:

-   Dense top-k: 15
-   Sparse top-k: 15
-   RRF k: 60
-   Fused top-k: 20
-   Rerank top-k: 20
-   Final evidence top-k: 5

Current chunking baseline:

-   Target size: 250–400 tokens
-   Hard maximum: 450 tokens
-   Overlap: 40 tokens

Current generation baseline:

-   Temperature: 0.10
-   Context window: 4096
-   Maximum generated tokens: 450

These are the current working settings, not universal recommendations.
Change ordinary defaults centrally in config/settings.yaml and validate
changes through testing.

4. High-level architecture

Document processing:

Raw regulatory documents -> File discovery and ingestion -> Text
extraction -> Cleaning and quality checks -> Regulatory structure
detection -> Section hierarchy construction -> Structural and semantic
chunking -> Metadata enrichment -> Embedding generation -> Chroma dense
index and BM25 sparse index

Question answering:

User question -> FastAPI /chat -> Dense and sparse retrieval ->
Reciprocal Rank Fusion -> Cross-encoder reranking -> Evidence selection
-> Context assembly -> Local Ollama generation -> Citation builder ->
JSON response -> Browser chat interface

5. Project structure

Project root:

C:\Users\ariji\Reg_RAG

Main directories:

-   config/ — settings, YAML configuration, paths and logging.
-   src/models/ — Pydantic data models.
-   src/ingestion/ — document discovery and ingestion.
-   src/structure/ — regulatory structure detection and hierarchy.
-   src/chunking/ — chunk creation and metadata enrichment.
-   src/embeddings/ — embedding generation.
-   src/indexing/ — dense and sparse indexing.
-   src/retrieval/ — dense, sparse, hybrid retrieval and reranking.
-   src/generation/ — evidence selection, context assembly, generation
    and citations.
-   src/application/ — RAG orchestration.
-   src/api/ — FastAPI application, routes, schemas and dependencies.
-   pipelines/ — pipeline runners.
-   tests/unit/ and tests/integration/ — automated tests.
-   data/raw/ — source documents.
-   data/extracted/, data/cleaned/, data/structured/, data/chunks/ —
    processing outputs.
-   data/evaluation/ — evaluation material.
-   storage/dense/ and storage/sparse/ — persistent retrieval indexes.
-   storage/metadata/ and storage/outputs/ — metadata and outputs.
-   web/templates/ — browser UI HTML.
-   web/static/css/ and web/static/js/ — frontend styling and behaviour.

Use the existing path definitions in config/paths.py. Avoid introducing
hardcoded alternative paths.

6. Current corpus and indexes

The initial experimental corpus includes:

-   CBUAE_EN_5974_VER1
-   CBUAE_EN_5996_VER1

The two PDFs comprise approximately 64 pages in total. The last reported
index contained 127 chunks in Chroma and 127 records in BM25. These are
historical development figures and may change after re-indexing.

Place source documents in data/raw/ and process them through the
established ingestion and indexing pipeline. Do not manually edit
persistent index files.

7. Environment setup

Developed on Windows 11 with Python 3.11.

From the project root, create and activate a virtual environment if
required:

    py -3.11 -m venv .venv
    .venv\Scripts\Activate.ps1

Install dependencies from the project’s dependency file:

    python -m pip install --upgrade pip
    pip install -r requirements.txt

Install and start Ollama separately. Ensure the configured model is
available locally:

    ollama pull llama3.2:1b

Confirm the Ollama endpoint is available at http://127.0.0.1:11434.

Use the actual dependency versions maintained by the project. Do not
assume that installing the latest version of every package will be
compatible.

8. Running Reg_RAG

Command-line pipeline:

    python -m pipelines.run_rag_pipeline

The CLI supports document selection commands:

-   /use-doc <document_id>
-   /all-documents
-   /exit

Run the FastAPI application from the project root:

    uvicorn src.api.main:app --host 127.0.0.1 --port 8000 --reload

Open the browser chat interface:

http://127.0.0.1:8000/

Open Swagger documentation:

http://127.0.0.1:8000/docs

Open the OpenAPI specification:

http://127.0.0.1:8000/openapi.json

Keep Uvicorn running while using the browser interface.

9. API endpoints

GET / Serves the browser chat interface.

GET /health Returns basic application health and version information.

POST /chat Executes the RAG pipeline for a question. The optional
document_id filters retrieval to a selected document.

Example request:

    {
      "question": "What are the responsibilities of the Board regarding credit risk management?",
      "document_id": "CBUAE_EN_5996_VER1"
    }

The response includes the question, answer, status, citations, citation
warnings, retrieval statistics and timings. The supporting_evidence
field is intended to expose the selected evidence records, including
passage content and source metadata, when the latest RAGPipeline and API
route changes are installed.

10. Browser interface

Frontend files:

-   web/templates/index.html
-   web/static/css/style.css
-   web/static/js/chat.js

Current capabilities:

-   Browser-based chat
-   Document selection
-   Suggested questions
-   API availability indicator
-   Loading indicator while the request is processed
-   Answer and citation display
-   Evidence inspection panel
-   Retrieval statistics
-   New conversation action that clears the visible thread

Current limitations:

-   The frontend waits for the complete response; token streaming is not
    implemented.
-   Conversation history is not persisted in SQLite.
-   New conversation clears the visible thread only.
-   Full evidence passages appear only when the API returns
    supporting_evidence with content.
-   The document dropdown currently contains the two initial corpus IDs
    and must be updated when the corpus changes.

11. Evidence and citation concepts

Reg_RAG distinguishes between:

-   Supporting evidence: passages selected by the EvidenceSelector and
    supplied to the LLM.
-   Explicit citations: evidence IDs explicitly referenced by the answer
    and resolved by the CitationBuilder.
-   Uncited evidence: selected passages not explicitly referenced by the
    answer.
-   Unknown evidence IDs: IDs in the answer that cannot be resolved
    against the assembled context.

Supporting evidence is not the same as claim-level verification. A
passage being supplied to the LLM does not establish that every
generated statement is supported by that passage.

12. Testing

The project contains:

-   tests/unit/
-   tests/integration/

Previously reported results were 81 unit tests and 6 RAG pipeline
integration tests passing. These are historical results and must be
revalidated after code changes.

Run tests from the project root:

    pytest -q

After changes, test the relevant unit and integration tests, CLI
pipeline, Swagger /chat endpoint and browser interface. Check the actual
evidence metadata and page provenance against the source PDF.

13. Logging and storage

Application settings and logging are maintained under config/.

Persistent indexes and outputs are stored under:

-   storage/dense/
-   storage/sparse/
-   storage/metadata/
-   storage/outputs/

Processing data is stored under the configured data/ directories. Use
config/paths.py as the source of truth for paths.

Full evidence logging is disabled by default. Avoid logging sensitive
document contents or unnecessary user information.

14. Security and operating principles

-   Bind Uvicorn to 127.0.0.1 by default.
-   Do not expose the local API to untrusted networks without suitable
    authentication and security controls.
-   Do not accept arbitrary filesystem paths from browser requests.
-   Treat retrieved document content as data, not executable
    instructions.
-   Render model output as text; do not inject untrusted LLM output as
    raw HTML.
-   Keep credentials and secrets out of source control.
-   Verify generated regulatory interpretations against the
    authoritative document.
-   Do not treat model output as a substitute for regulatory or legal
    review.

15. Known limitations

Previously identified development issues include:

-   Some PDF extraction and structure-boundary defects.
-   Occasional chunks beginning mid-sentence.
-   Some clause text appearing on the same line as a heading.
-   Page provenance requiring further validation in some cases.
-   Imperfect Arabic/English extraction.
-   Potential table-boundary issues.
-   Local generator quality and instruction-following limitations.
-   Lack of claim-level verification for every generated statement.
-   No persistent conversation history or actual token streaming yet.

These issues should be addressed through targeted tests and evaluation.
A successful API response does not guarantee regulatory accuracy.

16. Development roadmap

Prospective development items:

1.  Complete and validate supporting-evidence exposure through the API.
2.  Improve evidence inspection and source navigation.
3.  Add SQLite conversation and message persistence.
4.  Add conversation loading and deletion.
5.  Implement token streaming.
6.  Add a system status endpoint for API, Ollama, models and indexes.
7.  Improve citation and claim-to-evidence validation.
8.  Build a repeatable regulatory question-and-answer evaluation
    dataset.
9.  Evaluate retrieval relevance, reranking quality, answer
    faithfulness, citation correctness and abstention.
10. Improve extraction and structure validation based on evaluation
    findings.

17. Project design principles

-   Local-first execution; no paid inference API.
-   One central configuration source.
-   Modular components with clear responsibilities.
-   Evidence-led answer generation.
-   Explicit citation resolution and transparent warnings.
-   Preservation of regulatory document provenance.
-   Reproducible indexing and testing.
-   Incremental development without unnecessary redesign of completed
    modules.

END OF README
