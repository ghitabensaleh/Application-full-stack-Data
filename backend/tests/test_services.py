"""Règles métier de ReservationService, testées sans HTTP, sur la vraie base de test.

Le repository n'est PAS mocké : un faux repository ne dirait jamais que la requête de
chevauchement rate le cas englobant.
"""

from datetime import date
from decimal import Decimal
from unittest.mock import Mock

import pytest
from sqlalchemy.orm import Session

from app.core.exceptions import (
    AccesRefuse,
    ConflitMetier,
    RessourceIntrouvable,
)
from app.models import Item, Reservation, User
from app.repositories.avis import AvisRepository
from app.repositories.item import ItemRepository
from app.services.item import ItemService
from app.services.reservation import ReservationService
from tests.conftest import reservation_service


@pytest.fixture
def velo(db: Session, alice: User) -> Item:
    item = Item(owner_id=alice.id, titre="Vélo de ville", tarif_jour=Decimal("8.50"))
    db.add(item)
    db.flush()
    return item


@pytest.fixture
def service(db: Session) -> ReservationService:
    return reservation_service(db)


@pytest.fixture
def reservation_du_1_au_5(service: ReservationService, velo: Item, bob: User) -> Reservation:
    return service.creer(item_id=velo.id, borrower_id=bob.id,
                         debut=date(2030, 9, 1), fin=date(2030, 9, 5))


# Les cas de docs/cas-tests-chevauchement.md, face à une réservation active du 1er au 5.
@pytest.mark.parametrize(
    ("debut", "fin", "chevauche"),
    [
        ("2030-08-25", "2030-08-30", False),  # avant
        ("2030-09-07", "2030-09-10", False),  # après
        ("2030-08-28", "2030-09-03", True),  # partiel au début
        ("2030-09-03", "2030-09-08", True),  # partiel à la fin
        ("2030-08-28", "2030-09-10", True),  # englobant
        ("2030-09-02", "2030-09-04", True),  # inclus
        ("2030-09-01", "2030-09-05", True),  # identique
        ("2030-09-05", "2030-09-08", False),  # jointif après : commence le jour de la fin
        ("2030-08-28", "2030-09-01", False),  # jointif avant : finit le jour du début
    ],
    ids=["avant", "apres", "partiel_debut", "partiel_fin", "englobant", "inclus", "identique",
         "jointif_apres", "jointif_avant"],
)
def test_detection_chevauchement(
    service: ReservationService,
    reservation_du_1_au_5: Reservation,
    chloe: User,
    debut: str,
    fin: str,
    chevauche: bool,
) -> None:
    def creer() -> Reservation:
        return service.creer(item_id=reservation_du_1_au_5.item_id, borrower_id=chloe.id,
                             debut=date.fromisoformat(debut), fin=date.fromisoformat(fin))

    if chevauche:
        with pytest.raises(ConflitMetier, match="déjà réservé"):
            creer()
    else:
        assert creer().statut == "active"


def test_une_reservation_annulee_ne_bloque_pas_le_creneau(
    service: ReservationService, reservation_du_1_au_5: Reservation, bob: User, chloe: User
) -> None:
    service.annuler(reservation_du_1_au_5.id, current_user_id=bob.id)

    reservation = service.creer(item_id=reservation_du_1_au_5.item_id, borrower_id=chloe.id,
                                debut=date(2030, 9, 2), fin=date(2030, 9, 4))

    assert reservation.statut == "active"


def test_reserver_un_item_inexistant_leve_introuvable(service: ReservationService, bob: User) -> None:
    with pytest.raises(RessourceIntrouvable, match="Item 999"):
        service.creer(item_id=999, borrower_id=bob.id, debut=date(2030, 9, 1), fin=date(2030, 9, 2))


def test_reserver_un_item_indisponible_leve_un_conflit(
    service: ReservationService, db: Session, velo: Item, bob: User
) -> None:
    velo.disponible = False
    db.flush()

    with pytest.raises(ConflitMetier, match="pas disponible"):
        service.creer(item_id=velo.id, borrower_id=bob.id, debut=date(2030, 9, 1), fin=date(2030, 9, 2))


@pytest.mark.parametrize("statut", ["annulee", "terminee"])
def test_on_ne_peut_annuler_qu_une_reservation_active(
    service: ReservationService,
    db: Session,
    reservation_du_1_au_5: Reservation,
    bob: User,
    statut: str,
) -> None:
    reservation_du_1_au_5.statut = statut
    db.flush()

    with pytest.raises(ConflitMetier, match="impossible de l'annuler"):
        service.annuler(reservation_du_1_au_5.id, current_user_id=bob.id)


def test_annuler_une_reservation_inexistante_leve_introuvable(
    service: ReservationService, bob: User
) -> None:
    with pytest.raises(RessourceIntrouvable):
        service.annuler(999, current_user_id=bob.id)


@pytest.mark.parametrize("qui", ["bob", "alice"], ids=["emprunteur", "proprietaire_de_l_item"])
def test_emprunteur_et_proprietaire_peuvent_annuler(
    service: ReservationService,
    reservation_du_1_au_5: Reservation,
    qui: str,
    request: pytest.FixtureRequest,
) -> None:
    user: User = request.getfixturevalue(qui)

    assert service.annuler(reservation_du_1_au_5.id, current_user_id=user.id).statut == "annulee"


def test_un_tiers_ne_peut_pas_annuler(
    service: ReservationService, reservation_du_1_au_5: Reservation, chloe: User
) -> None:
    with pytest.raises(AccesRefuse):
        service.annuler(reservation_du_1_au_5.id, current_user_id=chloe.id)


def test_supprimer_l_item_d_un_autre_leve_acces_refuse(
    db: Session, velo: Item, bob: User
) -> None:
    with pytest.raises(AccesRefuse):
        ItemService(ItemRepository(db), AvisRepository(db)).supprimer(
            velo.id, current_user_id=bob.id
        )


def test_annulation_envoie_une_notification(
    db: Session, reservation_du_1_au_5: Reservation, bob: User
) -> None:
    notifier = Mock()
    service = reservation_service(db, notifier=notifier)

    service.annuler(reservation_du_1_au_5.id, current_user_id=bob.id)

    notifier.assert_called_once_with(reservation_id=reservation_du_1_au_5.id)
