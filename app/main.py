import os
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
from dotenv import load_dotenv

from app.database import init_db
from app.routers import feedback, admin, kiosk, voice

load_dotenv()

app = FastAPI(title="MVP Summit Feedback", docs_url="/docs")

app.add_middleware(
    SessionMiddleware,
    secret_key=os.getenv("SECRET_KEY", "dev-secret-change-me"),
)

app.mount("/static", StaticFiles(directory="static"), name="static")

templates = Jinja2Templates(directory="templates")

app.include_router(feedback.router)
app.include_router(admin.router, prefix="/admin")
app.include_router(kiosk.router, prefix="/kiosk")
app.include_router(voice.router, prefix="/voice")


@app.on_event("startup")
def on_startup():
    init_db()
    from app.seed import seed_topics
    seed_topics()
