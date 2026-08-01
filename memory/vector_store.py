import os
from pathlib import Path

from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings

from memory.policies import FAKE_RETURN_POLICIES


PROJECT_ROOT = Path(__file__).resolve().parent.parent
CHROMA_DIRECTORY = PROJECT_ROOT / "chroma_db"
COLLECTION_NAME = "customer_support_policies"


def create_embeddings() -> OpenAIEmbeddings:
    """Crea el modelo usado para convertir texto en vectores."""

    model_name = os.getenv(
        "OPENAI_EMBEDDING_MODEL",
        "text-embedding-3-small",
    )

    return OpenAIEmbeddings(model=model_name)


def get_vector_store() -> Chroma:
    """Abre o crea la colección persistente de políticas."""

    CHROMA_DIRECTORY.mkdir(parents=True, exist_ok=True)

    return Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=create_embeddings(),
        persist_directory=str(CHROMA_DIRECTORY),
    )


def initialize_policy_store() -> Chroma:
    """Inserta las políticas únicamente cuando la colección está vacía."""

    vector_store = get_vector_store()
    existing_data = vector_store.get(include=[])

    if existing_data.get("ids"):
        print(
            "[Memory] Base de políticas existente:",
            len(existing_data["ids"]),
            "documentos",
        )
        return vector_store

    document_ids = [
        document.metadata["policy_id"]
        for document in FAKE_RETURN_POLICIES
    ]

    vector_store.add_documents(
        documents=FAKE_RETURN_POLICIES,
        ids=document_ids,
    )

    print(
        "[Memory] Políticas insertadas:",
        len(FAKE_RETURN_POLICIES),
    )

    return vector_store


def retrieve_policies(
    query: str,
    limit: int = 3,
) -> tuple[str, list[str]]:
    """Busca las políticas más relacionadas con la consulta."""

    vector_store = initialize_policy_store()

    documents = vector_store.similarity_search(
        query=query,
        k=limit,
    )

    if not documents:
        return (
            "No se encontraron políticas relacionadas.",
            [],
        )

    context_blocks: list[str] = []
    source_ids: list[str] = []

    for document in documents:
        policy_id = str(
            document.metadata.get("policy_id", "sin_id")
        )

        source_ids.append(policy_id)

        context_blocks.append(
            f"[{policy_id}]\n{document.page_content}"
        )

    context = "\n\n".join(context_blocks)

    return context, source_ids