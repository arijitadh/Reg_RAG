
# test_reranking.py

import logging

from config.paths import DENSE_DIR, SPARSE_DIR
from config.logging import setup_logging

from src.embeddings.embedding_generator import EmbeddingGenerator
from src.indexing.chroma_index import ChromaIndex
from src.indexing.bm25_index import BM25Index

from src.retrieval.dense_retriever import DenseRetriever
from src.retrieval.sparse_retriever import SparseRetriever
from src.retrieval.hybrid_retriever import HybridRetriever
from src.retrieval.reranker import CrossEncoderReranker

setup_logging()
logger = logging.getLogger(__name__)


def main():

    # Step 1: Load the embedding model.
    embedder = EmbeddingGenerator(
        model_name="BAAI/bge-small-en-v1.5",
        device="cpu",
        batch_size=8,
    )

    # Step 2: Load the persistent Dense index.
    dense_index = ChromaIndex(
        persist_directory=DENSE_DIR,
        collection_name="reg_rag_chunks",
    )

    # Step 3: Load the persistent Sparse index.
    sparse_index = BM25Index(persist_directory=SPARSE_DIR)
    sparse_index.load()

    # Step 4: Initialise Dense and Sparse retrievers.
    dense_retriever = DenseRetriever(
        embedding_generator=embedder,
        dense_index=dense_index,
        top_k=15,
    )

    sparse_retriever = SparseRetriever(
        sparse_index=sparse_index,
        top_k=15,
    )

    # Step 5: Initialise hybrid retrieval.
    hybrid_retriever = HybridRetriever(
        dense_retriever=dense_retriever,
        sparse_retriever=sparse_retriever,
        dense_top_k=15,
        sparse_top_k=15,
        rrf_k=60,
        final_top_k=20,
    )

    # Step 6: Initialise the cross-encoder.
    reranker = CrossEncoderReranker(
        model_name="cross-encoder/ms-marco-MiniLM-L6-v2",
        device="cpu",
        batch_size=8,
    )

    # Step 7: Execute the query.
    query = "What are the responsibilities of the Board regarding credit risk management?"

    hybrid_results = hybrid_retriever.search(query)

    # Step 8: Rerank the hybrid candidates.
    final_results = reranker.rerank(
        query=query,
        candidates=hybrid_results,
        top_k=5,
    )

    # Step 9: Display the final results.
    print("\nRERANKED RETRIEVAL RESULTS")
    print("=" * 90)
    print(f"Query: {query}")
    print(f"Hybrid candidates: {len(hybrid_results)}")
    print(f"Final results: {len(final_results)}")

    for hit in final_results:

        print("\n" + "-" * 90)
        print(f"Rerank position: {hit.rerank_rank}")
        print(f"Original RRF position: {hit.fused_rank}")
        print(f"Reranker score: {hit.rerank_score:.4f}")
        print(f"Original RRF score: {hit.score:.6f}")
        print(f"Chunk ID: {hit.chunk_id}")
        print(f"Source: {hit.source}")
        print(f"Dense rank: {hit.dense_rank}")
        print(f"Sparse rank: {hit.sparse_rank}")
        print(f"Document: {hit.metadata.get('source_filename')}")
        print(f"Article: {hit.metadata.get('article_number')}")
        print(f"Clause: {hit.metadata.get('clause_number')}")
        print(f"Pages: {hit.metadata.get('source_pages')}")
        print("\nContent:")
        print(hit.content[:1000])


if __name__ == "__main__":
    main()