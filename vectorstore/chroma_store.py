from langchain_chroma import Chroma
import os
import logging

logger = logging.getLogger(__name__)

# Function to initialize and return a Chroma vector store
def get_chroma_store(collection_name, persist_dir, embeddings):
    """
        Initializes and returns a Chroma vector store.
        Args:
            collection_name (str): The name of the Chroma collection.
            persist_dir (str): The directory where the Chroma database is persisted.
            embeddings: The embedding function to use for the vector store.
        Returns:    
            An instance of the Chroma vector store.
    """
    store = Chroma(
        collection_name=collection_name,
        persist_directory=persist_dir,
        embedding_function=embeddings
    )

    count = store._collection.count()
    logger.info(f"Chroma collection '{collection_name}' has {count} docs")

    return store
