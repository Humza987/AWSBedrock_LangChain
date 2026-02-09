from agent.agent import get_agent

def handle_query(query_input: dict):
    chain = get_agent()
    response = chain.invoke(query_input["query"])
    return {"answer": response.content if hasattr(response, 'content') else str(response)}