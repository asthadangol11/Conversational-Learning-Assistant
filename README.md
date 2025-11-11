# Conversational Learning Tutor

Turn dense PDFs into a calm study flow: **get the gist**, **ask questions**, and **practise** all in one place.  
Upload a file once and move smoothly through **Summary → Q&A → Quiz** without leaving the app. If you need a quick reset, play a short game and jump back in.

> Built with **Streamlit**. Runs locally. Modular engines behind the scenes, the workflow stays the same.

---

## ✨ Features

- **Login popup**: lightweight sign-in (no separate profile page in the UI).
- **Tutor**: chat conversation to support studying, gentle suggestions after actions (e.g., after a quiz), kept low-key.
- **Summaries**: one-click overview you can skim in seconds.
- **Chat (Q&A)**: ask in plain language, answers include tiny pointers back to the relevant section.
- **Quizzes**: 8–10 items with explanations.
- **Games**: quick breaks: **Tic-Tac-Toe**, **Hangman**.

---

## 🧭 Quick start

```bash
# 1) Clone and enter
git clone <repo-url>
cd ANLP-AT2-Group5-ConversationalLearningAssistant

# 2) Create a venv (Python 3.10+ recommended)
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 3) Install dependencies
pip install -r requirements.txt

# 4) Set up Azure AI Document Intelligence (Form Recognizer) and Azure AI Search

# 5) Create an .env file to set environment variables (.env-template file can be used) 
#    e.g., export OPENAI_API_KEY=... (Mac/Linux)
#    or    setx OPENAI_API_KEY "..." (Windows PowerShell)

# 6) Run the app
streamlit run app.py
```

Once running, you will see the **Learning Assistant** home screen with a login control on the right. Sign in (or register) and use the sidebar or the “Jump in” links to visit **Summaries**, **Chat**, **Quizzes**, **Tutor**, or **Games**.

---
## 0) ⌨️ Sign in

1. Click **Sign in / Register** (top-right).  
2. Create an account or log in.  
3. You can now access all pages and your work can be kept separate per user.

**Tip:** There’s no separate Profile page, the sign-in popup keeps things simple.

---

## 1) 📄 Resources 

**Purpose:** Bring your PDF(s) into the app once; reuse them across Summary, Q&A, and Quizzes.

### Getting ready
1. Open **Resources**.  
2. **Upload** a PDF (we'll clean it).  
3. Your uploaded docs will appear in dropdowns on other pages.

**Tips**
- Prefer a clean, text-based PDF for best results.  
- If you don’t see a file elsewhere, return to **Resources** and confirm it is uploaded.

---

## 2) 📝 Summaries 

**What it does:** Produces a clean overview you can skim in seconds.

### Steps
1. Open **Summaries**.  
2. Choose a document from the dropdown.  
3. Click **Summarise**.  

**Good to know**
- Use the Summary as a launchpad for Q&A and Quizzes.  
- You can copy or save the text for revision notes.

---

## 3) 👩‍💻 Chat (Q&A) 

**What it does:** Lets you ask natural questions; answers include small pointers back to the right section.

### Steps
1. Open **Chat (Q&A)**.
2. Ask a question just as you'd say it (e.g., “What’s the main claim in section 3?”).  
3. Read the answer and follow the tiny pointer to the source if needed.

**Tips**
- If a question is too broad, try narrowing it: specify a section, table, or topic.  
- Use Q&A after the Summary to clarify the tricky bits before you quiz.

---

## 4) 📝 Quizzes 

**What it does:** Generates **10** MCQs (each with 4 options, 1 correct answer, and a short explanation).

### Getting ready
1. Sign in.  
2. Go to **Resources** and upload your PDF(s).  
3. Open **Quizzes**.  
4. Choose a PDF (or paste a paragraph if the page allows free-text input).  
5. Click **Generate Quiz**.

### Answering & results
1. Choose **Viewing mode**:  
   - **One-by-one** (focus on a single question), or  
   - **All at once** (see all 10 together).  
2. Answer the questions and click **Submit**.  
3. After submission you’ll see:  
   - **Score** out of 10.  
   - **Explanations** for each question (review what you missed and why).  
   - **Follow-ups** based on performance (e.g., retake or pick another doc).  

**Tips**
- If your PDF isn’t in the dropdown, re-check **Resources**.  
- Export options (e.g., CSV/PDF) help you share or print your set.

---

## 5) 👩‍🏫 Tutor 

**What it does:** Helps you study and understand lecture contents, offers low-key prompts after tasks (e.g., after a quiz).

### Examples
- “Two quick follow-ups?”  
- “Want a short recap?”  
- “Need a two-minute break?” (links to Games)

**Note:** Tutor is kept light in this build.

---

## 6) 🎮 Games 

**What it does:** Quick mini-games to reset your focus without leaving the app.

### Available games
- **Tic-Tac-Toe** — human vs. computer, simple scoreboard.  
- **Hangman** — on-screen keyboard; reveal/reset options.

**When to use**
- After a long read, or between a Summary and a Quiz.  
- Keep it to a couple of minutes, then jump back into Q&A or a micro-review.

---

## Viewing Modes & Progress

- **One-by-one** and **All at once** are available on Quizzes.  
- Progress indicators show how many questions you’ve answered and how many remain.  

---

## Troubleshooting & Tips

- **Don’t see your file?** Upload it first in **Resources**.  
- **Long/scanned PDFs feel slow?** Try a cleaner, text-based version when possible.  
- **Need clarity before quizzing?** Use **Summary** and **Q&A** to refine your understanding first.  
- **Short practice beats long marathons.** Start with a 10-question Quiz, review the explanations, and only then extend if needed.  

---

## A Simple Study Loop to Follow

1. **Upload** your PDF in **Resources**.  
2. **Summarise** to get the lay of the land.  
3. **Ask** 1–3 targeted questions in **Chat**.  
4. **Quiz** yourself with a 10-item set and read the explanations.  
5. (Optional) **Break** with a quick game, then do a short **recap** or a second mini-quiz.

## 🔐 Environment variables

Set only what you need. The app is modular and will gracefully skip features that don’t have keys configured.

**Core (highly recommended)**
- `OPENAI_API_KEY` - for Q&A and optional summarisation/embeddings.
- `GEMINI_API_KEY` - for quiz generation with Gemini.

**Optional (documents & retrieval)**
- `AZURE_COG_SEARCH_ENDPOINT`  
- `AZURE_COG_SEARCH_KEY`  
- `AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT`  
- `AZURE_DOCUMENT_INTELLIGENCE_KEY`

> Tip: Create a `.env` file at the project root and load it in your shell, or use your OS keychain/secrets manager.


---

## 📁 Project structure

```
.
├─ app.py
├─ requirements.txt
├─ README.md
├─ .gitignore
├─ .env-template
├─ backend/
│  ├─ auth.py
│  ├─ user_store.py
│  ├─ azure/
│  │  ├─ azure_client.py
│  │  ├─ search_index_utils.py
│  │  └─ search_retriever.py
│  ├─ components/
│  │  ├─ chat_history_manager.py
│  │  ├─ markdown_helper.py
│  │  ├─ pdf_processor.py
│  │  ├─ question_answering.py
│  │  ├─ quiz_generator.py
│  │  ├─ summarizer.py
│  │  └─ tutor.py
│  └─ models/
│     ├─ embedding_client.py
│     ├─ gemini_client.py
│     ├─ openai_client.py
│     ├─ openai_embedding_model.py
│     ├─ pad_cloze.py
│     └─ summary_models.py
├─ frontend/
│  ├─ quiz_component.py
│  └─ tutor_quiz.py
└─ pages/
   ├─ 0_Resources.py
   ├─ 1_Tutor.py
   ├─ 2_Summarizer.py
   ├─ 3_Question_Answering.py
   ├─ 4_Quizzes.py
   └─ 6_Games.py
```

---

## 🙌 Acknowledgements

36118 — Applied Natural Language Processing, MDSI - University of Technology Sydney.  

