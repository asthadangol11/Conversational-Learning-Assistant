import json
from backend.models.embedding_client import embedding_model
from backend.models.openai_client import openai_client, openai_default_model

class QuestionAnswering:
    def __init__(self, model_name: str = None):
        self.embedding_model = embedding_model
        self.client = openai_client
        self.model_name = model_name or openai_default_model

    def embed_question(self, question: str):
        """
        Return the embedding vector for the input question.
        """
        return self.embedding_model.embed_query(question)

    def answer_question(self, question: str, context_chunks: list[dict]) -> dict:
        """
        Use the OpenAI API to answer the question based on provided context.
        The model returns JSON with:
        - "answer": string
        - "sources": list of the sources from the chunks that were used for the answer (file name and page number)
        """

        if not context_chunks:
            return {
                "answer": "No context available to answer the question.",
                "used_chunks": []
            }

        labeled_context = ""
        for i, chunk in enumerate(context_chunks):
            file_name = chunk.get("file_name", "unknown file")
            page_number = chunk.get("page_number", "unknown page")
            content = chunk.get("content", "")
            labeled_context += (
                f"\n\n[Chunk {i}] (Source: {file_name}, page {page_number})\n{content}"
            )

        system_prompt = (
            "You are a helpful study assistant. "
            "Use only the provided context to answer the question. "
            "If you cannot find the answer in the provided context, say that you couldn't find the answer in the provided context. Never come up with the answer yourself."
            "Return your response strictly in valid JSON format with the following structure:\n\n"
            "{\n"
            '  "answer": "your concise answer here",\n'
            '  "used_chunks": [list of chunk indices that were most relevant],\n'
            "}\n\n"
            "Do not include anything else outside of this JSON."
        )

        user_message = (
            f"Context:\n{labeled_context}\n\n"
            f"Question: {question}\n\n"
            "Return your answer in JSON as described above."
        )

        response = self.client.responses.create(
            model=self.model_name,
            input=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
        )

        model_output = response.output_text.strip()

        try:
            parsed = json.loads(model_output)
        except json.JSONDecodeError:
            # fallback if the model didn't produce valid JSON
            parsed = {
                "answer": model_output,
                "used_chunks": []
           }

        used_chunks = parsed.get("used_chunks", [])
        used_sources = []
        for i in used_chunks:
            if 0 <= i < len(context_chunks):
                used_sources.append({
                    "file_name": context_chunks[i].get("file_name", "unknown file"),
                    "page_number": context_chunks[i].get("page_number", "unknown page")
                })

        parsed["sources"] = used_sources

        return parsed
