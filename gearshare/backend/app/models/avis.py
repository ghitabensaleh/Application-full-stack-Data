from datetime import datetime
from typing import Literal

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base

# Ce qu'un avis note : l'objet prêté (avis de l'emprunteur) ou l'emprunteur (note du prêteur).
Cible = Literal["objet", "emprunteur"]
CIBLE_OBJET: Cible = "objet"
CIBLE_EMPRUNTEUR: Cible = "emprunteur"


class Avis(Base):
    """Note laissée sur un prêt terminé. L'auteur n'est pas stocké : il se déduit de la cible
    (l'emprunteur pour un avis sur l'objet, le propriétaire de l'objet pour une note sur
    l'emprunteur)."""

    __tablename__ = "avis"
    __table_args__ = (
        CheckConstraint("note BETWEEN 1 AND 5", name="avis_note_bornee"),
        CheckConstraint("cible IN ('objet', 'emprunteur')", name="avis_cible_valide"),
        # Un seul avis par prêt ET par cible, garanti par la base. L'index commence par
        # reservation_id : la clé étrangère reste indexée.
        UniqueConstraint("reservation_id", "cible", name="avis_reservation_cible_unique"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    reservation_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("reservations.id", ondelete="CASCADE"),
        nullable=False,
    )
    # Pas de valeur par défaut : le code dit toujours ce qu'il note.
    cible: Mapped[str] = mapped_column(String(20), nullable=False)
    note: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    commentaire: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
