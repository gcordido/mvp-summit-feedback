from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db
from app.models import Topic, Feedback

router = APIRouter()
templates = Jinja2Templates(directory="templates")


@router.get("/{topic_slug}")
def kiosk_page(
    request: Request,
    topic_slug: str,
    db: Session = Depends(get_db),
):
    topic = db.query(Topic).filter(Topic.id == topic_slug).first()
    if not topic:
        return templates.TemplateResponse(
            "kiosk.html",
            {"request": request, "topic": None, "error": "Topic not found"},
            status_code=404,
        )
    return templates.TemplateResponse("kiosk.html", {
        "request": request,
        "topic": topic,
    })


@router.post("/{topic_slug}/submit")
def kiosk_submit(
    topic_slug: str,
    content: str = Form(...),
    submitter_name: Optional[str] = Form(None),
    db: Session = Depends(get_db),
):
    topic = db.query(Topic).filter(Topic.id == topic_slug).first()
    if not topic:
        return JSONResponse({"success": False, "error": "Topic not found"}, status_code=404)

    feedback = Feedback(
        topic_id=topic.id,
        content=content,
        submitter_name=submitter_name or None,
        source="kiosk",
    )
    db.add(feedback)
    db.commit()
    return JSONResponse({"success": True})
