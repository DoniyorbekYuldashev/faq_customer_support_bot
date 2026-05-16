"""
Vector store retrieval.

Thin wrapper around the persistent ChromaDB collection built by `src/ingest.py`.
The embedding model and collection are loaded lazily and cached, so the first
search pays the load cost and subsequent searches are fast.
"""
import chromadb
from sentence_transformers import SentenceTransformer

import config
from src.ingest import COLLECTION_NAME

_model = None
_collection = None


def _get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer(config.EMBEDDING_MODEL)
    return _model


def _get_collection():
    global _collection
    if _collection is None:
        client = chromadb.PersistentClient(path=str(config.CHROMA_DIR))
        _collection = client.get_collection(COLLECTION_NAME)
    return _collection


def search(query, top_k=None):
    """
    Return a list of hits for `query`, each a dict with:
        text   - the chunk text
        source - source document file name
        page   - page number within that document
        score  - similarity score (higher is better)
    """
    top_k = top_k or config.TOP_K
    model = _get_model()
    collection = _get_collection()

    query_embedding = model.encode([query]).tolist()
    results = collection.query(query_embeddings=query_embedding, n_results=top_k)

    hits = []
    documents = results["documents"][0]
    metadatas = results["metadatas"][0]
    distances = results["distances"][0]
    for text, meta, distance in zip(documents, metadatas, distances):
        hits.append(
            {
                "text": text,
                "source": meta.get("source", "unknown"),
                "page": meta.get("page", "?"),
                "score": round(1 - distance, 4),
            }
        )
    return hits
