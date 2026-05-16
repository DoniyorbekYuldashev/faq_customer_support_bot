---
title: AutoCare Support Assistant
emoji: 🛠️
colorFrom: blue
colorTo: indigo
sdk: streamlit
sdk_version: 1.40.0
app_file: app.py
pinned: false
---

# AutoCare Solutions — RAG Customer Support Assistant

A customer support solution that answers questions from a document knowledge
base (with source citations) and raises support tickets when it can't help.
Built for **Capstone Project 1 — RAG**.

## What it does

- **Web chat** — users ask questions and get answers grounded in the company's
  documents.
- **Citations** — every answer from the knowledge base cites the source file
  name and page number.
- **Support tickets** — if the answer isn't found, or the user asks, the
  assistant collects the user's name, email, a summary and a description, and
  files a ticket as a **GitHub issue**.
- **Conversation memory** — the full chat history is kept in context.
- **Company awareness** — the assistant knows the company name and contact
  details (see `config.py`).

## How it works

```
data/documents/*  ──►  ingest.py  ──►  ChromaDB (vector store)
                       (PyMuPDF + chunking + sentence-transformers embeddings)

user ──► Streamlit (app.py) ──► agent.py ──► Qwen 3 (via OpenRouter)
                                              │   tool: search_knowledge_base
                                              └── tool: create_support_ticket ──► GitHub Issues
```

The agent uses **function calling**: the LLM itself decides when to search the
knowledge base and when to create a ticket.

## Tech stack

| Part            | Choice                                              |
|-----------------|-----------------------------------------------------|
| Language        | Python 3.11                                         |
| LLM             | **Qwen 3 32B** via **OpenRouter** (free tier)       |
| LLM SDK         | `openai` (OpenAI-compatible client)                 |
| Embeddings      | `sentence-transformers` (`all-MiniLM-L6-v2`, local) |
| Vector store    | ChromaDB (persistent, on disk)                      |
| PDF parsing     | PyMuPDF                                             |
| Issue tracking  | GitHub Issues (`PyGithub`)                          |
| Web UI          | Streamlit                                           |
| Deployment      | HuggingFace Spaces (also: Streamlit Community Cloud)|

## Project layout

```
Capstone_Project1/
├── app.py                  # Streamlit web chat UI
├── config.py               # settings, company identity, credentials
├── requirements.txt        # Python dependencies
├── .python-version         # Python version (3.11)
├── .env.example            # template for secrets — copy to .env
├── src/
│   ├── ingest.py           # build the vector index from data/documents
│   ├── vectorstore.py      # similarity search over the index
│   ├── tools.py            # function-calling tool schemas + dispatch
│   ├── github_client.py    # create support tickets as GitHub issues
│   └── agent.py            # OpenRouter tool-use loop + system prompt
└── data/
    └── documents/          # source documents (PDF / txt / md) go here
```

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Get an OpenRouter API key (free)

OpenRouter gives free access to many open models, including Qwen 3.

1. Go to <https://openrouter.ai/>.
2. Click **Sign in** and log in with Google or GitHub (no credit card needed
   for the free tier).
3. Click your profile icon → **Keys** → **Create Key**.
4. Name it (e.g. `capstone`) and click create.
5. **Copy the key immediately** (starts with `sk-or-...`) — you only see it once.

### 3. Get a GitHub token for support tickets

1. Create a new repo to hold support tickets (e.g. `autocare-support-tickets`).
2. Go to <https://github.com/settings/personal-access-tokens/new>.
3. Create a **fine-grained** token with:
   - Repository access: only the tickets repo
   - Permission: **Issues — Read and write**
4. Copy the token (starts with `github_pat_...`).

### 4. Configure secrets

```bash
cp .env.example .env
```

Edit `.env` and fill in:

- `OPENROUTER_API_KEY` — your OpenRouter key from step 2.
- `GITHUB_TOKEN` — your GitHub token from step 3.
- `GITHUB_REPO` — the tickets repo, as `owner/repo` (e.g. `you/autocare-support-tickets`).

### 5. Add documents

Put your documents in `data/documents/`. The folder already includes
`company_faq.md`. You need to add **two PDFs**, at least one with **400+
pages** (a vehicle owner's manual works well). See
`data/documents/README.md` for details.

### 6. Build the knowledge base index

```bash
python -m src.ingest
```

(The app also does this automatically on first launch.)

### 7. Run the app

```bash
streamlit run app.py
```

Opens at <http://localhost:8501>.

## Deployment

### Option A: HuggingFace Spaces (required by the capstone brief)

The YAML block at the top of this README configures the Space automatically.

1. Create a new Space at <https://huggingface.co/new-space>.
2. Choose **Streamlit** as the SDK and the free hardware tier.
3. Push this repository to the Space's git remote (or upload via the web UI).
4. In **Settings → Variables and secrets**, add three **secrets**:
   - `OPENROUTER_API_KEY`
   - `GITHUB_TOKEN`
   - `GITHUB_REPO`
5. Make sure `data/documents/` (including your PDFs) is committed — the Space
   builds the index on startup.
6. The Space builds automatically and gives you a public URL.

### Option B: Streamlit Community Cloud

1. Push the project to a public GitHub repo.
2. Go to <https://share.streamlit.io/> and sign in with GitHub.
3. Click **New app**, pick the repo, set the main file to `app.py`.
4. Open the app's **⋮ → Settings → Secrets** and paste:
   ```toml
   OPENROUTER_API_KEY = "sk-or-..."
   GITHUB_TOKEN = "github_pat_..."
   GITHUB_REPO = "your-username/autocare-support-tickets"
   ```
5. Click **Deploy**.

Streamlit Cloud reads `requirements.txt` and `.python-version` automatically,
so no extra config is needed.

## Configuration notes

- The model is set by `MODEL_NAME` in `config.py`. To try a different free
  Qwen variant (e.g. `qwen/qwen3-235b-a22b:free`) or another OpenRouter model,
  just change that string.
- Browse free models at <https://openrouter.ai/models?max_price=0>.
- The free tier is rate-limited (~20 requests/minute, daily caps). For a demo
  this is plenty; if you hit limits, fall back to another `:free` model.
