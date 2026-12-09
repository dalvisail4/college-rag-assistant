import os
from typing import Optional
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Document, DocumentVersion
from app.services.ingestion import ingest_document

router = APIRouter(prefix="/api/admin", tags=["Admin"])


@router.post("/documents/upload")
def upload_document(
    file: UploadFile = File(...),
    title: str = Form(...),
    owner: str = Form(...),
    category: str = Form(...),
    effective_date: str = Form(...),
    access_level: str = Form("public"),
    target_course: str = Form("ALL"),
    target_year: str = Form("ALL"),
    existing_document_id: Optional[int] = Form(None),
    db: Session = Depends(get_db),
):
    try:
        version = ingest_document(
            db=db,
            file=file,
            title=title,
            owner=owner,
            category=category,
            effective_date=effective_date,
            access_level=access_level,
            target_course=target_course,
            target_year=target_year,
            existing_document_id=existing_document_id,
        )
        return {
            "document_id": version.document_id,
            "version_id": version.id,
            "version_number": version.version_number,
            "target_course": target_course,
            "target_year": target_year,
            "ingestion_status": version.ingestion_status,
            "error_log": version.error_log,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/documents")
def list_documents(db: Session = Depends(get_db)):
    docs = db.query(Document).order_by(Document.id.desc()).all()
    output = []
    for d in docs:
        output.append(
            {
                "id": d.id,
                "title": d.title,
                "owner": d.owner,
                "category": d.category,
                "target_course": d.target_course,
                "target_year": d.target_year,
                "access_level": d.access_level,
                "is_active": d.is_active,
                "versions": [
                    {
                        "version_id": v.id,
                        "version_number": v.version_number,
                        "effective_date": v.effective_date,
                        "ingestion_status": v.ingestion_status,
                        "error_log": v.error_log,
                        "is_current": v.is_current,
                    }
                    for v in d.versions
                ],
            }
        )
    return output


@router.get("/documents/version/{version_id}/file")
def view_or_download_document(
    version_id: int,
    download: bool = False,
    db: Session = Depends(get_db),
):
    """Serves the original uploaded PDF or TXT file inline in browser or as a file download."""
    ver = db.query(DocumentVersion).filter(DocumentVersion.id == version_id).first()
    if not ver or not os.path.exists(ver.file_path):
        raise HTTPException(status_code=404, detail="Original document file not found on server.")

    filename = os.path.basename(ver.file_path)
    ext = os.path.splitext(filename)[1].lower()
    media_type = "application/pdf" if ext == ".pdf" else "text/plain"

    headers = {}
    if download:
        headers["Content-Disposition"] = f'attachment; filename="{filename}"'
    else:
        headers["Content-Disposition"] = f'inline; filename="{filename}"'

    return FileResponse(path=ver.file_path, media_type=media_type, headers=headers)