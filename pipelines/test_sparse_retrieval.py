
# test_sparse_retrieval.py

import logging

from config.paths import SPARSE_DIR
from config.logging import setup_logging

from src.indexing.bm25_index import BM25Index
from src.retrieval.sparse_retriever import SparseRetriever

setup_logging()
logger = logging.getLogger(__name__)


def main():

    # Load the existing persistent BM25 index.
    sparse_index = BM25Index(persist_directory=SPARSE_DIR)
    sparse_index.load()

    # Initialise sparse retrieval.
    retriever = SparseRetriever(
        sparse_index=sparse_index,
        top_k=5,
    )

    # Use the same question as the dense retrieval test.
    query = "What are the responsibilities of the Board regarding credit risk management?"

    results = retriever.search(query)

    print("\nSPARSE RETRIEVAL RESULTS")
    print("=" * 80)
    print(f"Query: {query}")
    print(f"Results returned: {len(results)}")

    for hit in results:

        print("\n" + "-" * 80)
        print(f"Rank: {hit.rank}")
        print(f"Chunk ID: {hit.chunk_id}")
        print(f"BM25 Score: {hit.score:.4f}")
        print(f"Document: {hit.metadata.get('source_filename')}")
        print(f"Article: {hit.metadata.get('article_number')}")
        print(f"Clause: {hit.metadata.get('clause_number')}")
        print(f"Pages: {hit.metadata.get('source_pages')}")
        print("\nContent:")
        print(hit.content[:1000])


if __name__ == "__main__":
    main()