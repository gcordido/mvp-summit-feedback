from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db
from app.models import Topic, Feedback

router = APIRouter()
templates = Jinja2Templates(directory="templates")


@router.get("/")
def voice_page(
    request: Request,
    submitted: Optional[str] = None,
    db: Session = Depends(get_db),
):
    topics = db.query(Topic).filter(Topic.active == True).order_by(Topic.name).all()
    return templates.TemplateResponse("voice.html", {
        "request": request,
        "topics": topics,
        "submitted": submitted == "1",
    })


@router.post("/submit")
def voice_submit(
    topic_id: str = Form(...),
    content: str = Form(...),
    session_name: Optional[str] = Form(None),
    db: Session = Depends(get_db),
):
    feedback = Feedback(
        topic_id=topic_id,
        content=content,
        source="voice",
        session_name=session_name or None,
    )
    db.add(feedback)
    db.commit()
    return RedirectResponse(url="/voice?submitted=1", status_code=303)
