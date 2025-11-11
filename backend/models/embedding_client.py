import streamlit as st
from langchain_huggingface import HuggingFaceEmbeddings
from backend.models.openai_embedding_model import get_openai_embedding_model

@st.cache_resource
def get_embedding_model():
    return HuggingFaceEmbeddings(model_name="thenlper/gte-large")
    #return HuggingFaceEmbeddings(model_name="sentence-transformers/all-mpnet-base-v2")

# local
#embedding_model = get_embedding_model()

# OpenAI
embedding_model = get_openai_embedding_model()
