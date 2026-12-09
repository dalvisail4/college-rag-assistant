from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware
from app.config import settings
from app.database import engine, Base
from app import models
from app.routers import admin, chat, web, auth

Base.metadata.create_all(bind=engine)

app = FastAPI(title="College Knowledge Assistant (RAG)")
app.add_middleware(SessionMiddleware, secret_key=settings.SECRET_KEY)

app.include_router(auth.router)
app.include_router(web.router)
app.include_router(admin.router)
app.include_router(chat.router)


@app.get("/health")
def health_check():
    return {"status": "ok", "message": "Database tables created and server is running!"}