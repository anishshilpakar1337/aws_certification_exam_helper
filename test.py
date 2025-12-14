# Here I am testing RAG backend for retrieval and generation
import logging
from dotenv import load_dotenv
from embeddings.embedding_factory import get_embeddings
from vectorstore.chroma_store import get_chroma_store
from rag.retriever import retrieve_context
from rag.generator import generate_answer, generate_questions

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize vector store and embeddings
def init_vectorstore(collection_name="aws_certification_docs", persist_dir="./chroma_db_t0", provider="huggingface"):
    embeddings = get_embeddings(provider)
    vector_store = get_chroma_store(collection_name, persist_dir, embeddings)
    logger.info(f"Vector store '{collection_name}' loaded with {vector_store._collection.count()} documents")
    return vector_store


# Test retrieval function
def test_retrieval(vector_store, query, k=5):
    docs, context = retrieve_context(vector_store, query, k=k)
    logger.info(f"Retrieved {len(docs)} documents for query: '{query}'")
    for i, doc in enumerate(docs, 1):
        source = doc.metadata.get("source_file", "unknown")
        print(f"--- Document {i} | Source: {source} ---")
        print(doc.page_content[:500] + "...")  # print first 500 chars
    return docs, context


# Test generation function
def test_generation(vector_store, query, conversation_history=""):
    docs, context = test_retrieval(vector_store, query)
    answer = generate_answer(query, context, conversation_history)
    print("\n=== Generated Answer ===\n")
    print(answer)
    return answer

def test_question_generation(vector_store, query, num_questions=3):
    docs, context = test_retrieval(vector_store, query)
    
    response = generate_questions(query, num_questions, context)
    
    print("\n=== Generated Questions ===\n")
    print(response)
    return response
    


if __name__ == "__main__":
    # Initialize vector store
    vector_store = init_vectorstore()

    # Example queries
    # queries = [
    #     "What is AWS Lambda? Is it serverless?",
    #     "Explain the difference between S3 and EBS.",
    #     "What are the key services for AWS Data Engineer Associate exam?"
    # ]

    # conversation_history = ""  # empty for first test

    # for q in queries:
    #     print("\n==============================\n")
    #     print(f"Query: {q}\n")
    #     test_generation(vector_store, q, conversation_history)
    
    # Test question generation
    test_question_generation(vector_store, "AWS Certified Solutions Architect - Associate exam", num_questions=2)
