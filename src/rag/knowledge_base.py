import os
import json
from pathlib import Path

import requests
import chromadb
from dotenv import load_dotenv


load_dotenv()


BASE_DIR = Path(__file__).resolve().parents[2]

KNOWLEDGE_PATH = (
    BASE_DIR / "data" / "knowledge_base"
    / "railway_knowledge.json"
)

CHROMA_PATH = (
    BASE_DIR / "data" / "knowledge_base" / "chroma_db"
)

COLLECTION_NAME = "railway_knowledge"

EMBEDDING_MODEL = "bge-m3"

OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL", "http://localhost:11434"
)


def generate_embeddings(texts: list[str]) -> list[list[float]]:
    """Genera embeddings mediante el modelo local BGE-M3."""

    response = requests.post(
        f"{OLLAMA_BASE_URL}/api/embed",
        json={
            "model": EMBEDDING_MODEL,
            "input": texts,
            "keep_alive": 0
        },
        timeout=120
    )

    response.raise_for_status()

    return response.json()["embeddings"]


def load_documents() -> list[dict]:
    """Carga los documentos de la base de conocimiento."""

    with open(KNOWLEDGE_PATH, encoding="utf-8") as file:
        documents = json.load(file)

    return documents


def get_collection():
    """Inicializa la colección vectorial persistente."""

    client = chromadb.PersistentClient(
        path=str(CHROMA_PATH)
    )

    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=None,
        configuration={
            "hnsw": {
                "space": "cosine"
            }
        }
    )


def index_documents() -> int:
    """Genera y almacena los embeddings de los documentos."""

    documents = load_documents()

    ids = []
    texts = []
    metadatas = []

    for document in documents:

        ids.append(document["id"])
        texts.append(document["content"])

        metadatas.append({
            "title": document["title"],
            "organization": document["organization"],
            "source_type": document["source_type"],
            "url": document["url"],
            "access_date": document["access_date"]
        })

    embeddings = generate_embeddings(texts)

    collection = get_collection()

    collection.upsert(
        ids=ids,
        documents=texts,
        embeddings=embeddings,
        metadatas=metadatas
    )

    return collection.count()


def search_knowledge(query: str, limit: int = 3) -> dict:
    """Recupera los documentos más relevantes para una consulta."""

    if not isinstance(query, str) or not query.strip():
        raise ValueError("La consulta no puede estar vacía.")

    collection = get_collection()

    count = collection.count()

    if count == 0:
        raise ValueError(
            "La base de conocimiento no está indexada."
        )

    limit = max(1, min(limit, 5, count))

    query_embedding = generate_embeddings([query])

    results = collection.query(
        query_embeddings=query_embedding,
        n_results=limit,
        include=[
            "documents",
            "metadatas",
            "distances"
        ]
    )

    retrieved_documents = []

    for i, document_id in enumerate(results["ids"][0]):

        metadata = results["metadatas"][0][i]

        retrieved_documents.append({
            "id": document_id,
            "title": metadata["title"],
            "organization": metadata["organization"],
            "source_type": metadata["source_type"],
            "url": metadata["url"],
            "access_date": metadata["access_date"],
            "content": results["documents"][0][i],
            "cosine_distance": round(
                results["distances"][0][i], 4
            )
        })

    return {
        "query": query,
        "documents": retrieved_documents,
        "total_results": len(retrieved_documents)
    }


if __name__ == "__main__":

    total = index_documents()

    print(f"Fragmentos indexados: {total}")

    result = search_knowledge(
        "¿Quién es responsable ante una perturbación "
        "grave del tráfico ferroviario?"
    )

    print(
        json.dumps(
            result,
            ensure_ascii=False,
            indent=4
        )
    )