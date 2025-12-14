from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from typing import List
import logging

logger = logging.getLogger(__name__)

def chunk_documents(
    documents: List[Document],
    chunk_size: int = 800,
    chunk_overlap: int = 150
) -> List[Document]:
    """
        Chunks the provided documents into smaller pieces using recursive character splitting.
        Args:
            documents (List[Document]): The list of documents to be chunked.
            chunk_size (int): The maximum size of each chunk.
            chunk_overlap (int): The number of overlapping characters between chunks.
        Returns:
            List[Document]: A list of chunked documents with updated metadata.
    """

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", ", ", " ", ""]
    )

    chunks = splitter.split_documents(documents)

    for i, chunk in enumerate(chunks):
        chunk.metadata.update({
            "chunk_id": i,
            "chunk_size": len(chunk.page_content)
        })

    logger.info(f"Created {len(chunks)} chunks")
    return chunks
