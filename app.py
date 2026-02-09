import streamlit as st
import tempfile
import os
from ingestion.loader import load_document
from ingestion.chunker import chunk_documents
from retrieval.vector_store import get_vector_store
from core.handler import handle_query

st.set_page_config(page_title="AML RAG Agent")
st.title("AML RAG Agent (Local POC)")

uploaded_file = st.file_uploader("Upload AML document", type=["pdf", "txt"])

if uploaded_file:
    with tempfile.NamedTemporaryFile(delete=False, suffix=f".{uploaded_file.name.split('.')[-1]}") as tmp:
        tmp.write(uploaded_file.read())
        tmp_path = tmp.name  # Store path before context exits
    
    try:
        docs = load_document(tmp_path)
        chunks = chunk_documents(docs)
        vectorstore = get_vector_store()
        vectorstore.add_documents(chunks)
        st.success("AML document ingested successfully.")
    finally:
        # Clean up temp file after processing
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)

query = st.text_input("Ask a question about the AML documents")

if query:
    with st.spinner("Thinking..."):
        result = handle_query({"query": query})
        st.write(result["answer"])