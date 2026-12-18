from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.avis import CIBLE_OBJET, Avis, Cible
from app.models.reservation import Reservation


class AvisRepository:
    """Sait chercher et écrire des avis. Aucune règle métier, aucun commit()."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_par_reservation(self, reservation_id: int, cible: Cible) -> Avis | None:
        return self.db.scalar(
            select(Avis).where(Avis.reservation_id == reservation_id, Avis.cible == cible)
        )

    def add(self, avis: Avis) -> Avis:
        self.db.add(avis)
        self.db.flush()
        self.db.refresh(avis)
        return avis

    def reputation_item(self, item_id: int) -> tuple[float | None, int]:
        """Note moyenne (None sans avis) et nombre d'avis sur l'objet, pour les réservations
        d'un item, en une seule requête d'agrégat. Les notes d'emprunteurs ne comptent pas."""
        stmt = (
            select(func.avg(Avis.note), func.count(Avis.id))
            .join(Reservation, Reservation.id == Avis.reservation_id)
            .where(Reservation.item_id == item_id, Avis.cible == CIBLE_OBJET)
        )
        moyenne, nombre = self.db.execute(stmt).one()
        return (float(moyenne) if moyenne is not None else None), nombre
