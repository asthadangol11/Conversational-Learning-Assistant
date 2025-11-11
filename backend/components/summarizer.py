import re
import unicodedata
from backend.azure.search_retriever import SearchRetriever
from backend.models.openai_client import openai_client, openai_default_model
from backend.models.summary_models import summary_tokenizer, local_summarizer


class Summarizer:
    def __init__(self, user_id: str):
        # Azure retriever
        self.retriever = SearchRetriever(user_id=user_id)

        # Tokenizer and local model (DistilBART)
        self.encoding = summary_tokenizer
        self.local_summarizer = local_summarizer

        # OpenAI client (GPT)
        self.gpt_client = openai_client

    # TEXT CLEANING
    def _clean_text(self, text: str) -> str:
        """Fix PDF extraction artifacts, normalize unicode, and collapse whitespace."""
        if not text:
            return text

        t = unicodedata.normalize("NFKC", text)
        replacements = {
            "ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl",
            "–": "-", "—": "-", "−": "-",
            "e1ect": "effect", "eOect": "effect", "eOective": "effective",
            "suOer": "suffer", "suOering": "suffering",
        }
        for bad, good in replacements.items():
            t = t.replace(bad, good)
        t = re.sub(r'(\w)O(\w)', r'\1f\2', t)
        t = re.sub(r'[ \t]+', ' ', t)
        t = re.sub(r'\n\s*\n+', '\n\n', t).strip()
        return t

    # CHUNKING
    def chunk_text(self, text, max_tokens=500):
        """Split text into manageable chunks based on token length."""
        tokens = self.encoding.encode(text)
        chunks = []
        for i in range(0, len(tokens), max_tokens):
            chunk_tokens = tokens[i:i + max_tokens]
            chunk_text = self.encoding.decode(chunk_tokens)
            chunks.append(chunk_text)
        return chunks

    # MODEL BACKENDS
    def summarize_with_distilbart(self, text):
        """Summarize using DistilBART with chunking."""
        chunks = self.chunk_text(text)
        summaries = []
        for chunk in chunks:
            result = self.local_summarizer(
                chunk,
                max_length=200,
                min_length=80,
                do_sample=False
            )[0]["summary_text"]
            summaries.append(result)
        if len(summaries) > 1:
            merged = " ".join(summaries)
            final = self.local_summarizer(
                merged,
                max_length=400,
                min_length=150,
                do_sample=False
            )[0]["summary_text"]
            return final
        return summaries[0]

    def summarize_with_gpt(self, text):
        """Summarize using GPT-4o-mini for long documents."""
        if not self.gpt_client:
            raise ValueError("GPT client not initialized. Check API key.")
        response = self.gpt_client.chat.completions.create(
            model=openai_default_model,
            messages=[
                {"role": "system", "content": "You are an academic summarization assistant."},
                {"role": "user", "content": f"Summarize the following text clearly and concisely:\n{text}"}
            ],
            max_tokens=800,
            temperature=0.3
        )
        return response.choices[0].message.content.strip()

    # CORE SUMMARIZATION 
    def summarize(self, text: str) -> str:
        """Smart summarization: DistilBART for short, GPT for long text, with fallback."""
        if not text or not text.strip():
            return "No text provided to summarize."
        text = self._clean_text(text)
        token_count = len(self.encoding.encode(text))
        if token_count > 1000 and self.gpt_client:
            try:
                return self.summarize_with_gpt(text)
            except Exception as e:
                print(f"⚠️ GPT summarization failed. Falling back to DistilBART. Error: {e}")
                return self.summarize_with_distilbart(text)
        else:
            return self.summarize_with_distilbart(text)

    def summarize_file(self, file_name: str) -> str:
        """Retrieve all chunks for a file, combine them, and summarize."""
        chunks = self.retriever.get_chunks_by_file(file_name)
        if not chunks:
            return f"No chunks found for file '{file_name}'."
        chunks_sorted = sorted(chunks, key=lambda x: x["chunk_index"])
        combined_text = "\n".join(chunk["content"] for chunk in chunks_sorted)
        summary = self.summarize(combined_text)
        return summary
