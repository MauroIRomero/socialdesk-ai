import threading
import chromadb
from app.config import get_settings

DEFAULT_COLLECTION = "docs"
BATCH = 200
_client = None
_lock = threading.Lock()

def _get_client():
    global _client
    if _client is None:
        with _lock:
            if _client is None:
                _client = chromadb.PersistentClient(path=get_settings().chroma_path)
    return _client

def get_collection(name: str = DEFAULT_COLLECTION):
    return _get_client().get_or_create_collection(name)

def index_chunks(chunks, name: str = DEFAULT_COLLECTION, reset: bool = False) -> int:
    client = _get_client()
    if reset:
        try:
            client.delete_collection(name)
        except Exception:
            pass
    col = client.get_or_create_collection(name)
    for i in range(0, len(chunks), BATCH):
        batch = chunks[i : i + BATCH]
        col.upsert(
            ids=[c.id for c in batch],
            documents=[c.text for c in batch],
            metadatas=[c.metadata for c in batch],
        )
    return col.count()