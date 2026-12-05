import uuid
from datetime import datetime

from sqlalchemy import TEXT, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.db.base import Base


class AiResult(Base):
    __tablename__ = "ai_results"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid4, index=True, unique=True
    )

    task_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("ai_tasks.id", ondelete="CASCADE"), nullable=False
    )

    content: Mapped[str] = mapped_column(TEXT, nullable=False)

    payload: Mapped[dict] = mapped_column()

    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
