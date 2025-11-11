import os
from openai import OpenAI
import streamlit as st

@st.cache_resource
def get_openai_client(use_just_key: bool = False):
    api_key = os.getenv("OPENAI_API_KEY")
    org = os.getenv("OPENAI_ORG")
    project = os.getenv("OPENAI_PROJECT")

    if use_just_key:
        return OpenAI(api_key=api_key)

    return OpenAI(api_key=api_key, organization=org, project=project)

@st.cache_data
def get_default_model():
    return "gpt-4.1-mini"
    #return "gpt-4.1-nano"
    #return "gpt-5-nano"

openai_client = get_openai_client(use_just_key=True)
openai_default_model = get_default_model()
