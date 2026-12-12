"""Search both FAQ and PDF collections using Chroma's local embeddings."""
from app.errors import ChatbotError
from app.rag.store import COLLECTION_NAMES, get_client


def retrieve_context(question: str, top_k: int = 4) -> str:
    try:
        client = get_client()
        available = {collection.name for collection in client.list_collections()}
        matches = []
        for name in COLLECTION_NAMES:
            if name not in available:
                continue
            collection = client.get_collection(name=name)
            count = collection.count()
            if not count:
                continue
            result = collection.query(
                query_texts=[question],
                n_results=min(top_k, count),
                include=["documents", "metadatas", "distances"],
            )
            for document, metadata, distance in zip(
                result["documents"][0],
                result["metadatas"][0],
                result["distances"][0],
            ):
                metadata = metadata or {}
                source = metadata.get("source", name)
                page = metadata.get("page")
                if page is not None:
                    source += f", page {page}"
                matches.append((distance, f"Source : {source}\n{document}"))
        matches.sort(key=lambda match: match[0])
        context = "\n\n".join(text for _, text in matches[:top_k])
    except Exception as exc:
        raise ChatbotError(
            503, "La recherche documentaire est indisponible. Vérifiez l’indexation ChromaDB."
        ) from exc

    if not context:
        raise ChatbotError(
            503,
            "Aucun document indexé. Lancez les commandes d’indexation indiquées dans le README.",
        )
    return context
