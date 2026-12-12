from hashlib import sha256
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader
from app.config import DATA_DIR
from app.rag.store import sync_collection


def main():
    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    documents, ids, metadatas = [], [], []
    for path in sorted(DATA_DIR.glob("*.pdf")):
        for page_number, page in enumerate(PdfReader(path).pages, start=1):
            for index, chunk in enumerate(splitter.split_text(page.extract_text() or "")):
                if not chunk.strip():
                    continue
                identity = f"{path.name}:{page_number}:{index}:{chunk}"
                ids.append("pdf_" + sha256(identity.encode()).hexdigest())
                documents.append(chunk)
                metadatas.append({"source": path.name, "page": page_number})
    if not documents:
        raise ValueError("Aucun texte PDF trouvé dans backend/data. Les scans nécessitent un OCR.")
    count = sync_collection("university_documents", documents, ids, metadatas)
    print(f"PDF indexés : {count} extraits.")


if __name__ == "__main__":
    main()
