from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Conversation, Message, Feedback, RetrievedPassage
from app.services.rag_pipeline import answer_question, extract_page_number
from app.routers.auth import get_current_user
from fastapi import APIRouter, Depends, HTTPException, Request, Response

router = APIRouter(prefix="/api/chat", tags=["Chat"])


class AskRequest(BaseModel):
    question: str
    conversation_id: Optional[int] = None
    user_role: Optional[str] = None
    course_filter: str = "ALL"
    year_filter: str = "ALL"
    category: Optional[str] = None


class FeedbackRequest(BaseModel):
    message_id: int
    rating: str
    comment: Optional[str] = None


@router.get("/conversations")
def list_conversations(request: Request, db: Session = Depends(get_db)):
    """Returns recent non-reset chat sessions for the signed-in user."""
    current_user = get_current_user(request, db)
    if not current_user:
        return []

    convs = (
        db.query(Conversation)
        .filter(Conversation.user_id == current_user.id, Conversation.is_reset == False)
        .order_by(Conversation.created_at.desc())
        .limit(15)
        .all()
    )

    sessions = []
    for c in convs:
        first_msg = (
            db.query(Message)
            .filter(Message.conversation_id == c.id, Message.sender == "user")
            .order_by(Message.id.asc())
            .first()
        )
        if not first_msg:
            continue
        raw_title = str(first_msg.content)
        title = raw_title[:42] + ("..." if len(raw_title) > 42 else "")
        sessions.append(
            {
                "id": c.id,
                "title": title,
                "created_at": c.created_at.strftime("%b %d, %H:%M") if c.created_at is not None else "",
            }
        )
    return sessions


@router.get("/conversations/{conversation_id}")
def get_conversation_messages(conversation_id: int, request: Request, db: Session = Depends(get_db)):
    """Loads full message thread and saved citations for a past conversation."""
    current_user = get_current_user(request, db)
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    if current_user is not None and conv.user_id is not None and conv.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied to this conversation")

    msgs = (
        db.query(Message)
        .filter(Message.conversation_id == conversation_id)
        .order_by(Message.id.asc())
        .all()
    )

    history = []
    for m in msgs:
        citations = []
        if m.sender == "assistant":
            passages = (
                db.query(RetrievedPassage)
                .filter(RetrievedPassage.message_id == m.id)
                .order_by(RetrievedPassage.rank.asc())
                .all()
            )
            seen_docs = set()
            for p in passages:
                chunk = p.chunk
                ver = chunk.document_version
                doc = ver.document
                if doc.id in seen_docs:
                    continue
                seen_docs.add(doc.id)
                page_num = extract_page_number(chunk.page_or_section_ref)
                uploaded_str = ver.uploaded_at.strftime("%Y-%m-%d") if ver.uploaded_at is not None else ver.effective_date
                citations.append(
                    {
                        "citation_num": len(citations) + 1,
                        "chunk_id": chunk.id,
                        "document_id": doc.id,
                        "version_id": ver.id,
                        "document_title": doc.title,
                        "target_course": doc.target_course,
                        "target_year": doc.target_year,
                        "version_number": ver.version_number,
                        "effective_date": ver.effective_date,
                        "uploaded_date": uploaded_str,
                        "page_or_section": chunk.page_or_section_ref,
                        "page_num": page_num,
                        "view_url": f"/api/admin/documents/version/{ver.id}/file#page={page_num}",
                        "download_url": f"/api/admin/documents/version/{ver.id}/file?download=true",
                        "similarity_score": round(float(p.similarity_score), 4),
                        "excerpt": chunk.content,
                    }
                )

        history.append(
            {
                "message_id": m.id,
                "sender": m.sender,
                "content": m.content,
                "is_refusal": bool(m.is_refusal),
                "is_bookmarked": bool(m.is_bookmarked),
                "citations": citations,
            }
        )

    return {"conversation_id": conv.id, "messages": history}


@router.post("/ask")
def ask(req: AskRequest, request: Request, db: Session = Depends(get_db)):
    current_user = get_current_user(request, db)
    effective_role = current_user.role if current_user else (req.user_role or "student")
    effective_user_id = current_user.id if current_user else None

    try:
        return answer_question(
            db=db,
            question=req.question,
            conversation_id=req.conversation_id,
            user_id=effective_user_id,
            user_role=effective_role,
            course_filter=req.course_filter,
            year_filter=req.year_filter,
            category=req.category,
        )
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))


@router.post("/reset/{conversation_id}")
def reset_conversation(conversation_id: int, db: Session = Depends(get_db)):
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    conv.is_reset = True
    db.commit()
    return {"status": "reset", "conversation_id": conversation_id}


@router.post("/bookmark/{message_id}")
def toggle_bookmark(message_id: int, db: Session = Depends(get_db)):
    msg = db.query(Message).filter(Message.id == message_id, Message.sender == "assistant").first()
    if not msg:
        raise HTTPException(status_code=404, detail="Assistant message not found")
    msg.is_bookmarked = not bool(msg.is_bookmarked)
    db.commit()
    return {"status": "saved", "message_id": message_id, "is_bookmarked": msg.is_bookmarked}


@router.post("/feedback")
def submit_feedback(req: FeedbackRequest, db: Session = Depends(get_db)):
    if req.rating not in ("up", "down"):
        raise HTTPException(status_code=400, detail="Rating must be 'up' or 'down'")
    msg = db.query(Message).filter(Message.id == req.message_id, Message.sender == "assistant").first()
    if not msg:
        raise HTTPException(status_code=404, detail="Assistant message not found")

    existing = db.query(Feedback).filter(Feedback.message_id == req.message_id).first()
    if existing:
        existing.rating = req.rating
        existing.comment = req.comment
    else:
        db.add(Feedback(message_id=req.message_id, rating=req.rating, comment=req.comment))

    db.commit()
    return {"status": "saved", "message_id": req.message_id, "rating": req.rating}
@router.get("/calendar.ics")
def download_calendar_event(title: str = "College Academic Event", date_str: str = "20261116", description: str = ""):
    """Generates a downloadable .ics calendar reminder for any date retrieved from circulars."""
    clean_date = "".join(ch for ch in date_str if ch.isdigit())
    if len(clean_date) != 8:
        clean_date = "20261116"

    safe_title = title.replace("\n", " ").replace("\r", " ")[:90]
    safe_desc = description.replace("\n", "\\n").replace("\r", "")[:350]

    ics_content = (
        "BEGIN:VCALENDAR\r\n"
        "VERSION:2.0\r\n"
        "PRODID:-//KES Shroff College RAG Portal//EN\r\n"
        "BEGIN:VEVENT\r\n"
        f"SUMMARY:{safe_title}\r\n"
        f"DTSTART;VALUE=DATE:{clean_date}\r\n"
        f"DTEND;VALUE=DATE:{clean_date}\r\n"
        f"DESCRIPTION:{safe_desc}\r\n"
        "END:VEVENT\r\n"
        "END:VCALENDAR\r\n"
    )

    return Response(
        content=ics_content,
        media_type="text/calendar",
        headers={"Content-Disposition": f'attachment; filename="campus_event_{clean_date}.ics"'},
    )