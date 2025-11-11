import streamlit as st
from backend.models.openai_client import openai_client

class OpenAIEmbeddingModel:
    def __init__(self, model_name: str = "text-embedding-3-small", dimensions: int = 1536):
        self.model_name = model_name
        self.client = openai_client
        self.dimensions = dimensions

    def embed_query(self, text: str) -> list[float]:
        """
        Create an embedding vector for a single query string
        """
        response = self.client.embeddings.create(
            model=self.model_name,
            input=text,
            dimensions=self.dimensions
        )
        return response.data[0].embedding

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """
        Create embeddings for a list of documents
        """
        response = self.client.embeddings.create(
            model=self.model_name,
            input=texts,
            dimensions=self.dimensions
        )
        return [d.embedding for d in response.data]

@st.cache_resource
def get_openai_embedding_model():
    return OpenAIEmbeddingModel(model_name="text-embedding-3-small", dimensions=1024)

openai_embedding_model = get_openai_embedding_model()
