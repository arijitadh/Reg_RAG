
# rag_pipeline.py

import logging
from time import perf_counter
from typing import Any, Optional

from src.generation.context_assembler import ContextAssembler
from src.generation.response_generator import ResponseGenerator
from src.generation.citation_builder import CitationBuilder
from src.retrieval.hybrid_retriever import HybridRetriever
from src.retrieval.reranker import CrossEncoderReranker


logger = logging.getLogger(__name__)


class RAGPipeline:
    """Coordinates retrieval, reranking, generation and citation building."""

    def __init__(
        self,
        hybrid_retriever: HybridRetriever,
        reranker: CrossEncoderReranker,
        context_assembler: ContextAssembler,
        response_generator: ResponseGenerator,
        citation_builder: CitationBuilder,
        rerank_top_k: int = 5
    ):
        self.hybrid_retriever = hybrid_retriever
        self.reranker = reranker
        self.context_assembler = context_assembler
        self.response_generator = response_generator
        self.citation_builder = citation_builder
        self.rerank_top_k = rerank_top_k

    def run(
        self,
        query: str,
        document_id: Optional[str] = None
    ) -> dict[str, Any]:
        """Execute the complete RAG workflow for one user query."""

        if not query or not query.strip():
            raise ValueError("Query cannot be empty.")

        timings = {}
        total_start = perf_counter()

        logger.info("Starting RAG pipeline.")

        # Step 1: Retrieve candidates using hybrid search.
        start = perf_counter()

        retrieved = self.hybrid_retriever.search(
            query=query,
            document_id=document_id
        )

        timings["retrieval_ms"] = round(
            (perf_counter() - start) * 1000, 2
        )

        logger.info("Hybrid retrieval returned %s candidates.", len(retrieved))

        # Step 2: Rerank retrieved candidates.
        start = perf_counter()

        reranked = self.reranker.rerank(
            query=query,
            candidates=retrieved,
            top_k=self.rerank_top_k
        )

        timings["reranking_ms"] = round(
            (perf_counter() - start) * 1000, 2
        )

        logger.info("Reranking returned %s candidates.", len(reranked))

        # Step 3: Assemble evidence and format the context.
        start = perf_counter()

        context = self.context_assembler.assemble(
            query=query,
            candidates=reranked
        )

        timings["context_assembly_ms"] = round(
            (perf_counter() - start) * 1000, 2
        )

        # Step 4: Generate an answer using the local LLM.
        start = perf_counter()

        generation = self.response_generator.generate(context)

        timings["generation_ms"] = round(
            (perf_counter() - start) * 1000, 2
        )

        answer = generation["answer"]

        # Step 5: Resolve citations against authoritative evidence.
        start = perf_counter()

        citation_result = self.citation_builder.build(
            answer=answer,
            context=context
        )

        timings["citation_ms"] = round(
            (perf_counter() - start) * 1000, 2
        )

        timings["total_ms"] = round(
            (perf_counter() - total_start) * 1000, 2
        )

        logger.info(
            "RAG pipeline completed in %.2f ms.",
            timings["total_ms"]
        )

        # Step 6: Return the consolidated application response.
        return {
            "query": query,
            "answer": answer,
            "status": generation["status"],
            "citations": citation_result["citations"],

            # Return the exact evidence selected for LLM context.
            "supporting_evidence": [
                item.model_dump()
                for item in context.evidence
            ],

            "unknown_evidence_ids": citation_result["unknown_evidence_ids"],
            "uncited_evidence_ids": citation_result["uncited_evidence_ids"],
            "warnings": citation_result["warnings"],
            "evidence_count": context.evidence_count,
            "retrieved_count": len(retrieved),
            "reranked_count": len(reranked),
            "model": generation.get("model"),
            "generation_metrics": {
                "prompt_tokens": generation.get("prompt_tokens"),
                "completion_tokens": generation.get("completion_tokens")
            },
            "timings": timings
        }


# new version of rag_pipeline.py above with supporting_evidence included in the returned response.
# old version of rag_pipeline.py below without supporting_evidence in the returned response.

''' 
# rag_pipeline.py

import logging
from time import perf_counter
from typing import Any, Optional

from src.generation.context_assembler import ContextAssembler
from src.generation.response_generator import ResponseGenerator
from src.generation.citation_builder import CitationBuilder
from src.retrieval.hybrid_retriever import HybridRetriever
from src.retrieval.reranker import CrossEncoderReranker


logger = logging.getLogger(__name__)


class RAGPipeline:
    """Coordinates retrieval, reranking, generation and citation building."""

    def __init__(
        self,
        hybrid_retriever: HybridRetriever,
        reranker: CrossEncoderReranker,
        context_assembler: ContextAssembler,
        response_generator: ResponseGenerator,
        citation_builder: CitationBuilder,
        rerank_top_k: int = 5
    ):
        self.hybrid_retriever = hybrid_retriever
        self.reranker = reranker
        self.context_assembler = context_assembler
        self.response_generator = response_generator
        self.citation_builder = citation_builder
        self.rerank_top_k = rerank_top_k

    def run(
        self,
        query: str,
        document_id: Optional[str] = None
    ) -> dict[str, Any]:
        """Execute the complete RAG workflow for one user query."""

        if not query or not query.strip():
            raise ValueError("Query cannot be empty.")

        timings = {}
        total_start = perf_counter()

        logger.info("Starting RAG pipeline.")

        # Step 1: Retrieve candidates using hybrid search.
        start = perf_counter()

        retrieved = self.hybrid_retriever.search(
            query=query,
            document_id=document_id
        )

        timings["retrieval_ms"] = round(
            (perf_counter() - start) * 1000, 2
        )

        logger.info("Hybrid retrieval returned %s candidates.", len(retrieved))

        # Step 2: Rerank retrieved candidates.
        start = perf_counter()

        reranked = self.reranker.rerank(
            query=query,
            candidates=retrieved,
            top_k=self.rerank_top_k
        )

        timings["reranking_ms"] = round(
            (perf_counter() - start) * 1000, 2
        )

        logger.info("Reranking returned %s candidates.", len(reranked))

        # Step 3: Assemble evidence and format the context.
        start = perf_counter()

        context = self.context_assembler.assemble(
            query=query,
            candidates=reranked
        )

        timings["context_assembly_ms"] = round(
            (perf_counter() - start) * 1000, 2
        )

        # Step 4: Generate an answer using the local LLM.
        start = perf_counter()

        generation = self.response_generator.generate(context)

        timings["generation_ms"] = round(
            (perf_counter() - start) * 1000, 2
        )

        answer = generation["answer"]

        # Step 5: Resolve citations against authoritative evidence.
        start = perf_counter()

        citation_result = self.citation_builder.build(
            answer=answer,
            context=context
        )

        timings["citation_ms"] = round(
            (perf_counter() - start) * 1000, 2
        )

        timings["total_ms"] = round(
            (perf_counter() - total_start) * 1000, 2
        )

        logger.info(
            "RAG pipeline completed in %.2f ms.",
            timings["total_ms"]
        )

        # Step 6: Return the consolidated application response.
        return {
            "query": query,
            "answer": answer,
            "status": generation["status"],
            "citations": citation_result["citations"],
            "unknown_evidence_ids": citation_result["unknown_evidence_ids"],
            "uncited_evidence_ids": citation_result["uncited_evidence_ids"],
            "warnings": citation_result["warnings"],
            "evidence_count": context.evidence_count,
            "retrieved_count": len(retrieved),
            "reranked_count": len(reranked),
            "model": generation.get("model"),
            "generation_metrics": {
                "prompt_tokens": generation.get("prompt_tokens"),
                "completion_tokens": generation.get("completion_tokens")
            },
            "timings": timings
        }
    '''