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

# --- LLM (Google AI Studio - Gemini via OpenAI-compatible endpoint) ----------
# Google's Gemini models are exposed through an OpenAI-compatible API, so the
# OpenAI Python SDK works as-is by just changing the base URL.
# Free tier: 15 requests/min, 1500/day on gemini-2.5-flash. Reliable.
# Get a free key at https://aistudio.google.com/app/apikey
OPENROUTER_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
MODEL_NAME = "gemini-2.5-flash"

# Kept for backward compatibility (ignored by Google's endpoint).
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
