"""Les données de démonstration (app/demo.py) : elles se chargent avec les règles du métier, et
une seconde exécution ne crée rien en double."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.demo import COMPTES_DEMO, MOT_DE_PASSE_DEMO, charger
from app.models import User
from app.models.avis import Avis
from app.models.item import Item
from app.models.reservation import Reservation
from app.repositories.avis import AvisRepository
from app.repositories.user import UserRepository
from app.services.auth import AuthService


def _compter(db: Session, modele: type) -> int:
    return db.scalar(select(func.count()).select_from(modele))


def test_les_donnees_de_demo_se_chargent(db: Session) -> None:
    avant = {m: _compter(db, m) for m in (User, Item, Reservation, Avis)}

    assert charger(db) is True

    ajoutes = {m.__name__: _compter(db, m) - avant[m] for m in avant}
    assert ajoutes == {"User": 3, "Item": 5, "Reservation": 5, "Avis": 5}
    statuts = db.scalars(select(Reservation.statut)).all()
    assert "active" in statuts and "terminee" in statuts
    # La perceuse a deux avis, 5 et 4 : c'est ce que le README annonce.
    perceuse = db.scalar(select(Item).where(Item.titre == "Perceuse sans fil"))
    assert AvisRepository(db).reputation_item(perceuse.id) == (4.5, 2)


def test_les_comptes_de_demo_acceptent_le_mot_de_passe_annonce(db: Session) -> None:
    charger(db)
    auth = AuthService(UserRepository(db))

    for email, _ in COMPTES_DEMO.values():
        assert auth.authenticate(email=email, password=MOT_DE_PASSE_DEMO) is not None


def test_relancer_le_chargement_ne_cree_rien_en_double(db: Session) -> None:
    charger(db)
    nb_users = _compter(db, User)

    assert charger(db) is False
    assert _compter(db, User) == nb_users
