import streamlit as st
from backend.components.summarizer import Summarizer

class ChatHistoryManager:
    def __init__(self, user_id: str, max_history_length: int = 10):
        """
        Manage chat history with summarization.
        
        Args:
            max_history_length (int): Number of recent messages to keep in memory before summarizing.
        """
        self.max_history_length = max_history_length
        self.summarizer = Summarizer(user_id=user_id)

        if "chat_history" not in st.session_state:
            st.session_state.chat_history = []
        if "chat_summary" not in st.session_state:
            st.session_state.chat_summary = None
        if "last_summarized_index" not in st.session_state:
            st.session_state.last_summarized_index = 0

    def add_message(self, role: str, content: str):
        """
        Add a message to the chat history.
        
        Args:
            role (str): 'assistant', 'system', 'developer', or 'user'
            content (str): text of the message to add
        """
        history = st.session_state.chat_history
        history.append({"role": role, "content": content})

        # If too many unsummarized messages, summarize the oldest ones
        if len(history) - st.session_state.last_summarized_index > self.max_history_length:
            self._summarize_oldest()

    def _summarize_oldest(self):
        """
        Summarize oldest chat messages.
        """
        history = st.session_state.chat_history
        summary = st.session_state.chat_summary

        cutoff = len(history) - self.max_history_length
        to_summarize = history[st.session_state.last_summarized_index:cutoff]

        if not to_summarize:
            return

        text = "\n".join([f"{m['role']}: {m['content']}" for m in to_summarize])

        if summary:
            text = summary + "\n" + text

        st.session_state.chat_summary = self.summarizer.summarize(text)

        st.session_state.last_summarized_index = cutoff

    def get_full_history(self):
        """
        Get the full raw chat history (no truncation).
        """
        return st.session_state.chat_history

    def get_summary_plus_recent(self):
        """
        Get the conversation as a summary of older parts + the most recent messages.
        """
        messages = []
        if st.session_state.chat_summary:
            messages.append({
                "role": "system",
                "content": f"(Summary of earlier conversation: {st.session_state.chat_summary})"
            })
        messages.extend(self._get_recent_history())
        return messages

    def _get_recent_history(self):
        """
        Get only the most recent unsummarized messages (up to max_history_length).
        """
        history = st.session_state.chat_history
        return history[-self.max_history_length:]
