from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from typing import Optional
from collections import defaultdict

from app.database import get_db
from app.models import Topic, Feedback

router = APIRouter()
templates = Jinja2Templates(directory="templates")


@router.get("/")
def landing_page(request: Request, db: Session = Depends(get_db)):
    topics = db.query(Topic).filter(Topic.active == True).order_by(Topic.category, Topic.name).all()
    grouped = defaultdict(list)
    for t in topics:
        grouped[t.category or "General"].append(t)
    return templates.TemplateResponse("index.html", {
        "request": request,
        "grouped_topics": dict(grouped),
    })


@router.get("/submit")
def submit_form(
    request: Request,
    topic: Optional[str] = None,
    source: Optional[str] = None,
    db: Session = Depends(get_db),
):
    topics = db.query(Topic).filter(Topic.active == True).order_by(Topic.name).all()
    return templates.TemplateResponse("submit.html", {
        "request": request,
        "topics": topics,
        "selected_topic": topic,
        "source": source or "online",
    })


@router.post("/api/feedback")
def create_feedback(
    topic_id: str = Form(...),
    content: str = Form(...),
    submitter_name: Optional[str] = Form(None),
    submitter_email: Optional[str] = Form(None),
    source: str = Form("online"),
    session_name: Optional[str] = Form(None),
    db: Session = Depends(get_db),
):
    feedback = Feedback(
        topic_id=topic_id,
        content=content,
        submitter_name=submitter_name or None,
        submitter_email=submitter_email or None,
        source=source,
        session_name=session_name or None,
    )
    db.add(feedback)
    db.commit()
    return RedirectResponse(url="/thank-you", status_code=303)


@router.get("/thank-you")
def thank_you(request: Request):
    return templates.TemplateResponse("thank_you.html", {"request": request})
