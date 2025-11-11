import streamlit as st
import io
from backend.components.summarizer import Summarizer
from backend.azure.search_retriever import SearchRetriever

st.title("📝 Summarizer")

# --- Login Guard ---
if not st.session_state.get("user"):
    st.info("Please sign in to continue.")
    st.stop()

# Initialize summarizer and retriever
summarizer = Summarizer(user_id=st.session_state.get("user").get("user_id"))
retriever = SearchRetriever(user_id=st.session_state.get("user").get("user_id"))

# Production Mode (Azure)
file_names = retriever.get_all_file_names()

if not file_names:
    st.info("📂 No PDFs found in the index. Please upload PDFs in the Resources page first.")
else:
    st.write("Select a PDF to summarize from your uploaded resources:")
    selected_file = st.selectbox("Choose a file", file_names)

    if st.button(f"Summarize {selected_file}"):
        with st.spinner(f"Summarizing {selected_file}..."):
            summary = summarizer.summarize_file(selected_file)

        st.success("✅ Summary generated.")

        # Dyslexia-friendly rendering
        st.markdown(
            f"""
            <div style="
                font-family: Arial, sans-serif;
                font-size: 20px;
                line-height: 1.8;
                background-color: #f5f5f5;
                padding: 15px;
                border-radius: 10px;
                color: #000;
                margin-top: 20px;">
                {summary}
            </div>
            """,
            unsafe_allow_html=True
        )

        # Download button
        buffer = io.BytesIO()
        buffer.write(summary.encode('utf-8'))
        buffer.seek(0)

        st.download_button(
            label="📥 Download Summary",
            data=buffer,
            file_name=f"{selected_file}_summary.txt",
            mime="text/plain"
        )
