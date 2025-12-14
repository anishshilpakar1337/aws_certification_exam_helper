from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_openai import OpenAIEmbeddings
from langchain_aws import BedrockEmbeddings
import os

# Factory method to get embeddings based on the specified provider
def get_embeddings(provider: str = "huggingface"):
    """
        Returns an embedding instance based on the specified provider.
        Args:
            provider (str): The embedding provider to use. Options are "huggingface", "openai", or "bedrock".
        Returns:    
            An instance of the corresponding embedding class.
    """
    # Using huggingface as the default provider as I was facing rate limits with openai and bedrock
    if provider == "huggingface":
        return HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            encode_kwargs={"normalize_embeddings": True}
        )

    if provider == "openai":
        return OpenAIEmbeddings(
            model="text-embedding-3-small",
            openai_api_key=os.getenv("OPENAI_API_KEY")
        )

    if provider == "bedrock":
        return BedrockEmbeddings(
            model_id="amazon.titan-embed-text-v2:0"
        )

    raise ValueError(f"Unknown embedding provider: {provider}")
