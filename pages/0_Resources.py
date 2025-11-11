import streamlit as st
from backend.azure.azure_client import document_intelligence_client
from backend.components.pdf_processor import PDFProcessor
from backend.azure.search_retriever import SearchRetriever

st.title("📂 Resources")

#Login Guard
if not st.session_state.get("user"):
    st.info("Please sign in to continue.")
    st.stop()
    
processor = PDFProcessor(document_intelligence_client, st.session_state.get("user").get("user_id"))
retriever = SearchRetriever(user_id=st.session_state.get("user").get("user_id"))

if "uploaded_pdfs" not in st.session_state:
    st.session_state.uploaded_pdfs = []

try:
    existing_files = retriever.get_all_file_names()
except Exception as e:
    st.error(f"⚠️ Could not load existing files: {e}")
    existing_files = []

for name in existing_files:
    if name not in [f["name"] for f in st.session_state.uploaded_pdfs]:
        st.session_state.uploaded_pdfs.append({"name": name})

if st.session_state.uploaded_pdfs:
    st.subheader("Available Files:")
    for file_info in st.session_state.uploaded_pdfs:
        col1, col2 = st.columns([5, 1])
        with col1:
            st.write(f"📄 {file_info['name']}")
        with col2:
            if st.button("🗑️ Remove", key=f"remove_{file_info['name']}"):
                count = retriever.delete_chunks_by_file(file_info["name"])
                st.session_state.uploaded_pdfs = [
                    f for f in st.session_state.uploaded_pdfs
                    if f["name"] != file_info["name"]
                ]

                st.session_state["delete_message"] = f"✅ Removed {count} chunks for '{file_info['name']}'"
                st.rerun()
    if "delete_message" in st.session_state:
        st.success(st.session_state.delete_message)
        del st.session_state["delete_message"]

else:
    st.info("No resources available yet. Upload a new PDF below to get started.")

uploaded_pdfs = st.file_uploader("Upload PDF files", type=["pdf"], accept_multiple_files=True)

if uploaded_pdfs:
    skipped_files = []
    new_files = [pdf for pdf in uploaded_pdfs if pdf.name not in existing_files]

    if not new_files:
        st.warning("⚠️ All uploaded files already exist in the database.")
    else:
        for pdf in new_files:
            st.write(f"📄 Processing: {pdf.name}...")

            md_text = processor.pdf_to_markdown(pdf, pdf.name)
            md_chunks = processor.chunk_markdown(md_text, filename=pdf.name)
            st.write(f"Markdown split into {len(md_chunks)} chunks.")

            chunk_embeddings = processor.create_embeddings(md_chunks)
            st.write(f"Created embeddings for {len(chunk_embeddings)} chunks.")

            processor.upload_embeddings_to_search(chunk_embeddings)

            st.session_state.uploaded_pdfs.append({"name": pdf.name})
            st.success(f"✅ Finished: {pdf.name}")

        skipped_files = [pdf.name for pdf in uploaded_pdfs if pdf.name in existing_files]

        if skipped_files:
            skipped_list = ", ".join(skipped_files)
            st.warning(f"⚠️ Skipped duplicate files: {skipped_list}")
