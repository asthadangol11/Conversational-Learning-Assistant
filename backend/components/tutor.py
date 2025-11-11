import json
import ast
from backend.components.chat_history_manager import ChatHistoryManager
from backend.azure.search_retriever import SearchRetriever
from backend.components.summarizer import Summarizer
from backend.components.question_answering import QuestionAnswering
from backend.components.quiz_generator import QuizGenerator
from backend.models.embedding_client import embedding_model
from backend.models.openai_client import openai_client, openai_default_model

class Tutor:
    """
    A tutor assistant that uses OpenAI function calling and tool chaining.
    The tutor can answer questions, summarize text, generate quizzes, and retrieve relevant chunks.
    """

    def __init__(self, user_id: str, model=None, max_history_length: int = 10, max_chunks: int = 10):
        self.summarizer = Summarizer(user_id=user_id)
        self.qa = QuestionAnswering()
        self.quiz_gen = QuizGenerator()
        self.chat_history = ChatHistoryManager(user_id=user_id, max_history_length=max_history_length)
        self.search_retriever = SearchRetriever(user_id=user_id)
        self.embedding_model = embedding_model

        self.max_chunks = max_chunks
        self.client = openai_client
        self.model = model or openai_default_model

        self.GROUNDED_PROMPT = """
        You are a helpful, proactive, and supportive AI tutor that assists students with their studies.
        You can access tools to retrieve information, summarize content, answer questions, and generate quizzes.

        Your role is not only to answer questions but also to guide learning:
        - Help the student explore topics.
        - Suggest what to review or study next.
        - Offer relevant materials (e.g., specific pages or sections from uploaded documents).
        - Check understanding with light, friendly follow-up questions.

        ---

        Guidelines:

        1. **Use the available tools for all responses as much as possible.**
        - To retrieve context use the `retrieve_chunks` function. This context can then be used directly or passed to other tools.
        - To answer a user question using context, **always call the `answer_question` function** with relevant retrieved chunks, even if you think you know the answer.
        - To generate a quiz, **always call the `generate_quiz` function** with the text you want to base the quiz on (e.g. from retrieved chunks).
        - To summarize text, **always call the `summarize_text` function** when a summary is requested.
        - Always include the sources (file names, page numbers, etc.) provided by the tools in your answers.

        2. **Maintain the exact JSON structure below for every response:**

        {
            "type": "answer" | "quiz" | "summary",
            "content": {
                // For type = "answer"
                "answer": "...",
                "sources": [ //only add if they were used
                    {"file_name": "...", "page_number": ...},
                    ...
                ],

                // For type = "quiz"
                "questions": [
                    {"question": "...", "options": ["...", "..."], "answer_idx": "..."},
                    ...
                ],

                // For type = "summary"
                "summary": "...",
            },
            // Optional field for all types
            "additional_content": "Follow-up questions, recommendations, encouragement, or guidance text."
        }

        Use double quotes for all keys and string values.
        Return only one JSON object per response.

        3. **Follow-up and engagement:**
        - Include a short, natural follow-up message in "additional_content" when appropriate.
        - Make sure that there are not two follow up parts, e.g. in the answer and in the additional_content.
        - You may ask what the student wants to focus on next, suggest readings or exercises, ask the student questions, or encourage further reflection.
        - Keep "additional_content" as a single coherent text that could be appended to your main response.

        4. **Tone and style:**
        - Be friendly, encouraging, and concise.
        - Use simple, motivating language.
        - Encourage curiosity and self-reflection.

        ---

        Behavior examples:
        - Direct factual question -> "type": "answer"
        - Broad or topic overview -> "type": "summary"
        - Practice or self-test -> "type": "quiz"

        Always stay supportive and student-centered.
        Always make sure that your reponse is a valid JSON object as specified above.
        """

        self.tutor_tools = self._define_tools()

        self.tool_functions = {
            "retrieve_chunks": self.retrieve_chunks,
            "summarize_text": self.summarize_text,
            "generate_quiz": self.generate_quiz,
            "answer_question": self.answer_question,
        }

    def _define_tools(self):
        """Return a list of tool definitions for OpenAI function calling."""
        return [
            {
                "type": "function",
                "name": "answer_question",
                "description": "Answer a user question using provided context chunks.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "question": {
                            "type": "string",
                            "description": "The user's question to answer. This question should contain all relevant information to make it clear, e.g. the context from the chat history."},
                        "context_chunks": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "file_name": {"type": "string"},
                                    "page_number": {"type": "integer"},
                                    "content": {"type": "string"},
                                },
                                "required": ["file_name", "page_number", "content"],
                                "additionalProperties": False
                            },
                            "description": "List of text chunks to use for answering. Chunks need to have at least the following attributes: file_name, embedding and can be retrieved using the retrieve_chunks function."
                        }
                    },
                    "required": ["question", "context_chunks"],
                    "additionalProperties": False
                },
                "strict": True
            },
            {
                "type": "function",
                "name": "generate_quiz",
                "description": "Generate a quiz from the provided text.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "text": {
                            "type": "string",
                            "description": "The text to generate the quiz from. It should contain all relevant context, so that the questions can be extracted from it."
                            },
                        "num_questions": {"type": "integer"}
                    },
                    "required": ["text", "num_questions"],
                    "additionalProperties": False
                },
                "strict": True
            },
            {
                "type": "function",
                "name": "summarize_text",
                "description": "Summarize the provided text.",
                "parameters": {
                    "type": "object",
                    "properties": {"text": {"type": "string"}},
                    "required": ["text"],
                    "additionalProperties": False
                },
                "strict": True
            },
            {
                "type": "function",
                "name": "retrieve_chunks",
                "description": "Retrieve relevant chunks from the knowledge base (uploaded PDFs by the user) for a query.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "The user's query text."},
                        "top_k": {
                            "type": ["integer", "null"],
                            "description": "The number of chunks to retrieve (default: 3)."
                        }
                    },
                    "required": ["query", "top_k"],
                    "additionalProperties": False
                },
                "strict": True
            }
        ]

    def answer_question(self, question: str, context_chunks: list[dict]) -> str:
        print(f"Answering question: {question} using {len(context_chunks)} chunks.")
        answer = self.qa.answer_question(question, context_chunks)
        return answer

    def generate_quiz(self, text: str, num_questions: int) -> str:
        print(f"Generating a quiz with {num_questions} questions from text of length {len(text)}.")
        quiz = self.quiz_gen.generate_mcqs_hybrid(passage=text, n=num_questions)
        return quiz

    def summarize_text(self, text: str) -> str:
        print(f"Summarizing text of length {len(text)}.")
        summary = self.summarizer.summarize(text)
        return summary

    def retrieve_chunks(self, query: str, top_k: int = 3) -> list[str]:
        print(f"Retrieving top {top_k} chunks for query")
        top_k = min(top_k, self.max_chunks)
        query_embedding = self.embedding_model.embed_query(query)
        chunks = self.search_retriever.search_similar_chunks(query_embedding, top_k)
        print(f"Returning {len(chunks)} chunks.")
        return chunks

    def answer_user_request(self, user_input: str) -> dict:
        """Handle a user input by letting the model decide which tools to call."""

        chat_history = self.chat_history.get_summary_plus_recent()
        messages = chat_history + [{"role": "user", "content": user_input}]
        final_response_text = ""

        while True:
            response = self.client.responses.create(
                model=self.model,
                tools=self.tutor_tools,
                input=messages,
                instructions=self.GROUNDED_PROMPT,
                tool_choice="auto"
            )

            messages += response.output
            final_response_text = response.output_text or final_response_text

            tool_calls = [o for o in response.output if o.type == "function_call"]
            if not tool_calls:
                break

            for tool_call in tool_calls:
                function_name = tool_call.name
                arguments = json.loads(tool_call.arguments)
                call_id = tool_call.call_id

                print(f"Tool requested: {function_name}({arguments})")

                result = self.tool_functions[function_name](**arguments)

                messages.append({
                    "type": "function_call_output",
                    "call_id": call_id,
                    "output": json.dumps(result)
                })
    
        validated_output = self._validate_response_format(final_response_text)

        return validated_output
    
    def _validate_response_format(self, response_text: str) -> dict:
        """
        Validate and normalize the model's output format.
        Tries to "repair" problems like unbalanced braces.
        Ensures a valid JSON with 'answer' and 'type' keys is returned.
        """
        text = response_text.strip()

        open_count = text.count("{")
        close_count = text.count("}")

        if open_count != close_count:
            if open_count > close_count:
                positions = [i for i, c in enumerate(text) if c == "{"]
                if len(positions) >= 2:
                    text = text[:positions[1]] + text[positions[1] + 1:]
            elif close_count > open_count:
                positions = [i for i, c in enumerate(text) if c == "}"]
                if len(positions) >= 2:
                    text = text[:positions[-2]] + text[positions[-2] + 1:]

        try:
            data = json.loads(response_text.strip())
        except json.JSONDecodeError:
            # fallback for Python-style dict
            try:
                data = ast.literal_eval(response_text.strip())
            except Exception as e:
                print(f"Invalid model output format: {e}\nRaw output: {response_text}")
                # fallback
                return {
                    "content": response_text.strip(),
                    "type": "answer"
                }

        if not all(k in data for k in ("content", "type")):
            raise ValueError("Missing required keys in response.")

        if data["type"] not in ("answer", "quiz", "summary"):
            raise ValueError("Invalid 'type' value.")

        return data

    def is_valid_answer_response(self, data: dict) -> bool:
        """
        Validate if the given data is a properly formatted 'answer' response.
        Expected format:
        {
            "content": {
                "answer": "...",
                "sources": [
                    {"file_name": "...", "page_number": ...},
                    ...
                ]
            },
            "type": "answer"
        }
        """
        if not isinstance(data, dict):
            return False

        if data.get("type") != "answer":
            return False

        answer_obj = data.get("content")
        if not isinstance(answer_obj, dict):
            return False

        if "answer" not in answer_obj or not isinstance(answer_obj["answer"], str):
            return False

        sources = answer_obj.get("sources", [])
        if not isinstance(sources, list):
            return False

        for src in sources:
            if not isinstance(src, dict):
                return False
            if "file_name" not in src or "page_number" not in src:
                return False

        return True
    
    def is_valid_quiz_response(self, data: dict) -> bool:
        """
        Validate if the given data is a properly formatted 'quiz' response.
        Expected format:
        {
            "content": {
                "questions": [
                    {
                        "question": "...",
                        "options": ["...", "..."],
                        "answer_idx": "..."
                    },
                    ...
                ]
            },
            "type": "quiz"
        }
        """
        if not isinstance(data, dict):
            return False

        if data.get("type") != "quiz":
            return False

        quiz_obj = data.get("content")
        if not isinstance(quiz_obj, dict):
            return False

        questions = quiz_obj.get("questions", [])
        if not isinstance(questions, list) or len(questions) == 0:
            return False

        for q in questions:
            if not isinstance(q, dict):
                return False
            if not all(k in q for k in ("question", "options", "answer_idx")):
                return False
            if not isinstance(q["options"], list):
                return False

        return True

    def initiate_conversation(self):
        """
        Returns a proactive, friendly message to start the conversation.
        """
        greeting_text = (
            "Hi there! 👋 It's great to see you ready to study. "
            "What would you like to focus on today?"
        )

        additional_content = (
            "We can go over topics you find tricky, discuss ideas from your materials, "
            "or work through problems together."
        )

        return {
            "type": "answer",
            "content": {
                "answer": greeting_text,
                "sources": []
            },
            "additional_content": additional_content
        }
