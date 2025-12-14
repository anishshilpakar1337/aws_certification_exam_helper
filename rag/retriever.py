# function to retrieve context from vector store
def retrieve_context(vector_store, query, k=5):
    """ 
        Retrieves relevant documents from the vector store based on the query.
        Args:
            vector_store: The vector store instance to search.
            query (str): The user's question.
            k (int): The number of top documents to retrieve.
        Returns:    
            A tuple containing the list of retrieved documents and the combined context string.
    """
    docs = vector_store.similarity_search(query, k=k)

    context = "\n\n".join(
        f"[Source: {d.metadata.get('source_file')}]\n{d.page_content}"
        for d in docs
    )

    return docs, context
