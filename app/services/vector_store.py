import os
import json
from datetime import datetime
import numpy as np
import faiss
from fastembed import TextEmbedding
from sqlalchemy.orm import Session
from app.config import settings
from app.models import Chunk, DocumentVersion, Document, IndexVersion


class FastEmbedWrapper:
    """Lightweight ONNX embedding wrapper compatible with SentenceTransformer calls."""

    def __init__(self, model_name: str):
        # Map short SentenceTransformer name to FastEmbed's HuggingFace repo ID
        if "/" not in model_name:
            model_name = f"sentence-transformers/{model_name}"
        self.model = TextEmbedding(model_name=model_name)

    def get_sentence_embedding_dimension(self) -> int:
        return 384

    def encode(self, sentences, normalize_embeddings: bool = True, **kwargs) -> np.ndarray:
        single_input = isinstance(sentences, str)
        texts = [sentences] if single_input else list(sentences)
        if not texts:
            return np.empty((0, 384), dtype="float32")

        embeddings = np.array(list(self.model.embed(texts)), dtype="float32")
        if normalize_embeddings:
            norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
            norms = np.where(norms == 0, 1.0, norms)
            embeddings = embeddings / norms

        return embeddings[0] if single_input else embeddings


# Load lightweight ONNX embedding model once when module starts
embedding_model = FastEmbedWrapper(settings.EMBEDDING_MODEL_NAME)


def rebuild_faiss_index(db: Session) -> IndexVersion:
    """
    Rebuilds the active FAISS index using ONLY chunks from active documents
    and their latest current versions. This guarantees stale passages are removed.
    """
    os.makedirs(settings.FAISS_DIR, exist_ok=True)

    active_chunks = (
        db.query(Chunk)
        .join(DocumentVersion, Chunk.document_version_id == DocumentVersion.id)
        .join(Document, DocumentVersion.document_id == Document.id)
        .filter(
            Document.is_active == True,
            DocumentVersion.is_current == True,
            DocumentVersion.ingestion_status == "indexed",
        )
        .order_by(Chunk.id.asc())
        .all()
    )

    # Deactivate previous index versions
    db.query(IndexVersion).update({"is_active": False})

    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    index_path = os.path.join(settings.FAISS_DIR, f"faiss_{timestamp}.index")
    map_path = os.path.join(settings.FAISS_DIR, f"chunk_map_{timestamp}.json")

    dimension = embedding_model.get_sentence_embedding_dimension()
    # Inner Product on normalized vectors equals Cosine Similarity
    index = faiss.IndexFlatIP(dimension)

    chunk_ids = []
    if active_chunks:
        texts = [c.content for c in active_chunks]
        embeddings = embedding_model.encode(texts, normalize_embeddings=True)
        embeddings = np.array(embeddings, dtype="float32")
        index.add(embeddings)
        chunk_ids = [c.id for c in active_chunks]

    faiss.write_index(index, index_path)
    with open(map_path, "w", encoding="utf-8") as f:
        json.dump(chunk_ids, f)

    new_index_version = IndexVersion(
        version_tag=f"idx_{timestamp}",
        embedding_model=settings.EMBEDDING_MODEL_NAME,
        faiss_index_path=index_path,
        chunk_id_map_path=map_path,
        total_chunks=len(chunk_ids),
        is_active=True,
    )
    db.add(new_index_version)
    db.commit()
    db.refresh(new_index_version)
    return new_index_version
