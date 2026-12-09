import hashlib
import hmac
import os
from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User

router = APIRouter(tags=["Authentication"])
templates = Jinja2Templates(directory="app/templates")


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    pwd_hash = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
    return f"{salt.hex()}:{pwd_hash.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt_hex, hash_hex = stored_hash.split(":")
        salt = bytes.fromhex(salt_hex)
        pwd_hash = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
        return hmac.compare_digest(pwd_hash.hex(), hash_hex)
    except Exception:
        return False


def get_current_user(request: Request, db: Session) -> User | None:
    user_id = request.session.get("user_id")
    if not user_id:
        return None
    return db.query(User).filter(User.id == user_id).first()


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request, db: Session = Depends(get_db)):
    if get_current_user(request, db):
        return RedirectResponse(url="/chat", status_code=303)
    return templates.TemplateResponse("login.html", {"request": request, "user": None, "error": None})


@router.post("/login")
def login_submit(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.email == email.strip().lower()).first()
    if not user or not verify_password(password, user.password_hash):
        return templates.TemplateResponse(
            "login.html",
            {"request": request, "user": None, "error": "Invalid email or password. Please try again."},
            status_code=401,
        )

    request.session["user_id"] = user.id
    if user.role == "student" and not user.profile_completed:
        return RedirectResponse(url="/profile/setup", status_code=303)
    return RedirectResponse(url="/chat", status_code=303)


@router.get("/register", response_class=HTMLResponse)
def register_page(request: Request, db: Session = Depends(get_db)):
    if get_current_user(request, db):
        return RedirectResponse(url="/chat", status_code=303)
    return templates.TemplateResponse("register.html", {"request": request, "user": None, "error": None})


@router.post("/register")
def register_submit(
    request: Request,
    full_name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    role: str = Form("student"),
    db: Session = Depends(get_db),
):
    clean_email = email.strip().lower()
    existing = db.query(User).filter(User.email == clean_email).first()
    if existing:
        return templates.TemplateResponse(
            "register.html",
            {"request": request, "user": None, "error": "An account with this email already exists."},
            status_code=400,
        )

    new_user = User(
        full_name=full_name.strip(),
        email=clean_email,
        password_hash=hash_password(password),
        role=role,
        profile_completed=(role != "student"),
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    request.session["user_id"] = new_user.id
    if new_user.role == "student":
        return RedirectResponse(url="/profile/setup", status_code=303)
    return RedirectResponse(url="/chat", status_code=303)


@router.get("/profile/setup", response_class=HTMLResponse)
def profile_setup_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    return templates.TemplateResponse("profile_setup.html", {"request": request, "user": user})


@router.post("/profile/setup")
def profile_setup_submit(
    request: Request,
    program_level: str = Form(...),
    course: str = Form(...),
    academic_year: str = Form(...),
    db: Session = Depends(get_db),
):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    user.program_level = program_level
    user.course = course
    user.academic_year = academic_year
    user.profile_completed = True
    db.commit()
    return RedirectResponse(url="/chat", status_code=303)


@router.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/", status_code=303)