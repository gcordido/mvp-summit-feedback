from app.database import SessionLocal
from app.models import Topic, AdminUser
from app.auth import hash_password
import os


SAMPLE_TOPICS = [
    {"id": "microsoft-foundry", "name": "Microsoft Foundry", "category": "Platform", "description": "Microsoft Foundry platform and services"},
    {"id": "foundry-iq", "name": "Foundry IQ", "category": "Platform", "description": "Foundry IQ intelligence and insights"},
    {"id": "foundry-control-plate", "name": "Foundry Control Plate", "category": "Platform", "description": "Foundry Control Plate management and orchestration"},
    {"id": "speech-services", "name": "Speech Services", "category": "AI", "description": "Azure Speech Services and voice capabilities"},
    {"id": "agent-framework", "name": "Agent Framework", "category": "AI", "description": "Agent Framework for building AI agents"},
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
