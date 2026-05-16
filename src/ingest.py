"""
Ingestion pipeline.

Reads documents from `data/documents/`, extracts text page by page,
splits it into overlapping chunks (keeping the source file name and page
number on every chunk), embeds the chunks with a local sentence-transformers
model, and stores everything in a persistent ChromaDB collection.

Two entry points:
- build_index()       (re)build the index from every file on disk
- add_document(path)  add or replace a single file in the existing index

Run directly to rebuild the full index from scratch:

    python -m src.ingest
"""
import uuid
from pathlib import Path

import fitz  # PyMuPDF
import chromadb
from sentence_transformers import SentenceTransformer

import config

COLLECTION_NAME = "knowledge_base"
SUPPORTED_TEXT = {".txt", ".md"}

_embedding_model = None


def _get_embedding_model():
    """Lazy-load the embedding model once per process."""
    global _embedding_model
    if _embedding_model is None:
        _embedding_model = SentenceTransformer(config.EMBEDDING_MODEL)
    return _embedding_model


def _get_or_create_collection():
    client = chromadb.PersistentClient(path=str(config.CHROMA_DIR))
    try:
        return client.get_collection(COLLECTION_NAME)
    except Exception:
        return client.create_collection(COLLECTION_NAME)


def extract_pdf_pages(pdf_path):
    """Return a list of (page_number, text) tuples for a PDF (1-indexed pages)."""
    doc = fitz.open(pdf_path)
    pages = []
    for index, page in enumerate(doc):
        text = page.get_text("text")
        if text and text.strip():
            pages.append((index + 1, text))
    doc.close()
    return pages


def extract_text_file(path):
    """Return a single (page_number, text) tuple for a plain text / markdown file."""
    text = Path(path).read_text(encoding="utf-8", errors="ignore")
    return [(1, text)]


def chunk_text(text, chunk_size=config.CHUNK_SIZE, overlap=config.CHUNK_OVERLAP):
    """Split text into overlapping chunks, trying not to cut words in half."""
    text = text.strip()
    if not text:
        return []

    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]

        if end < len(text):
            last_space = chunk.rfind(" ")
            if last_space > chunk_size * 0.5:
                chunk = chunk[:last_space]
                end = start + last_space

        cleaned = chunk.strip()
        if cleaned:
            chunks.append(cleaned)

        start = max(end - overlap, start + 1)

    return chunks


def _extract_pages(path):
    """Dispatch to the right extractor based on file extension."""
    suffix = Path(path).suffix.lower()
    if suffix == ".pdf":
        return extract_pdf_pages(path)
    if suffix in SUPPORTED_TEXT:
        return extract_text_file(path)
    raise ValueError(f"Unsupported file type: {suffix}")


def load_documents():
    """Yield (filename, page_number, chunk_text) for every chunk in every doc."""
    if not config.DATA_DIR.exists():
        config.DATA_DIR.mkdir(parents=True, exist_ok=True)

    files = sorted(
        p for p in config.DATA_DIR.iterdir()
        if p.is_file() and not p.name.startswith(".")
    )

    for path in files:
        suffix = path.suffix.lower()
        if suffix != ".pdf" and suffix not in SUPPORTED_TEXT:
            print(f"  Skipping unsupported file: {path.name}")
            continue
        try:
            pages = _extract_pages(path)
        except Exception as exc:
            print(f"  Could not read {path.name}: {exc}")
            continue
        print(f"  {path.name}: {len(pages)} page(s) with text")
        for page_number, page_text in pages:
            for chunk in chunk_text(page_text):
                yield path.name, page_number, chunk


def build_index():
    """(Re)build the ChromaDB collection from scratch."""
    print(f"Loading embedding model '{config.EMBEDDING_MODEL}'...")
    model = _get_embedding_model()

    client = chromadb.PersistentClient(path=str(config.CHROMA_DIR))
    try:
        client.delete_collection(COLLECTION_NAME)
    except Exception:
        pass
    collection = client.create_collection(COLLECTION_NAME)

    print(f"Reading documents from {config.DATA_DIR} ...")
    documents, metadatas, ids = [], [], []
    for filename, page_number, chunk in load_documents():
        documents.append(chunk)
        metadatas.append({"source": filename, "page": page_number})
        ids.append(str(uuid.uuid4()))

    if not documents:
        print(
            "No documents found. Add PDF / .txt / .md files to "
            f"{config.DATA_DIR} and run this script again."
        )
        return

    print(f"Embedding {len(documents)} chunk(s)...")
    embeddings = model.encode(documents, show_progress_bar=True, batch_size=64).tolist()

    print("Writing to the vector store...")
    batch = 500
    for start in range(0, len(documents), batch):
        end = start + batch
        collection.add(
            documents=documents[start:end],
            embeddings=embeddings[start:end],
            metadatas=metadatas[start:end],
            ids=ids[start:end],
        )

    print(f"Done. Indexed {len(documents)} chunk(s) into {config.CHROMA_DIR}")


def add_document(path):
    """
    Add or replace a single document in the index.

    Returns the number of chunks indexed. If a file with the same name is
    already in the index, its previous chunks are removed first so that
    re-uploading replaces instead of duplicates.
    """
    path = Path(path)
    pages = _extract_pages(path)
    if not pages:
        return 0

    collection = _get_or_create_collection()

    # Remove any existing chunks from this source
    try:
        collection.delete(where={"source": path.name})
    except Exception:
        pass

    documents, metadatas, ids = [], [], []
    for page_number, page_text in pages:
        for chunk in chunk_text(page_text):
            documents.append(chunk)
            metadatas.append({"source": path.name, "page": page_number})
            ids.append(str(uuid.uuid4()))

    if not documents:
        return 0

    model = _get_embedding_model()
    embeddings = model.encode(documents, show_progress_bar=False, batch_size=64).tolist()

    batch = 500
    for start in range(0, len(documents), batch):
        end = start + batch
        collection.add(
            documents=documents[start:end],
            embeddings=embeddings[start:end],
            metadatas=metadatas[start:end],
            ids=ids[start:end],
        )

    return len(documents)


def remove_document(source_name):
    """Remove all chunks from a given source file from the index."""
    collection = _get_or_create_collection()
    try:
        collection.delete(where={"source": source_name})
        return True
    except Exception:
        return False


def list_sources():
    """Return a sorted list of unique source file names currently in the index."""
    try:
        collection = _get_or_create_collection()
        records = collection.get(include=["metadatas"])
        metadatas = records.get("metadatas") or []
        sources = {m.get("source") for m in metadatas if m}
        return sorted(s for s in sources if s)
    except Exception:
        return []


def index_exists():
    """Return True if a populated knowledge_base collection already exists."""
    if not config.CHROMA_DIR.exists():
        return False
    try:
        client = chromadb.PersistentClient(path=str(config.CHROMA_DIR))
        collection = client.get_collection(COLLECTION_NAME)
        return collection.count() > 0
    except Exception:
        return False


if __name__ == "__main__":
    build_index()
