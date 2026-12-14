
# test_hybrid_retrieval.py

import logging

from config.paths import DENSE_DIR, SPARSE_DIR
from config.logging import setup_logging

from src.embeddings.embedding_generator import EmbeddingGenerator
from src.indexing.chroma_index import ChromaIndex
from src.indexing.bm25_index import BM25Index

from src.retrieval.dense_retriever import DenseRetriever
from src.retrieval.sparse_retriever import SparseRetriever
from src.retrieval.hybrid_retriever import HybridRetriever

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

    # Step 4: Initialise both retrievers.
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

    # Step 6: Execute the test query.
    query = "What are the responsibilities of the Board regarding credit risk management?"

    results = hybrid_retriever.search(query)

    # Step 7: Display the results.
    print("\nHYBRID RETRIEVAL RESULTS")
    print("=" * 90)
    print(f"Query: {query}")
    print(f"Results returned: {len(results)}")

    for hit in results:

        print("\n" + "-" * 90)
        print(f"Hybrid Rank: {hit.fused_rank}")
        print(f"Chunk ID: {hit.chunk_id}")
        print(f"RRF Score: {hit.score:.6f}")
        print(f"Source: {hit.source}")
        print(f"Dense Rank: {hit.dense_rank}")
        print(f"Sparse Rank: {hit.sparse_rank}")
        print(f"Document: {hit.metadata.get('source_filename')}")
        print(f"Article: {hit.metadata.get('article_number')}")
        print(f"Clause: {hit.metadata.get('clause_number')}")
        print(f"Pages: {hit.metadata.get('source_pages')}")
        print("\nContent:")
        print(hit.content[:1000])


if __name__ == "__main__":
    main()