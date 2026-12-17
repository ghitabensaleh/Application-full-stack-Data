from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.item import Item
from app.models.reservation import Reservation


class ReservationRepository:
    """Sait chercher et écrire des réservations. Aucune règle métier, aucun commit()."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, reservation_id: int) -> Reservation | None:
        return self.db.get(Reservation, reservation_id)

    def lister(self, *, item_id: int | None = None, skip: int = 0, limit: int = 20) -> list[Reservation]:
        stmt = select(Reservation)
        if item_id is not None:
            stmt = stmt.where(Reservation.item_id == item_id)
        stmt = stmt.order_by(Reservation.date_debut, Reservation.id).offset(skip).limit(limit)
        return list(self.db.scalars(stmt))

    def lister_emprunts(self, borrower_id: int, *, limit: int) -> list[Reservation]:
        """Réservations dont l'utilisateur est l'emprunteur, les plus récentes d'abord.
        Objet et emprunteur chargés en une requête chacun (pas de N+1 à la sérialisation)."""
        stmt = (
            select(Reservation)
            .options(selectinload(Reservation.item), selectinload(Reservation.borrower))
            .where(Reservation.borrower_id == borrower_id)
            .order_by(Reservation.date_debut.desc(), Reservation.id.desc())
            .limit(limit)
        )
        return list(self.db.scalars(stmt))

    def lister_prets(self, owner_id: int, *, limit: int) -> list[Reservation]:
        """Réservations faites sur le matériel de l'utilisateur, les plus récentes d'abord."""
        stmt = (
            select(Reservation)
            .join(Item, Item.id == Reservation.item_id)
            .options(selectinload(Reservation.item), selectinload(Reservation.borrower))
            .where(Item.owner_id == owner_id)
            .order_by(Reservation.date_debut.desc(), Reservation.id.desc())
            .limit(limit)
        )
        return list(self.db.scalars(stmt))

    def find_chevauchements(self, item_id: int, debut: date, fin: date) -> list[Reservation]:
        """Réservations ACTIVES de l'item qui chevauchent [debut, fin).

        Deux créneaux NE se chevauchent PAS si l'un finit avant que l'autre commence :
        fin_existante <= debut OU fin <= debut_existante. On prend la négation : deux
        comparaisons strictes, qui couvrent les cinq cas, englobant compris. Inégalités strictes :
        des réservations jointives (l'une finit le jour où l'autre commence) ne sont pas en conflit.
        """
        stmt = select(Reservation).where(
            Reservation.item_id == item_id,
            Reservation.statut == "active",
            Reservation.date_debut < fin,
            Reservation.date_fin > debut,
        )
        return list(self.db.scalars(stmt))

    def add(self, reservation: Reservation) -> Reservation:
        self.db.add(reservation)
        self.db.flush()
        self.db.refresh(reservation)
        return reservation

    def save(self, reservation: Reservation) -> Reservation:
        self.db.flush()
        self.db.refresh(reservation)
        return reservation
