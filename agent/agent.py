from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from llm.bedrock_llm import get_llm
from retrieval.retriever import get_retriever

def get_agent():
    llm = get_llm()
    retriever = get_retriever()
    
    prompt = ChatPromptTemplate.from_template(
        """You are an AML compliance assistant. Use the following context to answer the question.
        
Context:
{context}

Question: {question}

Answer based on the context above:"""
    )
    
    chain = (
        {"context": retriever, "question": RunnablePassthrough()}
        | prompt
        | llm
    )
    
    return chain

def handle_query(query_input: dict):
    chain = get_agent()
    response = chain.invoke(query_input["query"])
    return {"answer": response.content}