import logging
from typing import List
from pathlib import Path
from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def load_pdfs_from_folder(folder_path: str) -> List[Document]:
    """
    Load all PDF files from a specified folder.
    
    Args:
        folder_path: Path to the folder containing PDF files
        
    Returns:
        List of Document objects containing loaded content
        
    Raises:
        ValueError: If folder doesn't exist or contains no PDFs
    """
    documents = []
    
    try:
        # Validate folder exists
        if not os.path.exists(folder_path):
            raise ValueError(f"Folder path does not exist: {folder_path}")
        
        # Get all PDF files
        pdf_files = [f for f in os.listdir(folder_path) if f.endswith('.pdf')]
        
        if not pdf_files:
            raise ValueError(f"No PDF files found in folder: {folder_path}")
        
        logger.info(f"Found {len(pdf_files)} PDF files in {folder_path}")
        
        # Load each PDF
        for pdf_file in pdf_files:
            file_path = os.path.join(folder_path, pdf_file)
            
            try:
                logger.info(f"Loading: {pdf_file}")
                loader = PyPDFLoader(file_path)
                docs = loader.load()
                
                # Add source metadata
                for doc in docs:
                    doc.metadata['source_file'] = pdf_file
                    doc.metadata['source_type'] = 'pdf'
                
                documents.extend(docs)
                logger.info(f"✓ Successfully loaded {pdf_file} ({len(docs)} pages)")
                
            except Exception as e:
                logger.error(f"✗ Failed to load {pdf_file}: {str(e)}")
                continue  # Skip this file and continue with others
        
        if not documents:
            raise ValueError("No documents were successfully loaded from PDFs")
        
        logger.info(f"Total documents loaded: {len(documents)}")
        return documents
        
    except Exception as e:
        logger.error(f"Error loading PDFs: {str(e)}")
        raise
    

if __name__ == "__main__":
    folder_path = "data/pdfs"
    try:
        docs = load_pdfs_from_folder(folder_path)
        logger.info(f"Loaded {len(docs)} documents from PDFs in {folder_path}")
    except Exception as e:
        logger.error(f"Failed to load documents: {str(e)}")