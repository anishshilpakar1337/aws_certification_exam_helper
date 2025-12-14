import logging
from pathlib import Path
from typing import List, Set

from loaders.pdf_loader import load_pdfs_from_folder
from processing.chunking import chunk_documents
from embeddings.embedding_factory import get_embeddings
from vectorstore.chroma_store import get_chroma_store
from langchain_core.documents import Document

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


def filter_new_documents(vector_store, docs: List[Document]) -> List[Document]:
    """
    Filters out documents that are already in the vector store
    based on 'source_file' metadata.
    """
    existing_sources: Set[str] = set(
        record.get("source_file")
        for record in vector_store._collection.get(include=["metadatas"])["metadatas"]
    )
    new_docs = [d for d in docs if d.metadata.get("source_file") not in existing_sources]
    logger.info(f"Filtered {len(docs) - len(new_docs)} duplicates; {len(new_docs)} new docs to add")
    return new_docs


def ingest_folder_to_vector_store(
    folder_path: str,
    collection_name: str = "aws_certification_docs",
    persist_dir: str = "./chroma_db_t0",
    embedding_provider: str = "huggingface",
    chunk_size: int = 800,
    chunk_overlap: int = 150,
) -> int:
    """
    Full ingestion workflow: load PDFs, chunk, embed, and store in Chroma.
    
    Returns:
        Number of new chunks added to the vector store
    """
    pdf_folder = Path(folder_path)
    if not pdf_folder.exists():
        raise FileNotFoundError(f"PDF folder not found: {pdf_folder}")

    # 1️⃣ Load PDFs
    documents = load_pdfs_from_folder(str(pdf_folder))

    if not documents:
        logger.info("No documents loaded. Exiting ingestion.")
        return 0

    # 2️⃣ Chunk documents
    chunks = chunk_documents(documents, chunk_size=chunk_size, chunk_overlap=chunk_overlap)

    # 3️⃣ Initialize embeddings
    embeddings = get_embeddings(provider=embedding_provider)

    # 4️⃣ Initialize or load vector store
    vector_store = get_chroma_store(collection_name=collection_name, persist_dir=persist_dir, embeddings=embeddings)

    # 5️⃣ Filter duplicates
    new_chunks = filter_new_documents(vector_store, chunks)
    if not new_chunks:
        logger.info("No new documents to add. Vector store is up-to-date.")
        return 0

    # 6️⃣ Add to vector store
    added_ids = vector_store.add_documents(new_chunks)
    logger.info(f"Added {len(added_ids)} new chunks to vector store.")

    return len(added_ids)
