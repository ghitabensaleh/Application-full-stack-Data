import logging
from collections.abc import Callable
from datetime import date

from app.core.exceptions import ConflitMetier, RessourceIntrouvable
from app.models.reservation import Reservation
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository
from app.repositories.user import UserRepository

logger = logging.getLogger(__name__)

LIBELLES_STATUT = {"active": "active", "annulee": "annulée", "terminee": "terminée"}


def envoyer_notification_annulation(reservation_id: int) -> None:
    """Effet de bord de l'annulation. Un vrai envoi (e-mail…) remplacera ce log plus tard."""
    logger.info("Notification : réservation %s annulée", reservation_id)


class ReservationService:
    """Toutes les règles métier des réservations, et nulle part ailleurs. Ne connaît pas HTTP."""

    def __init__(
        self,
        reservations: ReservationRepository,
        items: ItemRepository,
        users: UserRepository,
        *,
        notifier: Callable[..., None] = envoyer_notification_annulation,
    ) -> None:
        self.reservations = reservations
        self.items = items
        self.users = users
        # Notification injectée : les tests la remplacent par un Mock sans monkeypatch.
        self.notifier = notifier

    def get(self, reservation_id: int) -> Reservation:
        reservation = self.reservations.get(reservation_id)
        if reservation is None:
            raise RessourceIntrouvable(f"Réservation {reservation_id} introuvable")
        return reservation

    def lister(self, *, item_id: int | None, skip: int, limit: int) -> list[Reservation]:
        return self.reservations.lister(item_id=item_id, skip=skip, limit=limit)

    def creer(self, *, item_id: int, borrower_id: int, debut: date, fin: date) -> Reservation:
        item = self.items.get(item_id)
        if item is None:
            raise RessourceIntrouvable(f"Item {item_id} introuvable")
        if self.users.get(borrower_id) is None:
            raise RessourceIntrouvable(f"Utilisateur {borrower_id} introuvable")
        if not item.disponible:
            raise ConflitMetier("Ce matériel n'est pas disponible")
        if self.reservations.find_chevauchements(item_id, debut, fin):
            raise ConflitMetier("Ce créneau est déjà réservé")
        return self.reservations.add(
            Reservation(
                item_id=item_id,
                borrower_id=borrower_id,
                date_debut=debut,
                date_fin=fin,
                statut="active",
            )
        )

    def annuler(self, reservation_id: int) -> Reservation:
        reservation = self.get(reservation_id)
        if reservation.statut != "active":
            libelle = LIBELLES_STATUT[reservation.statut]
            raise ConflitMetier(f"Réservation {reservation_id} déjà {libelle} : impossible de l'annuler")
        reservation.statut = "annulee"
        reservation = self.reservations.save(reservation)
        # Décision (TP2) : l'annulation est acquise même si la notification échoue.
        try:
            self.notifier(reservation_id=reservation_id)
        except Exception:
            logger.exception("Échec de la notification d'annulation %s", reservation_id)
        return reservation
