from datetime import date

import pytest
from pydantic import ValidationError

from app.schemas.item import ItemCreate, ItemUpdate
from app.schemas.reservation import ReservationCreate


def test_reservation_valide_est_acceptee() -> None:
    reservation = ReservationCreate(
        item_id=1, date_debut=date(2030, 9, 1), date_fin=date(2030, 9, 5)
    )

    assert reservation.date_fin > reservation.date_debut


def test_dates_inversees_sont_refusees_par_le_schema() -> None:
    with pytest.raises(ValidationError, match="date_fin"):
        ReservationCreate(item_id=1, date_debut=date(2030, 9, 5), date_fin=date(2030, 9, 1))


def test_item_update_sans_champ_est_vide() -> None:
    # Protège le PATCH : sans exclude_unset, description serait écrasée par None.
    assert ItemUpdate().model_dump(exclude_unset=True) == {}


def test_item_update_garde_seulement_les_champs_envoyes() -> None:
    assert ItemUpdate(titre="Vélo pliant").model_dump(exclude_unset=True) == {
        "titre": "Vélo pliant"
    }


def test_item_create_refuse_un_champ_inconnu() -> None:
    with pytest.raises(ValidationError):
        ItemCreate(titre="Vélo", tarif_jour=8.5, couleur="rouge")


def test_item_create_disponible_par_defaut() -> None:
    assert ItemCreate(titre="Vélo", tarif_jour=8.5).disponible is True
