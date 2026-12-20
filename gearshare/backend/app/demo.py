"""Données de démonstration : trois comptes, cinq objets et des prêts à toutes les étapes, pour
essayer GearShare sans rien créer à la main.

    docker compose exec backend python -m app.demo

Tout passe par les services : les données respectent les mêmes règles que celles créées depuis
le site. Relancer la commande ne crée rien en double.
"""

from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.item import Item
from app.models.reservation import Reservation
from app.models.user import User
from app.repositories.avis import AvisRepository
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository
from app.repositories.user import UserRepository
from app.services.auth import AuthService
from app.services.avis import AvisService
from app.services.item import ItemService
from app.services.reservation import ReservationService

# Mot de passe commun aux comptes de démonstration, écrit aussi dans le README. Il ne protège
# que des données fictives, sur une base locale.
MOT_DE_PASSE_DEMO = "gearshare-demo"
COMPTES_DEMO = {
    "alice": ("alice@gearshare.fr", "Alice"),
    "bob": ("bob@gearshare.fr", "Bob"),
    "chloe": ("chloe@gearshare.fr", "Chloé"),
}


def charger(db: Session) -> bool:
    """Crée les données de démonstration. Renvoie False, sans rien écrire, si elles existent
    déjà. Ne fait que flush() : la validation appartient à l'appelant."""
    users = UserRepository(db)
    if users.get_by_email(COMPTES_DEMO["alice"][0]) is not None:
        return False

    auth = AuthService(users)
    items = ItemService(ItemRepository(db), AvisRepository(db))
    reservations = ReservationService(ReservationRepository(db), ItemRepository(db))
    avis = AvisService(AvisRepository(db), ReservationRepository(db))

    comptes: dict[str, User] = {
        cle: auth.register(email=email, password=MOT_DE_PASSE_DEMO, display_name=nom)
        for cle, (email, nom) in COMPTES_DEMO.items()
    }
    alice, bob, chloe = comptes["alice"], comptes["bob"], comptes["chloe"]

    def objet(proprietaire: User, titre: str, description: str, tarif: str, **champs) -> Item:
        data = {"titre": titre, "description": description, "tarif_jour": Decimal(tarif)}
        return items.creer({**data, **champs}, owner_id=proprietaire.id)

    perceuse = objet(
        alice, "Perceuse sans fil", "Bosch 18 V, deux batteries et un coffret de forets.", "5"
    )
    projecteur = objet(
        alice, "Vidéoprojecteur", "Full HD, câble HDMI fourni, idéal pour une soutenance.", "8"
    )
    tente = objet(alice, "Tente 2 places", "Montage en cinq minutes, sac de transport inclus.", "4")
    appareil = objet(bob, "Appareil photo reflex", "Canon EOS avec objectif 18-55 mm.", "10")
    objet(chloe, "Calculatrice graphique", "TI-83 Premium CE.", "2", disponible=False)

    aujourd_hui = date.today()

    def pret(item: Item, emprunteur: User, debut: int, duree: int) -> Reservation:
        """Réservation de `duree` jours, commençant `debut` jours après aujourd'hui."""
        return reservations.creer(
            item_id=item.id,
            borrower_id=emprunteur.id,
            debut=aujourd_hui + timedelta(days=debut),
            fin=aujourd_hui + timedelta(days=debut + duree),
        )

    def termine(reservation: Reservation) -> Reservation:
        return reservations.cloturer(reservation.id, current_user_id=reservation.item.owner_id)

    # Prêt terminé, avis laissé des deux côtés.
    r = termine(pret(perceuse, bob, -30, 2))
    avis.creer(
        reservation_id=r.id, auteur_id=bob.id, note=5, commentaire="Parfaite, batteries chargées."
    )
    avis.noter_emprunteur(
        reservation_id=r.id, auteur_id=alice.id, note=5, commentaire="Rendue propre et à l'heure."
    )

    # Prêt terminé : Chloé a donné son avis, Alice n'a pas encore noté Chloé.
    r = termine(pret(perceuse, chloe, -20, 2))
    avis.creer(
        reservation_id=r.id, auteur_id=chloe.id, note=4, commentaire="Très bien, un peu lourde."
    )

    # Prêt terminé : Bob n'a pas encore laissé son avis.
    termine(pret(projecteur, bob, -10, 1))

    # Réservation à venir : Alice peut la clôturer, Bob peut l'annuler.
    pret(tente, bob, 7, 3)

    # Alice emprunte aussi : elle a un historique d'emprunts et une réputation d'emprunteuse.
    r = termine(pret(appareil, alice, -15, 3))
    avis.creer(
        reservation_id=r.id,
        auteur_id=alice.id,
        note=4,
        commentaire="Bonnes photos, objectif un peu juste.",
    )
    avis.noter_emprunteur(reservation_id=r.id, auteur_id=bob.id, note=5, commentaire=None)

    return True


def main() -> None:
    db = SessionLocal()
    try:
        cree = charger(db)
        db.commit()
    finally:
        db.close()
    if cree:
        print("Données de démonstration chargées.")
        print(f"Comptes (mot de passe : {MOT_DE_PASSE_DEMO}) :")
        for email, nom in COMPTES_DEMO.values():
            print(f"  {nom:<6} {email}")
        print("Site : http://localhost:8080")
    else:
        print("Données de démonstration déjà présentes : rien à faire.")


if __name__ == "__main__":
    main()
