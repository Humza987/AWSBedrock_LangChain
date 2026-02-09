from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import FakeEmbeddings

_vectorstore = None

def get_vector_store():
    global _vectorstore

    if _vectorstore is None:
        _vectorstore = FAISS.from_texts(
            ["Initialization document"],
            embedding=FakeEmbeddings(size=384)
        )

    return _vectorstore
