
# test_dense_retrieval.py

import logging

from config.paths import DENSE_DIR
from config.logging import setup_logging

from src.embeddings.embedding_generator import EmbeddingGenerator
from src.indexing.chroma_index import ChromaIndex
from src.retrieval.dense_retriever import DenseRetriever

setup_logging()
logger = logging.getLogger(__name__)


def main():

    # Load the embedding model.
    embedder = EmbeddingGenerator(
        model_name="BAAI/bge-small-en-v1.5",
        device="cpu",
        batch_size=8
    )

    # Reopen the existing persistent ChromaDB collection.
    dense_index = ChromaIndex(
        persist_directory=DENSE_DIR,
        collection_name="reg_rag_chunks"
    )

    # Initialise dense retrieval.
    retriever = DenseRetriever(
        embedding_generator=embedder,
        dense_index=dense_index,
        top_k=5
    )

    # Test question.
    query = "What are the responsibilities of the Board regarding credit risk management?"

    results = retriever.search(query)

    print("\nDENSE RETRIEVAL RESULTS")
    print("=" * 80)
    print(f"Query: {query}")
    print(f"Results returned: {len(results)}")

    for hit in results:

        print("\n" + "-" * 80)
        print(f"Rank: {hit.rank}")
        print(f"Chunk ID: {hit.chunk_id}")
        print(f"Similarity: {hit.score:.4f}")
        print(f"Document: {hit.metadata.get('source_filename')}")
        print(f"Article: {hit.metadata.get('article_number')}")
        print(f"Clause: {hit.metadata.get('clause_number')}")
        print(f"Pages: {hit.metadata.get('source_pages')}")
        print("\nContent:")
        print(hit.content[:1000])


if __name__ == "__main__":
    main()