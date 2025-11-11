import streamlit as st
import tiktoken
from transformers import pipeline

@st.cache_resource
def get_tokenizer():
    return tiktoken.get_encoding("cl100k_base")

# Initialize tokenizer for chunking
summary_tokenizer = get_tokenizer()

@st.cache_resource
def get_local_summarizer():
    return pipeline("summarization", model="sshleifer/distilbart-cnn-12-6")

# Initialize DistilBART summarizer (local)
local_summarizer = get_local_summarizer()
