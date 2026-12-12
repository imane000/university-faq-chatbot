"""Shared Chroma configuration for indexing and querying."""
from functools import lru_cache
import chromadb
from app import config

COLLECTION_NAMES = ("university_faq", "university_documents")


@lru_cache(maxsize=1)
def get_client():
    return chromadb.PersistentClient(path=str(config.CHROMA_DIR))


def sync_collection(name, documents, ids, metadatas):
    """Reindex safely: upsert current chunks, then remove obsolete chunks."""
    collection = get_client().get_or_create_collection(name=name)
    old_ids = set(collection.get(include=[])["ids"])
    for offset in range(0, len(ids), 100):
        end = offset + 100
        collection.upsert(
            ids=ids[offset:end],
            documents=documents[offset:end],
            metadatas=metadatas[offset:end],
        )
    stale_ids = list(old_ids - set(ids))
    for offset in range(0, len(stale_ids), 100):
        collection.delete(ids=stale_ids[offset:offset + 100])
    return collection.count()
