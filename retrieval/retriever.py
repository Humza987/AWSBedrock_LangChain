from retrieval.vector_store import get_vector_store

def get_retriever():
    vectorstore = get_vector_store()
    return vectorstore.as_retriever(search_kwargs={"k": 4})
