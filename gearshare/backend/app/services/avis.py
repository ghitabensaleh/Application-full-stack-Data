from app.core.exceptions import AccesRefuse, ConflitMetier, RessourceIntrouvable
from app.models.avis import CIBLE_EMPRUNTEUR, CIBLE_OBJET, Avis
from app.repositories.avis import AvisRepository
from app.repositories.reservation import ReservationRepository


class AvisService:
    """Règles de la feature avis. Ne connaît pas HTTP."""

    def __init__(self, avis: AvisRepository, reservations: ReservationRepository) -> None:
        self.avis = avis
        self.reservations = reservations

    def creer(
        self, *, reservation_id: int, auteur_id: int, note: int, commentaire: str | None
    ) -> Avis:
        """auteur_id est l'utilisateur connecté : il vient du jeton, jamais du corps."""
        reservation = self.reservations.get(reservation_id)
        if reservation is None:
            raise RessourceIntrouvable(f"Réservation {reservation_id} introuvable")
        if auteur_id != reservation.borrower_id:
            raise AccesRefuse("Seul l'emprunteur peut laisser un avis sur ce prêt")
        # Rien n'empêche de réserver son propre objet : sans ce contrôle, un propriétaire
        # pourrait noter son propre matériel et gonfler la réputation de son annonce.
        if auteur_id == reservation.item.owner_id:
            raise ConflitMetier("Vous ne pouvez pas noter votre propre matériel")
        if reservation.statut != "terminee":
            raise ConflitMetier("Le prêt n'est pas terminé : impossible de laisser un avis")
        # Vérifié ici pour un message clair ; la contrainte UNIQUE de la base reste le rempart.
        if self.avis.get_par_reservation(reservation_id, CIBLE_OBJET) is not None:
            raise ConflitMetier("Un avis a déjà été laissé sur ce prêt")
        return self.avis.add(
            Avis(
                reservation_id=reservation_id,
                cible=CIBLE_OBJET,
                note=note,
                commentaire=commentaire,
            )
        )

    def noter_emprunteur(
        self, *, reservation_id: int, auteur_id: int, note: int, commentaire: str | None
    ) -> Avis:
        """Le propriétaire de l'objet note l'emprunteur d'un prêt terminé : l'autorisation
        inverse de creer(). auteur_id vient du jeton, jamais du corps."""
        reservation = self.reservations.get(reservation_id)
        if reservation is None:
            raise RessourceIntrouvable(f"Réservation {reservation_id} introuvable")
        if auteur_id != reservation.item.owner_id:
            raise AccesRefuse("Seul le propriétaire du matériel peut noter l'emprunteur")
        # Rien n'empêche de réserver son propre objet : sans ce contrôle, un propriétaire
        # pourrait se donner une note d'emprunteur et gonfler sa réputation.
        if reservation.borrower_id == auteur_id:
            raise ConflitMetier("Vous ne pouvez pas vous noter vous-même")
        if reservation.statut != "terminee":
            raise ConflitMetier("Le prêt n'est pas terminé : impossible de noter l'emprunteur")
        # Vérifié ici pour un message clair ; la contrainte UNIQUE de la base reste le rempart.
        if self.avis.get_par_reservation(reservation_id, CIBLE_EMPRUNTEUR) is not None:
            raise ConflitMetier("L'emprunteur de ce prêt a déjà été noté")
        return self.avis.add(
            Avis(
                reservation_id=reservation_id,
                cible=CIBLE_EMPRUNTEUR,
                note=note,
                commentaire=commentaire,
            )
        )

    def reputations_emprunteurs(self, borrower_ids: set[int]) -> dict[int, tuple[float, int]]:
        """Réputation d'emprunteur (moyenne arrondie à une décimale, nombre de notes) par
        utilisateur ; absent du résultat = jamais noté."""
        reputations = self.avis.reputations_emprunteurs(borrower_ids)
        return {
            user_id: (round(moyenne, 1), nombre)
            for user_id, (moyenne, nombre) in reputations.items()
        }

    def emprunts_deja_notes(self, reservation_ids: list[int]) -> set[int]:
        """Réservations dont l'emprunteur a déjà laissé son avis sur l'objet."""
        return self.avis.reservations_notees(reservation_ids, CIBLE_OBJET)

    def prets_deja_notes(self, reservation_ids: list[int]) -> set[int]:
        """Réservations dont le prêteur a déjà noté l'emprunteur."""
        return self.avis.reservations_notees(reservation_ids, CIBLE_EMPRUNTEUR)
