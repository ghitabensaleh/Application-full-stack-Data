from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.schemas.item import ItemCreate, ItemUpdate
from app.schemas.reservation import ReservationCreate, ReservationUpdate


def test_reservation_valide_est_acceptee() -> None:
    reservation = ReservationCreate(
        item_id=1, borrower_id=2, date_debut=date(2030, 9, 1), date_fin=date(2030, 9, 5)
    )

    assert reservation.date_fin > reservation.date_debut


def test_dates_inversees_sont_refusees_par_le_schema() -> None:
    with pytest.raises(ValidationError, match="date_fin"):
        ReservationCreate(item_id=1, borrower_id=2,
                          date_debut=date(2030, 9, 5), date_fin=date(2030, 9, 1))


def test_seule_l_annulation_est_acceptee_en_patch() -> None:
    assert ReservationUpdate(statut="annulee").statut == "annulee"
    with pytest.raises(ValidationError):
        ReservationUpdate(statut="active")


def test_item_update_sans_champ_est_vide() -> None:
    # Protège le PATCH : sans exclude_unset, description serait écrasée par None.
    assert ItemUpdate().model_dump(exclude_unset=True) == {}


def test_item_update_garde_seulement_les_champs_envoyes() -> None:
    assert ItemUpdate(titre="Vélo pliant").model_dump(exclude_unset=True) == {
        "titre": "Vélo pliant"
    }


def test_item_create_refuse_un_champ_inconnu() -> None:
    with pytest.raises(ValidationError):
        ItemCreate(owner_id=1, titre="Vélo", tarif_jour=8.5, couleur="rouge")


def test_tarif_est_un_decimal_exact() -> None:
    # 0.1 + 0.2 en float donne 0.30000000000000004 ; en Decimal, exactement 0.30.
    item = ItemCreate(owner_id=1, titre="Vélo", tarif_jour="0.30")

    assert item.tarif_jour == Decimal("0.30")
