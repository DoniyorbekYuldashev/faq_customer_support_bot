"""
Central configuration for the AutoCare Solutions support assistant.

All tunable settings, paths, the company identity, and API credentials live here
so the rest of the codebase can simply `import config`.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

# Load variables from a local .env file (if present) into the environment.
load_dotenv()

# --- Paths -------------------------------------------------------------------
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data" / "documents"   # put source PDFs / docs here
CHROMA_DIR = BASE_DIR / "chroma_db"          # persistent vector store location

# --- Company identity --------------------------------------------------------
# The assistant is given this information in its system prompt so it "knows"
# which company it works for and how customers can reach a human.
COMPANY = {
    "name": "AutoCare Solutions",
    "description": (
        "AutoCare Solutions is a vehicle support company that helps car owners "
        "with maintenance, troubleshooting, warranty questions, and general "
        "product information for the vehicles we support."
    ),
    "support_email": "support@autocare-solutions.example.com",
    "support_phone": "+1 (800) 555-0199",
    "hours": "Monday to Friday, 9:00am - 6:00pm EST",
}

# --- LLM (OpenRouter, OpenAI-compatible API) ---------------------------------
# OpenRouter exposes many models behind one OpenAI-compatible endpoint. The
# free tier `:free` variants are rate-limited but cost nothing.
# Browse free models at https://openrouter.ai/models?max_price=0
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
MODEL_NAME = "meta-llama/llama-3.3-70b-instruct:free"

# Optional headers OpenRouter recommends for free-tier traffic (used for
# attribution on their leaderboard - safe to leave as-is).
OPENROUTER_REFERER = "https://github.com/your-username/autocare-support"
OPENROUTER_TITLE = "AutoCare Support Assistant"

# Local sentence-transformers embedding model (downloaded automatically,
# runs on CPU, no API key required).
EMBEDDING_MODEL = "all-MiniLM-L6-v2"

MAX_TOKENS = 1024

# --- Chunking ----------------------------------------------------------------
CHUNK_SIZE = 1000      # characters per chunk
CHUNK_OVERLAP = 150    # characters of overlap between consecutive chunks

# --- Retrieval ---------------------------------------------------------------
TOP_K = 5              # number of chunks returned per knowledge-base search

# --- Credentials (loaded from environment / .env) ----------------------------
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
GITHUB_REPO = os.getenv("GITHUB_REPO")
