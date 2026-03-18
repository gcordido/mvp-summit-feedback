import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, Boolean, DateTime, ForeignKey, Enum as SAEnum
from sqlalchemy.orm import relationship
from app.database import Base


def generate_uuid():
    return str(uuid.uuid4())


def utcnow():
    return datetime.now(timezone.utc)


class Topic(Base):
    __tablename__ = "topics"

    id = Column(String, primary_key=True)
    name = Column(String(200), nullable=False)
    category = Column(String(100), nullable=True)
    description = Column(Text, nullable=True)
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utcnow)

    feedback_items = relationship("Feedback", back_populates="topic")


class Feedback(Base):
    __tablename__ = "feedback"

    id = Column(String, primary_key=True, default=generate_uuid)
    topic_id = Column(String, ForeignKey("topics.id"), nullable=False)
    content = Column(Text, nullable=False)
    submitter_name = Column(String(200), nullable=True)
    submitter_email = Column(String(200), nullable=True)
    source = Column(String(20), default="online")  # online, qr_code, kiosk, voice
    session_name = Column(String(300), nullable=True)
    created_at = Column(DateTime, default=utcnow)

    topic = relationship("Topic", back_populates="feedback_items")


class AdminUser(Base):
    __tablename__ = "admin_users"

    id = Column(String, primary_key=True, default=generate_uuid)
    username = Column(String(100), unique=True, nullable=False)
    password_hash = Column(String(200), nullable=False)
    role = Column(String(30), default="admin")  # admin, product_group_lead
    topic_id = Column(String, ForeignKey("topics.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow)
