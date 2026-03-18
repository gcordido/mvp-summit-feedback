import csv
import io
import json
from datetime import datetime, timezone, date
from typing import Optional

from fastapi import APIRouter, Depends, Request, Form, Query
from fastapi.templating import Jinja2Templates
from sqlalchemy import func
from sqlalchemy.orm import Session
from starlette.responses import RedirectResponse, StreamingResponse, JSONResponse

from app.auth import verify_password
from app.database import get_db
from app.models import Feedback, Topic, AdminUser

router = APIRouter()
templates = Jinja2Templates(directory="templates")

PAGE_SIZE = 20


def get_admin_user(request: Request):
    admin = request.session.get("admin_user")
    if not admin:
        return None
    return admin


def require_login(request: Request):
    if not get_admin_user(request):
        return RedirectResponse(url="/admin/login", status_code=303)
    return None


def apply_filters(query, db: Session, topic: Optional[str], source: Optional[str], search: Optional[str]):
    if topic:
        query = query.filter(Feedback.topic_id == topic)
    if source:
        query = query.filter(Feedback.source == source)
    if search:
        query = query.filter(Feedback.content.ilike(f"%{search}%"))
    return query


# --- Auth routes ---

@router.get("/login")
async def login_page(request: Request):
    return templates.TemplateResponse("admin/login.html", {"request": request})


@router.post("/login")
async def login_submit(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    user = db.query(AdminUser).filter(AdminUser.username == username).first()
    if not user or not verify_password(password, user.password_hash):
        return templates.TemplateResponse(
            "admin/login.html",
            {"request": request, "error": "Invalid username or password"},
            status_code=401,
        )
    request.session["admin_user"] = {"username": user.username, "role": user.role}
    return RedirectResponse(url="/admin/", status_code=303)


@router.get("/logout")
async def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/admin/login", status_code=303)


# --- Dashboard ---

@router.get("/")
async def dashboard(
    request: Request,
    topic: Optional[str] = Query(None),
    source: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    db: Session = Depends(get_db),
):
    redirect = require_login(request)
    if redirect:
        return redirect

    # Stats
    total_count = db.query(func.count(Feedback.id)).scalar()

    today = date.today()
    today_start = datetime(today.year, today.month, today.day, tzinfo=timezone.utc)
    today_count = (
        db.query(func.count(Feedback.id))
        .filter(Feedback.created_at >= today_start)
        .scalar()
    )

    source_counts = (
        db.query(Feedback.source, func.count(Feedback.id))
        .group_by(Feedback.source)
        .all()
    )
    source_counts = {s: c for s, c in source_counts}

    topic_counts = (
        db.query(Topic.name, func.count(Feedback.id))
        .join(Feedback, Feedback.topic_id == Topic.id)
        .group_by(Topic.name)
        .all()
    )

    # Filtered query
    query = db.query(Feedback).join(Topic, Feedback.topic_id == Topic.id)
    query = apply_filters(query, db, topic, source, search)

    filtered_total = query.count()
    total_pages = max(1, (filtered_total + PAGE_SIZE - 1) // PAGE_SIZE)
    page = min(page, total_pages)

    feedback_items = (
        query.order_by(Feedback.created_at.desc())
        .offset((page - 1) * PAGE_SIZE)
        .limit(PAGE_SIZE)
        .all()
    )

    topics = db.query(Topic).filter(Topic.active == True).order_by(Topic.name).all()
    sources = ["online", "qr_code", "kiosk", "voice"]

    return templates.TemplateResponse(
        "admin/dashboard.html",
        {
            "request": request,
            "admin_user": get_admin_user(request),
            "feedback_items": feedback_items,
            "topics": topics,
            "sources": sources,
            "total_count": total_count,
            "today_count": today_count,
            "source_counts": source_counts,
            "topic_counts": topic_counts,
            "selected_topic": topic,
            "selected_source": source,
            "search": search or "",
            "page": page,
            "total_pages": total_pages,
            "filtered_total": filtered_total,
        },
    )


# --- Feedback detail ---

@router.get("/feedback/{feedback_id}")
async def feedback_detail(
    request: Request,
    feedback_id: str,
    db: Session = Depends(get_db),
):
    redirect = require_login(request)
    if redirect:
        return redirect

    feedback = db.query(Feedback).filter(Feedback.id == feedback_id).first()
    if not feedback:
        return RedirectResponse(url="/admin/", status_code=303)

    return templates.TemplateResponse(
        "admin/detail.html",
        {
            "request": request,
            "admin_user": get_admin_user(request),
            "feedback": feedback,
        },
    )


# --- Export CSV ---

@router.get("/export")
async def export_csv(
    request: Request,
    topic: Optional[str] = Query(None),
    source: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    redirect = require_login(request)
    if redirect:
        return redirect

    query = db.query(Feedback).join(Topic, Feedback.topic_id == Topic.id)
    query = apply_filters(query, db, topic, source, search)
    items = query.order_by(Feedback.created_at.desc()).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Date", "Topic", "Content", "Source", "Submitter Name", "Submitter Email", "Session"])

    for fb in items:
        writer.writerow([
            fb.created_at.strftime("%Y-%m-%d %H:%M") if fb.created_at else "",
            fb.topic.name if fb.topic else "",
            fb.content,
            fb.source,
            fb.submitter_name or "",
            fb.submitter_email or "",
            fb.session_name or "",
        ])

    output.seek(0)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"feedback_export_{timestamp}.csv"

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


# --- Export JSON ---

@router.get("/export/json")
async def export_json(
    request: Request,
    topic: Optional[str] = Query(None),
    source: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    redirect = require_login(request)
    if redirect:
        return redirect

    query = db.query(Feedback).join(Topic, Feedback.topic_id == Topic.id)
    query = apply_filters(query, db, topic, source, search)
    items = query.order_by(Feedback.created_at.desc()).all()

    data = [
        {
            "id": fb.id,
            "date": fb.created_at.isoformat() if fb.created_at else None,
            "topic": fb.topic.name if fb.topic else None,
            "content": fb.content,
            "source": fb.source,
            "submitter_name": fb.submitter_name,
            "submitter_email": fb.submitter_email,
            "session_name": fb.session_name,
        }
        for fb in items
    ]

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"feedback_export_{timestamp}.json"

    return StreamingResponse(
        iter([json.dumps(data, indent=2)]),
        media_type="application/json",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
