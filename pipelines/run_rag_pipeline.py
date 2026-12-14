
# run_rag_pipeline.py

import logging

from config.logging import setup_logging
from config.settings import settings
from config.paths import DENSE_DIR, SPARSE_DIR

# Embedding and indexing
from src.embeddings.embedding_generator import EmbeddingGenerator
from src.indexing.chroma_index import ChromaIndex
from src.indexing.bm25_index import BM25Index

# Retrieval and reranking
from src.retrieval.dense_retriever import DenseRetriever
from src.retrieval.sparse_retriever import SparseRetriever
from src.retrieval.hybrid_retriever import HybridRetriever
from src.retrieval.reranker import CrossEncoderReranker

# Context assembly and generation
from src.generation.evidence_selector import EvidenceSelector
from src.generation.context_formatter import ContextFormatter
from src.generation.context_assembler import ContextAssembler
from src.generation.ollama_client import OllamaClient
from src.generation.response_generator import ResponseGenerator
from src.generation.citation_builder import CitationBuilder

# Application orchestration
from src.application.rag_pipeline import RAGPipeline


setup_logging()
logger = logging.getLogger(__name__)


def initialise_pipeline() -> RAGPipeline:
    """Initialise all RAG components once and construct the pipeline."""

    logger.info("Initialising Reg_RAG application.")

    # Step 1: Load the embedding model.
    embedder = EmbeddingGenerator(
        model_name=settings.models.embedding_model,
        device=settings.models.embedding_device,
        batch_size=8,
    )

    # Step 2: Connect to the existing dense index.
    dense_index = ChromaIndex(
        persist_directory=DENSE_DIR,
        collection_name="reg_rag_chunks",
    )

    # Step 3: Load the existing sparse index.
    sparse_index = BM25Index(persist_directory=SPARSE_DIR)
    sparse_index.load()

    # Step 4: Initialise dense and sparse retrievers.
    dense_retriever = DenseRetriever(
        embedding_generator=embedder,
        dense_index=dense_index,
        top_k=settings.retrieval.dense_top_k,
    )

    sparse_retriever = SparseRetriever(
        sparse_index=sparse_index,
        top_k=settings.retrieval.sparse_top_k,
    )

    # Step 5: Initialise hybrid retrieval.
    hybrid_retriever = HybridRetriever(
        dense_retriever=dense_retriever,
        sparse_retriever=sparse_retriever,
        dense_top_k=settings.retrieval.dense_top_k,
        sparse_top_k=settings.retrieval.sparse_top_k,
        rrf_k=settings.retrieval.rrf_k,
        final_top_k=settings.retrieval.fused_top_k,
    )

    # Step 6: Initialise the cross-encoder reranker.
    reranker = CrossEncoderReranker(
        model_name=settings.models.reranker_model,
        device=settings.models.reranker_device,
        batch_size=8,
    )

    # Step 7: Initialise evidence selection and context formatting.
    evidence_selector = EvidenceSelector(
        max_evidence=settings.retrieval.final_top_k
    )

    context_formatter = ContextFormatter()

    context_assembler = ContextAssembler(
        evidence_selector=evidence_selector,
        context_formatter=context_formatter,
    )

    # Step 8: Initialise the local Ollama client.
    ollama_client = OllamaClient(
        model_name=settings.models.ollama_model,
        base_url=settings.models.ollama_base_url,
        temperature=settings.generation.temperature,
        num_ctx=settings.generation.num_ctx,
        num_predict=settings.generation.num_predict,
    )

    # Check Ollama availability before accepting queries.
    if not ollama_client.health_check():
        raise RuntimeError(
            "Ollama is unavailable. Start Ollama and restart Reg_RAG."
        )

    logger.info("Ollama service health check passed.")

    # Step 9: Initialise response generation and citation building.
    response_generator = ResponseGenerator(
        ollama_client=ollama_client
    )

    citation_builder = CitationBuilder()

    # Step 10: Construct the complete RAG pipeline.
    pipeline = RAGPipeline(
        hybrid_retriever=hybrid_retriever,
        reranker=reranker,
        context_assembler=context_assembler,
        response_generator=response_generator,
        citation_builder=citation_builder,
        rerank_top_k=settings.retrieval.rerank_top_k,
    )

    logger.info("Reg_RAG initialisation completed successfully.")

    return pipeline


def display_result(result: dict) -> None:
    """Display the generated answer, citations and execution metrics."""

    print("\n" + "=" * 90)
    print("REG_RAG RESPONSE")
    print("=" * 90)

    print(f"\nQuestion: {result['query']}")

    print("\nANSWER")
    print("-" * 90)
    print(result["answer"])

    print(f"\nStatus: {result['status']}")
    print(f"Model: {result['model']}")

    # Display resolved regulatory citations.
    print("\nREGULATORY SOURCES")
    print("-" * 90)

    if result["citations"]:

        for index, citation in enumerate(result["citations"], start=1):

            print(f"\n[{index}] {citation['source_filename']}")
            print(f"    Evidence ID: {citation['evidence_id']}")
            print(f"    Chunk ID: {citation['chunk_id']}")
            print(f"    Article: {citation['article_number']}")
            print(f"    Clause: {citation['clause_number']}")
            print(f"    Pages: {citation['source_pages']}")

    else:
        print("No resolved citations available.")

    # Display citation validation warnings.
    if result["unknown_evidence_ids"]:
        print("\nWARNING: Unknown evidence identifiers:")
        print(result["unknown_evidence_ids"])

    if result["uncited_evidence_ids"]:
        print("\nEvidence not cited in the answer:")
        print(result["uncited_evidence_ids"])

    if result["warnings"]:
        print("\nWarnings:")
        for warning in result["warnings"]:
            print(f"- {warning}")

    # Display retrieval statistics.
    print("\nRETRIEVAL STATISTICS")
    print("-" * 90)
    print(f"Retrieved candidates: {result['retrieved_count']}")
    print(f"Reranked candidates: {result['reranked_count']}")
    print(f"Selected evidence: {result['evidence_count']}")

    # Display generation metrics.
    print("\nGENERATION METRICS")
    print("-" * 90)
    print(f"Prompt tokens: {result['generation_metrics']['prompt_tokens']}")
    print(f"Completion tokens: {result['generation_metrics']['completion_tokens']}")

    # Display stage-level execution timings.
    print("\nEXECUTION TIMINGS")
    print("-" * 90)

    for stage, duration in result["timings"].items():
        print(f"{stage:<25}: {duration:>10.2f} ms")

    print("\n" + "=" * 90)


def main():

    try:
        # Initialise all models, indexes and components once.
        pipeline = initialise_pipeline()

        print("\n" + "=" * 90)
        print("REG_RAG | LOCAL REGULATORY KNOWLEDGE ASSISTANT")
        print("=" * 90)

        print(f"Generator: {settings.models.ollama_model}")
        print(f"Embedding: {settings.models.embedding_model}")
        print(f"Reranker: {settings.models.reranker_model}")

        print("\nCommands:")
        print("  /use-doc <document_id>  Filter retrieval to one document")
        print("  /all-documents          Remove document filter")
        print("  /exit                   Exit application")

        active_document_id = None

        # Interactive query loop.
        while True:

            query = input("\nEnter your question: ").strip()

            if not query:
                continue

            if query.lower() in {"/exit", "exit", "quit"}:
                print("\nClosing Reg_RAG.")
                break

            if query.lower() == "/all-documents":
                active_document_id = None
                print("Document filter removed.")
                continue

            if query.lower().startswith("/use-doc "):
                active_document_id = query[len("/use-doc "):].strip()

                if not active_document_id:
                    print("Please provide a valid document ID.")
                    continue

                print(f"Active document filter: {active_document_id}")
                continue

            try:
                result = pipeline.run(
                    query=query,
                    document_id=active_document_id,
                )

                display_result(result)

            except Exception as exc:
                logger.exception("Query execution failed.")
                print(f"\nQuery failed: {exc}")

    except KeyboardInterrupt:
        print("\nReg_RAG interrupted by user.")

    except Exception as exc:
        logger.exception("Reg_RAG initialisation failed.")
        print(f"\nUnable to start Reg_RAG: {exc}")


if __name__ == "__main__":
    main()