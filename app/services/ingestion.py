import os
import shutil
from datetime import datetime
from fastapi import UploadFile
from pypdf import PdfReader
from sqlalchemy.orm import Session
from app.config import settings
from app.models import Document, DocumentVersion, Chunk
from app.services.vector_store import rebuild_faiss_index


def extract_text_by_page(file_path: str) -> list[tuple[str, str]]:
    """Extracts (page_or_section_ref, text) pairs from .pdf or .txt files."""
    ext = os.path.splitext(file_path)[1].lower()
    pages: list[tuple[str, str]] = []

    if ext == ".pdf":
        reader = PdfReader(file_path)
        if reader.is_encrypted:
            raise ValueError("PDF is password-protected/encrypted and cannot be extracted.")
        for idx, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            if text:
                pages.append((f"Page {idx}", text))
    elif ext == ".txt":
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            content = f.read().strip()
        if content:
            paragraphs = [p.strip() for p in content.split("\n\n") if p.strip()]
            for idx, para in enumerate(paragraphs, start=1):
                pages.append((f"Section {idx}", para))
    else:
        raise ValueError(f"Unsupported file format '{ext}'. Only .pdf and .txt are allowed.")

    if not pages:
        raise ValueError("No readable text found in document (file may be empty or scanned image-only).")

    return pages


def chunk_pages(pages: list[tuple[str, str]], chunk_size: int = 750, overlap: int = 120) -> list[tuple[str, str]]:
    """Splits page text into overlapping chunks while preserving exact page/section references."""
    chunks: list[tuple[str, str]] = []
    for ref, text in pages:
        start = 0
        while start < len(text):
            end = start + chunk_size
            piece = text[start:end].strip()
            if piece:
                chunks.append((ref, piece))
            if end >= len(text):
                break
            start += chunk_size - overlap
    return chunks


def ingest_document(
    db: Session,
    file: UploadFile,
    title: str,
    owner: str,
    category: str,
    effective_date: str,
    access_level: str = "public",
    target_course: str = "ALL",
    target_year: str = "ALL",
    existing_document_id: int | None = None,
) -> DocumentVersion:
    """Handles document upload, version tracking, text extraction, error logging, and FAISS index rebuild."""
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    safe_name = f"{timestamp}_{os.path.basename(file.filename)}"
    saved_path = os.path.join(settings.UPLOAD_DIR, safe_name)

    with open(saved_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # Create new Document or supersede previous DocumentVersion
    if existing_document_id:
        doc = db.query(Document).filter(Document.id == existing_document_id).first()
        if not doc:
            raise ValueError(f"Document ID {existing_document_id} not found.")
        doc.title = title
        doc.owner = owner
        doc.category = category
        doc.target_course = target_course
        doc.target_year = target_year
        doc.access_level = access_level
        doc.is_active = True

        prev_versions = db.query(DocumentVersion).filter(DocumentVersion.document_id == doc.id).all()
        next_ver_num = max((v.version_number for v in prev_versions), default=0) + 1
        for v in prev_versions:
            v.is_current = False
    else:
        doc = Document(
            title=title,
            owner=owner,
            category=category,
            target_course=target_course,
            target_year=target_year,
            access_level=access_level,
            is_active=True,
        )
        db.add(doc)
        db.flush()
        next_ver_num = 1

    doc_version = DocumentVersion(
        document_id=doc.id,
        version_number=next_ver_num,
        file_path=saved_path,
        effective_date=effective_date,
        ingestion_status="pending",
        is_current=True,
    )
    db.add(doc_version)
    db.flush()

    try:
        pages = extract_text_by_page(saved_path)
        chunk_pairs = chunk_pages(pages)

        for idx, (ref, content) in enumerate(chunk_pairs):
            db.add(
                Chunk(
                    document_version_id=doc_version.id,
                    chunk_index=idx,
                    page_or_section_ref=ref,
                    content=content,
                )
            )

        doc_version.ingestion_status = "indexed"
        doc_version.error_log = None
        db.commit()
        db.refresh(doc_version)

        # Rebuild clean FAISS snapshot so superseded passages are excluded
        rebuild_faiss_index(db)

    except Exception as e:
        doc_version.ingestion_status = "failed"
        doc_version.error_log = str(e)
        db.commit()
        db.refresh(doc_version)

    return doc_version