from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Boolean, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(150), nullable=False)
    email = Column(String(150), unique=True, index=True, nullable=False)
    password_hash = Column(String(256), nullable=False)
    role = Column(String(30), default="student", nullable=False)  # public, student, faculty, admin
    program_level = Column(String(20), nullable=True)  # UG, PG
    course = Column(String(50), nullable=True)         # BSc IT, BCA, BBI, B.Tech, ALL
    academic_year = Column(String(20), nullable=True)  # FY, SY, TY, Final Year, ALL
    profile_completed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    owner = Column(String(150), nullable=False)
    category = Column(String(50), nullable=False)  # library_hours, forms, rules, dates, contacts
    target_course = Column(String(50), default="ALL", nullable=False)  # BSc IT, BCA, BBI, ALL
    target_year = Column(String(20), default="ALL", nullable=False)    # FY, SY, TY, ALL
    access_level = Column(String(30), default="public", nullable=False)  # public, student, faculty
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    versions = relationship("DocumentVersion", back_populates="document", cascade="all, delete-orphan")


class DocumentVersion(Base):
    __tablename__ = "document_versions"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    version_number = Column(Integer, default=1, nullable=False)
    file_path = Column(String(500), nullable=False)
    effective_date = Column(String(50), nullable=False)
    ingestion_status = Column(String(30), default="pending")  # pending, indexed, failed
    error_log = Column(Text, nullable=True)
    is_current = Column(Boolean, default=True)
    uploaded_at = Column(DateTime, default=datetime.utcnow)

    document = relationship("Document", back_populates="versions")
    chunks = relationship("Chunk", back_populates="document_version", cascade="all, delete-orphan")


class Chunk(Base):
    __tablename__ = "chunks"

    id = Column(Integer, primary_key=True, index=True)
    document_version_id = Column(Integer, ForeignKey("document_versions.id"), nullable=False)
    chunk_index = Column(Integer, nullable=False)
    page_or_section_ref = Column(String(100), nullable=False)
    content = Column(Text, nullable=False)

    document_version = relationship("DocumentVersion", back_populates="chunks")


class IndexVersion(Base):
    __tablename__ = "index_versions"

    id = Column(Integer, primary_key=True, index=True)
    version_tag = Column(String(100), unique=True, nullable=False)
    embedding_model = Column(String(150), nullable=False)
    faiss_index_path = Column(String(500), nullable=False)
    chunk_id_map_path = Column(String(500), nullable=False)
    total_chunks = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    user_role = Column(String(30), default="student")
    is_reset = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)
    sender = Column(String(20), nullable=False)  # user or assistant
    content = Column(Text, nullable=False)
    category = Column(String(50), nullable=True)
    model_name = Column(String(100), nullable=True)
    prompt_version = Column(String(50), nullable=True)
    is_refusal = Column(Boolean, default=False)
    is_bookmarked = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    conversation = relationship("Conversation", back_populates="messages")
    retrieved_passages = relationship("RetrievedPassage", back_populates="message", cascade="all, delete-orphan")
    feedback = relationship("Feedback", back_populates="message", uselist=False, cascade="all, delete-orphan")


class RetrievedPassage(Base):
    __tablename__ = "retrieved_passages"

    id = Column(Integer, primary_key=True, index=True)
    message_id = Column(Integer, ForeignKey("messages.id"), nullable=False)
    chunk_id = Column(Integer, ForeignKey("chunks.id"), nullable=False)
    similarity_score = Column(Float, nullable=False)
    rank = Column(Integer, nullable=False)

    message = relationship("Message", back_populates="retrieved_passages")
    chunk = relationship("Chunk")


class Feedback(Base):
    __tablename__ = "feedback"

    id = Column(Integer, primary_key=True, index=True)
    message_id = Column(Integer, ForeignKey("messages.id"), unique=True, nullable=False)
    rating = Column(String(10), nullable=False)  # up or down
    comment = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    message = relationship("Message", back_populates="feedback")