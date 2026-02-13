import streamlit as st
import tempfile
import os
import requests
import json
import boto3
from datetime import datetime

# Configuration
LAMBDA_API_URL = "https://your-api-gateway-url.amazonaws.com/prod/ask"  # Replace with your actual API Gateway URL
S3_BUCKET = "aml-rag-documents"  # Replace with your actual S3 bucket name
KB_ID = "your-knowledge-base-id"  # Replace with your actual Knowledge Base ID

# Initialize S3 client
s3_client = boto3.client('s3', region_name='us-east-1')

st.set_page_config(page_title="AML RAG Agent", page_icon="🏦", layout="wide")
st.title("🏦 AML RAG Agent (AWS-Powered)")

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []
if "uploaded_files" not in st.session_state:
    st.session_state.uploaded_files = []

# Sidebar
with st.sidebar:
    st.header("⚙️ Configuration")
    st.caption("🚀 Lambda API + Knowledge Base Active")
    
    st.divider()
    
    # Display uploaded documents
    st.header("📚 Uploaded Documents")
    if st.session_state.uploaded_files:
        for idx, file_info in enumerate(st.session_state.uploaded_files):
            st.text(f"📄 {file_info['name']}")
            st.caption(f"   {file_info['timestamp']}")
    else:
        st.caption("No documents uploaded yet")
    
    st.divider()
    
    # Chat controls
    st.header("💬 Chat Controls")
    if st.button("Clear Chat History"):
        st.session_state.messages = []
        st.rerun()
    
    st.caption(f"💡 Messages: {len(st.session_state.messages)}")
    st.caption(f"📄 Documents: {len(st.session_state.uploaded_files)}")

# Document upload section
st.header("📄 Upload AML Documents to Knowledge Base")

uploaded_file = st.file_uploader(
    "Upload AML document (will be added to Knowledge Base)", 
    type=["pdf", "txt"],
    help="Documents are uploaded to S3 and synced with AWS Knowledge Base"
)

if uploaded_file:
    with tempfile.NamedTemporaryFile(delete=False, suffix=f".{uploaded_file.name.split('.')[-1]}") as tmp:
        tmp.write(uploaded_file.read())
        tmp_path = tmp.name
    
    try:
        with st.spinner("📤 Uploading to S3 and syncing with Knowledge Base..."):
            # Upload to S3
            s3_key = f"documents/{uploaded_file.name}"
            
            s3_client.upload_file(
                tmp_path, 
                S3_BUCKET, 
                s3_key,
                ExtraArgs={
                    'Metadata': {
                        'uploaded-at': datetime.now().isoformat(),
                        'original-name': uploaded_file.name
                    }
                }
            )
            
            # Track uploaded file
            file_info = {
                'name': uploaded_file.name,
                's3_key': s3_key,
                'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M")
            }
            
            if file_info not in st.session_state.uploaded_files:
                st.session_state.uploaded_files.append(file_info)
            
        st.success(f"✅ Document uploaded to S3: s3://{S3_BUCKET}/{s3_key}")
        st.info("🔄 Knowledge Base will sync automatically (may take 1-2 minutes)")
        
        # Show sync instructions
        with st.expander("ℹ️ About Knowledge Base Sync"):
            st.markdown("""
            **Your document is now in S3!**
            
            - 📍 Location: `s3://aml-rag-documents/documents/`
            - 🔄 AWS Knowledge Base syncs automatically
            - ⏱️ Sync typically takes 1-2 minutes
            - ✅ Once synced, the Lambda API will use it for queries
            
            You can start asking questions immediately, but for best results, 
            wait ~2 minutes for the Knowledge Base to index the new document.
            """)
        
    except Exception as e:
        st.error(f"❌ Upload failed: {str(e)}")
    
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)

# Chat interface
st.header("💬 Chat with AML Assistant")

# Display chat messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Chat input
if prompt := st.chat_input("Ask a question about AML compliance..."):
    # Add user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    with st.chat_message("user"):
        st.markdown(prompt)
    
    # Get assistant response
    with st.chat_message("assistant"):
        with st.spinner("🤔 Searching Knowledge Base..."):
            try:
                # Call Lambda API
                response = requests.post(
                    LAMBDA_API_URL,
                    json={"query": prompt},
                    headers={"Content-Type": "application/json"},
                    timeout=30
                )
                
                if response.status_code == 200:
                    result = response.json()
                    answer = result.get("answer", "No answer received")
                    
                    # Display answer
                    st.markdown(answer)
                    
                    # Show sources if available
                    if "sources" in result and result["sources"]:
                        with st.expander("📚 Sources"):
                            for source in result["sources"]:
                                st.caption(f"• {source}")
                else:
                    answer = f"❌ API Error: {response.status_code} - {response.text}"
                    st.error(answer)
                
                # Add to history
                st.session_state.messages.append({"role": "assistant", "content": answer})
                
            except requests.exceptions.Timeout:
                error_msg = "⏱️ Request timed out. The Knowledge Base might be processing. Try again."
                st.error(error_msg)
                st.session_state.messages.append({"role": "assistant", "content": error_msg})
                
            except Exception as e:
                error_msg = f"❌ Error: {str(e)}"
                st.error(error_msg)
                st.session_state.messages.append({"role": "assistant", "content": error_msg})

# Footer
st.divider()
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Mode", "🚀 Lambda API")
with col2:
    st.metric("Knowledge Base", KB_ID[:8] + "...")
with col3:
    st.metric("Documents", len(st.session_state.uploaded_files))
with col4:
    st.metric("Messages", len(st.session_state.messages))