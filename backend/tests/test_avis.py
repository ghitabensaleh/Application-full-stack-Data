"""Feature « avis sur les prêts terminés » : un test par critère d'acceptation de
docs/features/avis/fiche.md, nommé test_ac_<story>_<critère>_...

Acteurs : Alice possède le vélo (item_velo), Bob l'emprunte (reservation_active), Chloé est
une tierce personne.
"""

from typing import Any

import pytest
from fastapi.testclient import TestClient


def _cloturer(client: TestClient, reservation_id: int):
    return client.patch(f"/reservations/{reservation_id}", json={"statut": "terminee"})


# --- US-01 : clôturer un prêt ---------------------------------------------------------------


def test_ac_01_1_le_proprietaire_cloture_une_reservation_active(
    client_alice: TestClient, reservation_active: dict[str, Any]
) -> None:
    response = _cloturer(client_alice, reservation_active["id"])

    assert response.status_code == 200
    assert response.json()["statut"] == "terminee"
    relu = client_alice.get(f"/reservations/{reservation_active['id']}").json()
    assert relu["statut"] == "terminee"


def test_ac_01_2_cloture_refusee_sans_connexion(
    client: TestClient, reservation_active: dict[str, Any]
) -> None:
    response = _cloturer(client, reservation_active["id"])

    assert response.status_code == 401


@pytest.mark.parametrize("qui", ["client_bob", "client_chloe"], ids=["emprunteur", "tiers"])
def test_ac_01_3_cloture_refusee_si_pas_proprietaire(
    reservation_active: dict[str, Any], qui: str, request: pytest.FixtureRequest
) -> None:
    client: TestClient = request.getfixturevalue(qui)

    response = _cloturer(client, reservation_active["id"])

    assert response.status_code == 403
    relu = client.get(f"/reservations/{reservation_active['id']}").json()
    assert relu["statut"] == "active"


@pytest.mark.parametrize("statut_avant", ["annulee", "terminee"])
def test_ac_01_4_cloture_refusee_si_reservation_pas_active(
    client_alice: TestClient, reservation_active: dict[str, Any], statut_avant: str
) -> None:
    url = f"/reservations/{reservation_active['id']}"
    assert client_alice.patch(url, json={"statut": statut_avant}).status_code == 200

    response = _cloturer(client_alice, reservation_active["id"])

    assert response.status_code == 409
    assert client_alice.get(url).json()["statut"] == statut_avant


def test_ac_01_5_cloture_d_une_reservation_inexistante(client_alice: TestClient) -> None:
    assert _cloturer(client_alice, 999).status_code == 404
