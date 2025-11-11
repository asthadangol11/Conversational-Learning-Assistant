import streamlit as st
import ast
from backend.components.chat_history_manager import ChatHistoryManager
from backend.components.tutor import Tutor
from frontend.tutor_quiz import render_quiz

st.set_page_config(page_title="Tutor", layout="wide")
st.title("💬 Tutor Chat")

#Login Guard
if not st.session_state.get("user"):
    st.info("Please sign in to continue.")
    st.stop()

tutor = Tutor(user_id=st.session_state.get("user").get("user_id"))

if "chat_manager" not in st.session_state:
    st.session_state.chat_manager = ChatHistoryManager(user_id=st.session_state.get("user").get("user_id"), max_history_length=10)

chat_manager = st.session_state.chat_manager

def render_tutor_response(response_data):
    """
    Renders a tutor response based on its type ('answer', 'summary', or 'quiz').
    """
    if isinstance(response_data, str):
        try:
            response_data = ast.literal_eval(response_data)
        except:
            pass # don't change the format, if it cannot be parsed to json

    if isinstance(response_data, dict):
        response_content = response_data.get("content", "No answer returned.")
        response_type = response_data.get("type", "answer")
        additional_content = response_data.get("additional_content", None)

        if response_type == "quiz" and tutor.is_valid_quiz_response(response_data):
            render_quiz(response_content, session_key=f"quiz_{hash(str(response_content))}", chat_history_manager=chat_manager)
        elif response_type == "summary":
            st.markdown(
                f"""
                <div style="
                    background-color: rgba(128, 128, 128, 0.1);
                    border-left: 4px solid #6c757d;
                    padding: 0.8em;
                    border-radius: 8px;
                    margin-top: 0.5em;
                    margin-bottom: 0.5em;
                ">
                    <strong>Summary:</strong><br>{response_content.get('summary', response_content)}
                </div>
                """,
                unsafe_allow_html=True
            )
        elif tutor.is_valid_answer_response(response_data):
            st.markdown(response_content.get("answer", "Something went wrong - Unfortunately I couldn't answer your question."))

            sources = response_content.get("sources", [])
            if len(sources) > 0:
                with st.expander("📚 Sources", expanded=False):
                    for src in sources:
                        file_name = src.get("file_name", "Unknown file")
                        page_number = src.get("page_number", "Unknown page")
                        st.markdown(f"- **{file_name}**, page {page_number}")
        else:
            st.markdown(response_content)

        if additional_content:
            st.markdown(additional_content)

    else:
        st.markdown(str(response_data))

def start_conversation():
    """Initiates a proactive conversation with the student."""
    response = tutor.initiate_conversation()
    chat_manager.add_message("assistant", str(response))
    with st.chat_message("assistant"):
        render_tutor_response(response)

for msg in chat_manager.get_full_history():
    role = msg.get("role")

    if role == "system":
        continue

    with st.chat_message(role):
        if role == "assistant":
            render_tutor_response(msg["content"])
        elif role == "user":
            st.markdown(msg["content"])

if len(chat_manager.get_full_history()) == 0:
    start_conversation()

if prompt := st.chat_input("Type your message..."):
    chat_manager.add_message("user", prompt)
    with st.chat_message("user"):
        st.markdown(prompt)

    response = tutor.answer_user_request(prompt)

    try:
        response = tutor.answer_user_request(prompt)
    except Exception as e:
        st.error(f"Error: {e}")
        response = '{"content": "Sorry, something went wrong.", "type": "answer"}'

    chat_manager.add_message("assistant", str(response))

    with st.chat_message("tutor"):
        render_tutor_response(response)
