import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.db.base import Base


class Uploads(Base):
    __tablename__ = "uploads"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )

    file_name: Mapped[str] = mapped_column(String(255), nullable=False)

    file_type: Mapped[str] = mapped_column(String(50), nullable=False)

    storage_path: Mapped[str] = mapped_column(Text)

    size_bytes: Mapped[int] = mapped_column(BigInteger)

    mime_type: Mapped[str | None] = mapped_column(String(100))

    duration_seconds: Mapped[Decimal | None] = mapped_column(BigInteger)

    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
