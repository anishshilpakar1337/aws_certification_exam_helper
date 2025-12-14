# Here I am loading the initial documents into the vector store using ingestion pipeline
from dotenv import load_dotenv
import os
from ingestion.pipeline import ingest_folder_to_vector_store

load_dotenv()

if __name__ == "__main__":
    folder_path = "data/pdfs"
    added_chunks = ingest_folder_to_vector_store(folder_path, embedding_provider="huggingface")
    print(f"✅ Ingestion complete. Added {added_chunks} new chunks to vector store.")
