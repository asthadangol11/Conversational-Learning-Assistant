import streamlit as st

def render_quiz(quiz: dict, session_key: str = "quiz_state", chat_history_manager=None):
    """
    Render a multiple-choice quiz UI in Streamlit.
    """
    if session_key not in st.session_state:
        st.session_state[session_key] = {
            "questions": quiz["questions"],
            "current_q": 0,
            "answers": [None] * len(quiz["questions"]),
            "finished": False,
        }

    state = st.session_state[session_key]

    if not state["finished"]:
        q_index = state["current_q"]
        question = state["questions"][q_index]

        st.subheader(f"Question {q_index+1}/{len(state['questions'])}")
        st.write(question["question"])

        selected_index = st.radio(
            "Select an answer:",
            range(len(question["options"])),
            format_func=lambda i: question["options"][i],
            key=f"{session_key}_q_{q_index}",
                    )

        state["answers"][q_index] = selected_index
        col1, col2 = st.columns([1, 1])
        with col1:
            if st.button("⬅️ Previous", disabled=(q_index == 0), key=f"{session_key}_prev"):
                state["current_q"] -= 1
                st.rerun()

        with col2:
            if q_index < len(state["questions"]) - 1:
                if st.button("➡️ Next", key=f"{session_key}_next"):
                    state["current_q"] += 1
                    st.rerun()
            else:
                if st.button("✅ Submit Quiz", key=f"{session_key}_submit"):
                    state["finished"] = True
                    st.rerun()

    else:
        st.subheader("📊 Results")
        score = 0
        for i, q in enumerate(state["questions"]):
            selected_index = state["answers"][i]
            correct_index = q["answer_idx"]

            if selected_index == correct_index:
                st.success(f"Q{i+1}: ✅ Correct! - {q['question']}")
                score += 1
            else:
                st.error(f"Q{i+1}: ❌ Incorrect - {q['question']}")
                st.write(f"Your answer: {q["options"][selected_index]}")
                st.write(f"Correct answer: {q["options"][correct_index]}")

        if chat_history_manager:
            chat_history_manager.add_message(
                "system",
                f"User answers (selected indices): {state["answers"]}.",
            )
        st.info(f"Final Score: {score}/{len(state['questions'])}")

def reset_quiz(session_key: str):
    """Reset the quiz state in session."""
    if session_key in st.session_state:
        del st.session_state[session_key]
