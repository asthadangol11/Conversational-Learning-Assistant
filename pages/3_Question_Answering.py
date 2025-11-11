import streamlit as st
from backend.components.question_answering import QuestionAnswering
from backend.azure.search_retriever import SearchRetriever

st.title("❓ Question Answering")

#Login Guard
if not st.session_state.get("user"):
    st.info("Please sign in to continue.")
    st.stop()
    
qa = QuestionAnswering()
retriever = SearchRetriever(user_id=st.session_state.get("user").get("user_id"))

question = st.text_input("Ask a question:")

if st.button("Get Answer") and question.strip():
    with st.spinner("Retrieving answer..."):
        q_embedding = qa.embed_question(question)
        chunks = retriever.search_similar_chunks(q_embedding, top_k=3)
        result = qa.answer_question(question, chunks)

    if isinstance(result, str):
        st.subheader("📖 Answer")
        st.write(result)
    else:
        answer_text = result.get("answer", "No answer returned.")
        sources = result.get("sources", [])

        st.subheader("📖 Answer")
        st.markdown(answer_text)

        if sources:
            with st.expander("📚 Sources", expanded=False):
                for src in sources:
                    file_name = src.get("file_name", "Unknown file")
                    page_number = src.get("page_number", "Unknown page")
                    st.markdown(f"- **{file_name}**, page {page_number}")

    #TODO: remove (just for showing retrieved context)
    with st.expander("🔎 Retrieved Chunks"):
        for c in chunks:
            st.markdown(f"**Chunk {c['chunk_index']} (file: {c['file_name']}, page: {c.get('page_number', 'N/A')}):**")
            st.write(c["content"])
