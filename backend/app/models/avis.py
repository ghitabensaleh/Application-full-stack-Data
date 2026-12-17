from datetime import datetime

from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKey, SmallInteger, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Avis(Base):
    """Avis de l'emprunteur sur un prêt terminé. L'auteur n'est pas stocké : c'est l'emprunteur
    de la réservation."""

    __tablename__ = "avis"
    __table_args__ = (CheckConstraint("note BETWEEN 1 AND 5", name="avis_note_bornee"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    # unique=True : un seul avis par réservation, garanti par la base (et indexé par le UNIQUE).
    reservation_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("reservations.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    note: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    commentaire: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
