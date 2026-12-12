import json
from app.config import DATA_DIR
from app.rag.store import sync_collection


def main():
    with (DATA_DIR / "faq.json").open(encoding="utf-8") as file:
        faq_data = json.load(file)
    if not faq_data:
        raise ValueError("La FAQ est vide : ajoutez des questions avant l’indexation.")
    documents = [
        f"Question: {item['question']}\nRéponse: {item['answer']}"
        for item in faq_data
    ]
    count = sync_collection(
        "university_faq",
        documents,
        [f"faq_{index}" for index in range(len(documents))],
        [{"source": "faq.json"} for _ in documents],
    )
    print(f"FAQ indexée : {count} entrées.")


if __name__ == "__main__":
    main()
