from __future__ import annotations
import io
import streamlit as st
from frontend.quiz_component import header, render_quiz, K_ITEMS, K_SRC, K_SEED, K_WORDS, K_MODE, K_TRY, K_GG
from backend.components.quiz_generator import QuizGenerator
from backend.azure.search_retriever import SearchRetriever

st.set_page_config(page_title="Take Quiz (Gemini)", page_icon="🧩", layout="wide")

# defaults used by the component too
st.session_state.setdefault(K_ITEMS, [])
st.session_state.setdefault(K_SEED, 42)
st.session_state.setdefault(K_WORDS, 0)
st.session_state.setdefault(K_SRC, "")
st.session_state.setdefault(K_MODE, "all")

#Login Guard
if not st.session_state.get("user"):
    st.info("Please sign in to continue.")
    st.stop()
    
quiz_generator = QuizGenerator()
search_retriever = SearchRetriever(user_id=st.session_state.get("user").get("user_id"))

with st.sidebar:
    st.header("Quiz Settings")
    view_mode = st.radio("View mode", ["All at once", "One by one"], index=0)
    st.session_state[K_MODE] = "all" if view_mode == "All at once" else "one"
    show_expl = st.toggle("Show explanations after submit", value=True)
    

nq = len(st.session_state[K_ITEMS]) or 10
header(st.session_state[K_WORDS], int(st.session_state[K_SEED]), nq)
st.write("---")

with st.spinner("Fetching available documents..."):
    available_files = search_retriever.get_all_file_names()


selected_file = st.selectbox(
    "Choose an uploaded document:",
    options=["-- None --"] + available_files,
    index=0,
    key="quiz_selected_file",
)




col_in, col_btn = st.columns([4, 1], vertical_alignment="bottom")
with col_in:
    text_in = st.text_area(
        label="Paste text to generate a quiz (optional)",
        placeholder="Paste text to generate a quiz (optional if you uploaded a PDF)…",
        key="quiz_input_bar",
        height=90,
    )
with col_btn:
    gen = st.button("Generate Quiz", type="primary", use_container_width=True, key="generate_quiz_btn")

if gen:
    passage = ""
    if selected_file != "-- None --":
        with st.spinner(f"Retrieving content from '{selected_file}'..."):
            chunks = search_retriever.get_chunks_by_file(selected_file)
            chunks = chunks[:50]  # limit to 50 chunks max
            passage = "\n".join(c["content"] for c in chunks if c.get("content"))
    elif text_in.strip():
        passage = text_in.strip()

    if not passage:
        st.error("Please upload a readable PDF or paste text.")
    else:
        seed = int(st.session_state[K_SEED])
        variant_passage = f"{passage}\n\n[variant:{seed}]"
        with st.spinner("Generating questions with Gemini…"):
            items = quiz_generator.generate_mcqs_hybrid(passage=variant_passage, n=10, seed=seed)
        if not items:
            st.error("No questions generated. Try a different input.")
        else:
            st.session_state[K_ITEMS] = items
            st.session_state[K_SRC]   = passage  
            st.session_state[K_WORDS] = len(passage.split())
            st.session_state[K_TRY] = False
            st.session_state[K_GG]  = False
            st.success(f"Generated {len(items)} questions.")

render_quiz(quiz_generator, show_explanations=show_expl)
