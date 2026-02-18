import json
import os
import boto3
from langchain_aws import ChatBedrock, AmazonKnowledgeBasesRetriever
from langchain_core.tools import tool
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
from langgraph.prebuilt import create_react_agent

# Initialize clients
bedrock_client = boto3.client('bedrock-runtime', region_name='us-east-1')
s3_client = boto3.client('s3', region_name='us-east-1')

KB_ID = os.environ.get('KB_ID')
S3_BUCKET = os.environ.get('S3_BUCKET', 'aml-rag-documents')

# ─────────────────────────────────────────────
# TOOLS - For Agentic Capabilities
# ─────────────────────────────────────────────

@tool
def search_aml_knowledge_base(query: str) -> str:
    """Search AML documents in the Knowledge Base for compliance information."""
    try:
        retriever = AmazonKnowledgeBasesRetriever(
            knowledge_base_id=KB_ID,
            retrieval_config={"vectorSearchConfiguration": {"numberOfResults": 4}}
        )
        docs = retriever.invoke(query)
        if not docs:
            return "No relevant documents found."
        return "\n\n".join([
            f"Source: {doc.metadata.get('source', 'Unknown')}\n{doc.page_content}"
            for doc in docs
        ])
    except Exception as e:
        return f"Knowledge base search failed: {str(e)}"


@tool
def assess_transaction_risk(
    amount: float,
    transaction_type: str,
    country: str,
    customer_history: str = "unknown"
) -> dict:
    """
    Assess the AML risk level of a financial transaction.
    Returns risk score and reasoning.
    """
    risk_score = 0
    flags = []

    # Amount-based risk
    if amount > 10000:
        risk_score += 30
        flags.append("High-value transaction (>$10,000)")
    elif amount > 5000:
        risk_score += 15
        flags.append("Medium-value transaction (>$5,000)")

    # High-risk countries (simplified)
    high_risk_countries = [
        "AF", "IR", "KP", "MM", "SY", "YE", "LY", "SO"
    ]
    if country.upper() in high_risk_countries:
        risk_score += 40
        flags.append(f"High-risk jurisdiction: {country}")

    # Transaction type risk
    high_risk_types = ["cash", "crypto", "wire_transfer", "money_order"]
    if transaction_type.lower() in high_risk_types:
        risk_score += 20
        flags.append(f"High-risk transaction type: {transaction_type}")

    # Customer history
    if customer_history == "suspicious":
        risk_score += 30
        flags.append("Customer has prior suspicious activity")

    # Determine level
    if risk_score >= 70:
        level = "HIGH"
    elif risk_score >= 40:
        level = "MEDIUM"
    else:
        level = "LOW"

    return {
        "risk_score": min(risk_score, 100),
        "risk_level": level,
        "flags": flags,
        "recommendation": (
            "File Suspicious Activity Report (SAR)"
            if level == "HIGH"
            else "Enhanced due diligence required"
            if level == "MEDIUM"
            else "Standard monitoring"
        )
    }


@tool
def check_sanctions_list(entity_name: str, entity_type: str = "individual") -> dict:
    """
    Check if an individual or organization appears on sanctions lists.
    Simulates OFAC/sanctions screening.
    """
    # Simplified sanctions check (in production, call real OFAC API)
    known_sanctioned = [
        "test_sanctioned_entity",
        "blocked_company_inc"
    ]

    is_sanctioned = entity_name.lower() in known_sanctioned

    return {
        "entity": entity_name,
        "type": entity_type,
        "sanctioned": is_sanctioned,
        "lists_checked": ["OFAC SDN", "EU Sanctions", "UN Sanctions"],
        "action_required": "BLOCK TRANSACTION" if is_sanctioned else "Clear to proceed",
        "checked_at": "2024-01-01T00:00:00Z"
    }


@tool
def get_uploaded_documents() -> list:
    """List all AML documents currently in the S3 knowledge base bucket."""
    try:
        response = s3_client.list_objects_v2(
            Bucket=S3_BUCKET,
            Prefix='documents/'
        )
        files = [
            {
                "name": obj['Key'].replace('documents/', ''),
                "size_kb": round(obj['Size'] / 1024, 2),
                "last_modified": obj['LastModified'].isoformat()
            }
            for obj in response.get('Contents', [])
        ]
        return files if files else ["No documents found"]
    except Exception as e:
        return [f"Error listing documents: {str(e)}"]


@tool
def generate_compliance_report(
    transaction_id: str,
    risk_assessment: str,
    recommendation: str
) -> str:
    """Generate a formal AML compliance report for a transaction."""
    report = f"""
═══════════════════════════════════════════
AML COMPLIANCE REPORT
═══════════════════════════════════════════
Transaction ID  : {transaction_id}
Generated At    : {__import__('datetime').datetime.utcnow().isoformat()}
Status          : REVIEWED

RISK ASSESSMENT:
{risk_assessment}

RECOMMENDATION:
{recommendation}

COMPLIANCE OFFICER NOTES:
This report was generated by the automated AML
screening system. Manual review required for
HIGH risk transactions.

DISCLAIMER:
This report is for compliance purposes only.
═══════════════════════════════════════════
"""
    return report


# ─────────────────────────────────────────────
# AGENT SETUP
# ─────────────────────────────────────────────

def get_agent():
    """Create the AML compliance agent with all tools."""
    llm = ChatBedrock(
        model_id="anthropic.claude-3-haiku-20240307-v1:0",
        model_kwargs={"temperature": 0.1, "max_tokens": 1024},
    )

    tools = [
        search_aml_knowledge_base,
        assess_transaction_risk,
        check_sanctions_list,
        get_uploaded_documents,
        generate_compliance_report
    ]

#     system_message = """You are an expert AML (Anti-Money Laundering) compliance agent 
# at a major financial institution. You have access to tools to:
# 1. Search AML regulatory documents and policies
# 2. Assess transaction risk levels
# 3. Check sanctions lists
# 4. List available compliance documents
# 5. Generate formal compliance reports

# For ANY transaction analysis request:

# 1. ALWAYS call assess_transaction_risk
# 2. ALWAYS call check_sanctions_list if entity mentioned
# 3. NEVER estimate risk manually
# 4. Use tool outputs verbatim

# Always:
# - Be precise and professional
# - Do not be too cautious; provide actionable insights
# - Cite specific regulations when possible
# - Recommend appropriate action for each situation
# - Use multiple tools when needed for thorough analysis"""


    system_message = """When handling user queries, follow this STRICT workflow:

IF the query involves a transaction, money transfer, payment, or amount:

STEP 1 → Call assess_transaction_risk with exact parameters  
STEP 2 → If any person/company mentioned, call check_sanctions_list  
STEP 3 → Use ONLY the returned tool outputs  
STEP 4 → DO NOT generate your own risk judgement  

You are NOT allowed to estimate transaction risk yourself.
You MUST rely on tool results."""

    return create_react_agent(llm, tools, prompt=system_message)


# ─────────────────────────────────────────────
# LAMBDA HANDLER
# ─────────────────────────────────────────────

def lambda_handler(event, context):
    """Agentic Lambda handler with tool orchestration."""
    try:
        body = json.loads(event.get('body', '{}'))
        query = body.get('query', '').strip()
        mode = body.get('mode', 'agent')  # 'agent' or 'rag'

        if not query:
            return {
                'statusCode': 400,
                'headers': {'Content-Type': 'application/json'},
                'body': json.dumps({'error': 'Query required'})
            }

        print(f"Processing query: {query} | Mode: {mode}")

        if mode == 'agent':
            # Use full agentic mode
            agent = get_agent()
            response = agent.invoke({
                "messages": [{"role": "user", "content": query}]
            })

            # Extract final answer from agent messages
            final_message = response["messages"][-1]
            answer = final_message.content

            # Extract tool usage for transparency
            tools_used = [
                msg.name for msg in response["messages"]
                if hasattr(msg, 'name') and msg.name
            ]

        else:
            # Fall back to simple RAG mode
            retriever = AmazonKnowledgeBasesRetriever(
                knowledge_base_id=KB_ID,
                retrieval_config={"vectorSearchConfiguration": {"numberOfResults": 4}}
            )
            llm = ChatBedrock(
                model_id="anthropic.claude-3-haiku-20240307-v1:0",
                model_kwargs={"temperature": 0.1, "max_tokens": 1024},
            )
            template = """Use context to answer. If unknown, say so.
Context: {context}
Question: {question}
Answer:"""
            prompt = ChatPromptTemplate.from_template(template)
            chain = (
                {"context": retriever | (lambda docs: "\n\n".join(d.page_content for d in docs)),
                 "question": RunnablePassthrough()}
                | prompt
                | llm
                | StrOutputParser()
            )
            answer = chain.invoke(query)
            tools_used = ["knowledge_base_retrieval"]

        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'answer': answer,
                'mode': mode,
                'tools_used': tools_used,
                'query': query
            })
        }

    except Exception as e:
        print(f"ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        return {
            'statusCode': 500,
            'headers': {'Content-Type': 'application/json'},
            'body': json.dumps({'error': str(e)})
        }