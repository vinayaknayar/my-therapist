
from sqlalchemy.orm import Session
from mcp_server.models import Message
from mcp_server.database import SessionLocal

def get_recent_messages(user_id: int, limit: int = 10):
    db: Session = SessionLocal()
    try:
        return (
            db.query(Message)
            .filter(Message.user_id == user_id)
            .order_by(Message.created_at.asc())
            .limit(limit)
            .all()
        )
    finally:
        db.close()

def save_message(user_id: int, role: str, content: str):
    db: Session = SessionLocal()
    try:
        msg = Message(
            user_id=user_id,
            role=role,
            content=content
        )
        db.add(msg)
        db.commit()
    finally:
        db.close()
