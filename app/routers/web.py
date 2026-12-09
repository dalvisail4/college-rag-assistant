from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Document, DocumentVersion, IndexVersion, Message, Feedback, Conversation
from app.services.vector_store import rebuild_faiss_index
from app.routers.auth import get_current_user

router = APIRouter(tags=["Web UI"])
templates = Jinja2Templates(directory="app/templates")


@router.get("/", response_class=HTMLResponse)
def landing_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if user:
        return RedirectResponse(url="/chat", status_code=303)
    return templates.TemplateResponse(
        "home.html",
        {
            "request": request,
            "active_page": "home",
            "user": None,
        },
    )


@router.get("/chat", response_class=HTMLResponse)
def chat_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    if user.role == "student" and (not user.course or not user.academic_year):
        return RedirectResponse(url="/profile/setup", status_code=303)

    bookmarks = (
        db.query(Message)
        .join(Conversation, Conversation.id == Message.conversation_id)
        .filter(Conversation.user_id == user.id, Message.is_bookmarked == True)
        .order_by(Message.created_at.desc())
        .limit(10)
        .all()
    )
    return templates.TemplateResponse(
        "chat.html",
        {
            "request": request,
            "active_page": "chat",
            "user": user,
            "bookmarks": bookmarks,
        },
    )


@router.get("/admin/upload", response_class=HTMLResponse)
def admin_upload_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    documents = db.query(Document).order_by(Document.id.desc()).all()
    versions = (
        db.query(DocumentVersion)
        .order_by(DocumentVersion.uploaded_at.desc())
        .limit(25)
        .all()
    )
    return templates.TemplateResponse(
        "admin_upload.html",
        {
            "request": request,
            "active_page": "upload",
            "user": user,
            "documents": documents,
            "versions": versions,
        },
    )


@router.get("/admin/versions", response_class=HTMLResponse)
def admin_versions_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    documents = db.query(Document).order_by(Document.id.desc()).all()
    active_index = db.query(IndexVersion).filter(IndexVersion.is_active == True).first()
    index_history = db.query(IndexVersion).order_by(IndexVersion.created_at.desc()).limit(10).all()
    return templates.TemplateResponse(
        "admin_versions.html",
        {
            "request": request,
            "active_page": "versions",
            "user": user,
            "documents": documents,
            "active_index": active_index,
            "index_history": index_history,
        },
    )


@router.post("/admin/documents/{doc_id}/toggle")
def toggle_document_active(doc_id: int, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if doc:
        doc.is_active = not doc.is_active
        db.commit()
        rebuild_faiss_index(db)
    return RedirectResponse(url="/admin/versions", status_code=303)


@router.get("/admin/dashboard", response_class=HTMLResponse)
def admin_dashboard_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    total_messages = db.query(Message).filter(Message.sender == "assistant").count()
    refusal_count = db.query(Message).filter(Message.sender == "assistant", Message.is_refusal == True).count()
    grounded_count = max(total_messages - refusal_count, 0)
    upvotes = db.query(Feedback).filter(Feedback.rating == "up").count()
    downvotes = db.query(Feedback).filter(Feedback.rating == "down").count()

    # Count questions by category
    all_user_msgs = db.query(Message).filter(Message.sender == "user").all()
    category_counts = {"dates": 0, "library_hours": 0, "forms": 0, "rules": 0, "contacts": 0, "General": 0}
    for m in all_user_msgs:
        cat = m.category if m.category in category_counts else "General"
        category_counts[cat] += 1

    flagged_messages = (
        db.query(Message)
        .outerjoin(Feedback, Feedback.message_id == Message.id)
        .filter(
            Message.sender == "assistant",
            (Message.is_refusal == True) | (Feedback.rating == "down"),
        )
        .order_by(Message.created_at.desc())
        .limit(30)
        .all()
    )

    audit_rows = []
    for msg in flagged_messages:
        user_q = (
            db.query(Message)
            .filter(
                Message.conversation_id == msg.conversation_id,
                Message.sender == "user",
                Message.id < msg.id,
            )
            .order_by(Message.id.desc())
            .first()
        )
        audit_rows.append(
            {
                "question": user_q.content if user_q else "(Unknown)",
                "category": msg.category or "General",
                "answer": msg.content,
                "is_refusal": msg.is_refusal,
                "rating": msg.feedback.rating if msg.feedback else None,
                "comment": msg.feedback.comment if msg.feedback else None,
                "model_name": msg.model_name,
                "prompt_version": msg.prompt_version,
                "created_at": msg.created_at.strftime("%Y-%m-%d %H:%M"),
            }
        )

    return templates.TemplateResponse(
        "admin_dashboard.html",
        {
            "request": request,
            "active_page": "dashboard",
            "user": user,
            "total_messages": total_messages,
            "grounded_count": grounded_count,
            "refusal_count": refusal_count,
            "upvotes": upvotes,
            "downvotes": downvotes,
            "category_counts": category_counts,
            "audit_rows": audit_rows,
        },
    )