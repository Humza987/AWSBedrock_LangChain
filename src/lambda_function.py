import json
import os
from langchain_aws import AmazonKnowledgeBasesRetriever, ChatBedrock
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser


def format_docs(docs):
    """Format retrieved documents."""
    if not docs:
        return "NO_RELEVANT_CONTEXT_FOUND"
    return "\n\n".join(doc.page_content for doc in docs)


def lambda_handler(event, context):
    try:
        print(f"Event received: {json.dumps(event)}")

        body = json.loads(event.get("body", "{}"))
        query = body.get("query", "Hello").strip()

        print(f"Processing query: {query}")

        # 1. Setup Retriever
        kb_id = os.environ.get("KB_ID")
        print(f"Using Knowledge Base ID: {kb_id}")

        retriever = AmazonKnowledgeBasesRetriever(
            knowledge_base_id=kb_id,
            retrieval_config={
                "vectorSearchConfiguration": {
                    "numberOfResults": 4
                }
            }
        )

        # 2. Setup LLM
        llm = ChatBedrock(
            model_id="us.meta.llama3-2-1b-instruct-v1:0",
            model_kwargs={
                "temperature": 0.1,
                "max_gen_len": 512
            }
        )

        # 3. Improved prompt 
        template = """
You are a helpful AI assistant.

Your task:
- Use the provided context to answer the question.
- If the context is empty or not relevant, say clearly:
  "I could not find relevant information in the knowledge base to answer this question."

Context:
{context}

Question:
{question}

If the question asks to summarize, produce a concise and clear summary.

Answer:
"""

        prompt = ChatPromptTemplate.from_template(template)

        # 4. RAG chain
        rag_chain = (
            {
                "context": retriever | format_docs,
                "question": RunnablePassthrough()
            }
            | prompt
            | llm
            | StrOutputParser()
        )

        # 5. Invoke
        print("Invoking RAG chain...")
        answer = rag_chain.invoke(query)
        print("RAG chain completed successfully")

        return {
            "statusCode": 200,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*"
            },
            "body": json.dumps({
                "query": query,
                "answer": answer
            })
        }

    except Exception as e:
        print(f"ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        return {
            "statusCode": 500,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*"
            },
            "body": json.dumps({
                "error": str(e)
            })
        }
