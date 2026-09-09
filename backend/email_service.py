"""Email delivery abstraction; development uses only the database outbox."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from database import SessionLocal
from models import DevelopmentEmailOutbox


class EmailService(Protocol):
    def send(self, recipient: str, subject: str, body: str) -> None: ...


class DevelopmentOutboxEmailService:
    def send(self, recipient: str, subject: str, body: str) -> None:
        db = SessionLocal()
        try:
            db.add(DevelopmentEmailOutbox(recipient=recipient, subject=subject, body=body))
            db.commit()
        finally:
            db.close()


email_service: EmailService = DevelopmentOutboxEmailService()


def get_latest_development_outbox(recipient: str) -> DevelopmentEmailOutbox | None:
    """Test-only callers must enforce their environment before using this."""
    db = SessionLocal()
    try:
        return (
            db.query(DevelopmentEmailOutbox)
            .filter(DevelopmentEmailOutbox.recipient == recipient.lower())
            .order_by(DevelopmentEmailOutbox.id.desc())
            .first()
        )
    finally:
        db.close()
