from app.database import SessionLocal
from app.models import Topic, AdminUser
from app.auth import hash_password
import os


SAMPLE_TOPICS = [
    {"id": "foundry-agents", "name": "Foundry Agents", "category": "Foundry", "description": "Foundry Agents capabilities and experiences"},
    {"id": "observability", "name": "Observability", "category": "Foundry", "description": "Observability, monitoring, and diagnostics"},
    {"id": "foundry-models", "name": "Foundry Models", "category": "Foundry", "description": "Foundry Models catalog and model management"},
    {"id": "foundry-control-plane", "name": "Foundry Control Plane", "category": "Foundry", "description": "Foundry Control Plane management and orchestration"},
    {"id": "foundry-local", "name": "Foundry Local", "category": "Foundry", "description": "Foundry Local development and on-device experiences"},
    {"id": "foundry-iq", "name": "Foundry IQ", "category": "Foundry", "description": "Foundry IQ intelligence and insights"},
    {"id": "agent-framework", "name": "Agent Framework", "category": "AI", "description": "Agent Framework for building AI agents"},
    {"id": "foundry-sdk-api", "name": "Foundry SDK/API", "category": "Foundry", "description": "Foundry SDK and API development experience"},
    {"id": "speech-services", "name": "Speech Services", "category": "AI", "description": "Azure Speech Services and voice capabilities"},
    {"id": "other", "name": "Other / Not Listed", "category": "General", "description": "Feedback on topics not listed above"},
]


def seed_topics():
    db = SessionLocal()
    try:
        existing = db.query(Topic).count()
        if existing > 0:
            return

        for t in SAMPLE_TOPICS:
            db.add(Topic(**t))

        admin_username = os.getenv("ADMIN_USERNAME", "admin")
        admin_password = os.getenv("ADMIN_PASSWORD", "change-me")
        existing_admin = db.query(AdminUser).filter_by(username=admin_username).first()
        if not existing_admin:
            db.add(AdminUser(
                username=admin_username,
                password_hash=hash_password(admin_password),
                role="admin",
            ))

        db.commit()
    finally:
        db.close()
