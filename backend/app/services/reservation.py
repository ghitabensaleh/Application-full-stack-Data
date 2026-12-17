import logging
from collections.abc import Callable
from datetime import date

from app.core.exceptions import AccesRefuse, ConflitMetier, RessourceIntrouvable
from app.models.reservation import Reservation
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository

logger = logging.getLogger(__name__)

# Décision de la fiche historique : les 50 réservations les plus récentes, sans pagination.
TAILLE_HISTORIQUE = 50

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
        *,
        notifier: Callable[..., None] = envoyer_notification_annulation,
    ) -> None:
        self.reservations = reservations
        self.items = items
        # Notification injectée : les tests la remplacent par un Mock sans monkeypatch.
        self.notifier = notifier

    def get(self, reservation_id: int) -> Reservation:
        reservation = self.reservations.get(reservation_id)
        if reservation is None:
            raise RessourceIntrouvable(f"Réservation {reservation_id} introuvable")
        return reservation

    def lister(self, *, item_id: int | None, skip: int, limit: int) -> list[Reservation]:
        return self.reservations.lister(item_id=item_id, skip=skip, limit=limit)

    def historique_emprunts(self, user_id: int) -> list[Reservation]:
        """user_id est l'utilisateur connecté : il vient du jeton, jamais d'un paramètre."""
        return self.reservations.lister_emprunts(user_id, limit=TAILLE_HISTORIQUE)

    def historique_prets(self, user_id: int) -> list[Reservation]:
        """Réservations faites sur le matériel de l'utilisateur connecté (identité du jeton)."""
        return self.reservations.lister_prets(user_id, limit=TAILLE_HISTORIQUE)

    def creer(self, *, item_id: int, borrower_id: int, debut: date, fin: date) -> Reservation:
        """borrower_id est l'utilisateur connecté : il vient du jeton, jamais du corps."""
        item = self.items.get(item_id)
        if item is None:
            raise RessourceIntrouvable(f"Item {item_id} introuvable")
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

    def annuler(self, reservation_id: int, *, current_user_id: int) -> Reservation:
        reservation = self.get(reservation_id)
        # L'emprunteur peut annuler sa réservation, le propriétaire de l'item aussi.
        if current_user_id not in (reservation.borrower_id, reservation.item.owner_id):
            raise AccesRefuse("Vous n'êtes ni l'emprunteur ni le propriétaire du matériel")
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

    def changer_statut(
        self, reservation_id: int, statut: str, *, current_user_id: int
    ) -> Reservation:
        """Transition demandée par le client : `annulee` ou `terminee` (clôture du prêt)."""
        if statut == "terminee":
            return self.cloturer(reservation_id, current_user_id=current_user_id)
        return self.annuler(reservation_id, current_user_id=current_user_id)

    def cloturer(self, reservation_id: int, *, current_user_id: int) -> Reservation:
        """Le prêt est terminé : seul le propriétaire du matériel le déclare, et seulement pour
        une réservation encore active. C'est ce statut qui ouvre le droit à un avis."""
        reservation = self.get(reservation_id)
        if current_user_id != reservation.item.owner_id:
            raise AccesRefuse("Seul le propriétaire du matériel peut clôturer le prêt")
        if reservation.statut != "active":
            libelle = LIBELLES_STATUT[reservation.statut]
            raise ConflitMetier(
                f"Réservation {reservation_id} déjà {libelle} : impossible de la clôturer"
            )
        reservation.statut = "terminee"
        return self.reservations.save(reservation)
