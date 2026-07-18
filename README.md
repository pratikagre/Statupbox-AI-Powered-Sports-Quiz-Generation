# 🏆 Statupbox AI-Powered Sports Quiz Generation Agent

A production-ready, interactive, and factually grounded web application built with Python and Streamlit. This application uses Retrieval-Augmented Generation (RAG) to compile quizzes. It queries historic records from a local vector database (**ChromaDB**) and crawls live tournament updates from the internet (**DuckDuckGo Search**) to ground questions created by an LLM (supporting **Google Gemini** or **OpenAI**).

---

## 🚀 Quick Start Guide

### 1. Prerequisites
- **Python 3.9, 3.10, or 3.11** (recommended to avoid compilation issues with older C-libraries on Python 3.12+)
- A **Google Gemini API Key** or **OpenAI API Key**

### 2. Setup virtual environment and dependencies
Navigate to your project folder and run:

```bash
# Create a virtual environment
python -m venv venv

# Activate the virtual environment
# On Windows (Command Prompt or PowerShell):
venv\Scripts\activate

# On macOS/Linux:
source venv/bin/activate

# Upgrade pip
pip install --upgrade pip

# Install dependencies
pip install -r requirements.txt
```

### 3. Add API Credentials
Open the `.env` file in the root folder and add your key:
```env
GEMINI_API_KEY=AIzaSy...
# OR
OPENAI_API_KEY=sk-proj-...
```

### 4. Run the Streamlit Dashboard
Launch the web interface by running:
```bash
streamlit run app.py
```
This opens the browser automatically to the dashboard (default is `http://localhost:8501`).

---

## 🛠️ Architecture & RAG Pipeline

```
[User Input: Sport, Difficulty]
             │
             ▼
 ┌───────────────────────┐
 │   Sports Quiz Agent   │ ─► 1. Query ChromaDB with metadata filter (Historic)
 └───────────────────────┘ ─► 2. Query DuckDuckGo web search (Live results)
             │
             ▼
 ┌───────────────────────┐
 │   Blended Context     │ (Combines DB + Live snippets)
 └───────────────────────┘
             │
             ▼
 ┌───────────────────────┐
 │   LLM API call        │ (Instructs OpenAI/Gemini with strict context constraints)
 └───────────────────────┘
             │
             ▼
 ┌───────────────────────┐
 │  Interactive UI /     │ (Renders questions as option cards with explanations,
 │  Copyable Socials     │  and copies formatted plain text to clipboard)
 └───────────────────────┘
```

- **Local Vector Database (`src/database.py`)**: Populates and queries local historic records stored inside `data/sports_facts.json` using sentence-transformer embeddings in ChromaDB.
- **Web Search Engine (`src/search.py`)**: Crawls DuckDuckGo on-the-fly for latest sports tournaments and championships.
- **Generator (`src/generator.py`)**: Constructs system instructions restricting LLM hallucination and requests JSON schema completions from Google Gemini or OpenAI.

---

## 🐞 Troubleshooting

- **ChromaDB SQLite Issues**: If your version of python sqlite3 throws compatibility errors:
  `pysqlite3-binary` has been included in the dependencies. The database initializer will automatically swap Python's default sqlite3 library with `pysqlite3` to avoid runtime compatibility issues.
- **Web search block**: DuckDuckGo search API may occasionally experience rate-limiting issues on shared networks. The application handles search connection issues gracefully by fallback context reporting without crashing the generator.
