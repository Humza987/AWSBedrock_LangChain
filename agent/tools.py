from langchain.tools import tool
from retrieval.vector_store import get_vector_store
from llm.bedrock_llm import get_llm


@tool
def retrieve_aml_context(query: str) -> str:
    """
    Retrieve relevant AML document context.
    """
    retriever = get_vector_store().as_retriever(search_kwargs={"k": 4})
    docs = retriever.get_relevant_documents(query)

    if not docs:
        return "No relevant AML context found."

    return "\n\n".join(d.page_content for d in docs)


@tool
def summarize_aml_context(context: str) -> str:
    """
    Summarize AML-related content for compliance understanding.
    """
    llm = get_llm()
    prompt = f"""
    Summarize the following AML information clearly and concisely:

    {context}
    """
    return llm(prompt)
