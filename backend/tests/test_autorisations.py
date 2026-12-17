"""La matrice d'autorisation, ligne par ligne : anonyme, propriétaire, autre utilisateur.

Ce sont les tests qu'un refactoring casse sans bruit : retirer `current_user` d'une route ne fait
échouer aucun test nominal, seulement ceux-ci.
"""

from typing import Any

import pytest
from fastapi.testclient import TestClient

ITEM = {"titre": "Vélo pliant", "tarif_jour": 6}
RESA = {"date_debut": "2030-10-01", "date_fin": "2030-10-03"}


# --- Routes publiques -----------------------------------------------------------------------


@pytest.mark.parametrize("url", ["/items", "/health"])
def test_lecture_publique_sans_jeton(client: TestClient, item_velo: dict[str, Any], url: str) -> None:
    assert client.get(url).status_code == 200


def test_detail_d_un_item_public(client: TestClient, item_velo: dict[str, Any]) -> None:
    assert client.get(f"/items/{item_velo['id']}").status_code == 200


# --- POST /items : authentifié ----------------------------------------------------------------


def test_anonyme_ne_peut_pas_publier(client: TestClient) -> None:
    response = client.post("/items", json=ITEM)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_authentifie_peut_publier(client_bob: TestClient) -> None:
    assert client_bob.post("/items", json=ITEM).status_code == 201


# --- PUT / PATCH / DELETE /items/{id} : propriétaire uniquement ------------------------------

ECRITURES_ITEM = [
    ("put", ITEM, 200),
    ("patch", {"titre": "Vélo pliant"}, 200),
    ("delete", None, 204),
]


@pytest.mark.parametrize(("methode", "corps", "_succes"), ECRITURES_ITEM)
def test_ecriture_item_anonyme_401(
    client: TestClient, item_velo: dict[str, Any], methode: str, corps: Any, _succes: int
) -> None:
    kwargs = {"json": corps} if corps is not None else {}
    response = getattr(client, methode)(f"/items/{item_velo['id']}", **kwargs)

    assert response.status_code == 401


@pytest.mark.parametrize(("methode", "corps", "succes"), ECRITURES_ITEM)
def test_ecriture_item_proprietaire_autorisee(
    client_alice: TestClient, item_velo: dict[str, Any], methode: str, corps: Any, succes: int
) -> None:
    kwargs = {"json": corps} if corps is not None else {}
    response = getattr(client_alice, methode)(f"/items/{item_velo['id']}", **kwargs)

    assert response.status_code == succes


@pytest.mark.parametrize(("methode", "corps", "_succes"), ECRITURES_ITEM)
def test_ecriture_item_autre_utilisateur_403(
    client_alice: TestClient,
    client_bob: TestClient,
    item_velo: dict[str, Any],
    methode: str,
    corps: Any,
    _succes: int,
) -> None:
    kwargs = {"json": corps} if corps is not None else {}
    response = getattr(client_bob, methode)(f"/items/{item_velo['id']}", **kwargs)

    assert response.status_code == 403
    # Et l'item d'Alice n'a pas bougé.
    assert client_alice.get(f"/items/{item_velo['id']}").json() == {**item_velo, "note_moyenne": None, "nb_avis": 0}


def test_autre_utilisateur_sur_item_inexistant_404(client_bob: TestClient) -> None:
    # 404 avant 403 : l'existence d'un item est publique (GET /items), rien à cacher.
    assert client_bob.delete("/items/999").status_code == 404


# --- /reservations : authentifié --------------------------------------------------------------


def test_anonyme_ne_peut_pas_reserver(client: TestClient, item_velo: dict[str, Any]) -> None:
    assert client.post("/reservations", json={"item_id": item_velo["id"], **RESA}).status_code == 401


def test_autre_utilisateur_peut_reserver(client_bob: TestClient, item_velo: dict[str, Any]) -> None:
    response = client_bob.post("/reservations", json={"item_id": item_velo["id"], **RESA})

    assert response.status_code == 201


@pytest.mark.parametrize("url", ["/reservations", "/reservations/{id}"])
def test_anonyme_ne_peut_pas_lire_les_reservations(
    client: TestClient, reservation_active: dict[str, Any], url: str
) -> None:
    assert client.get(url.format(id=reservation_active["id"])).status_code == 401


@pytest.mark.parametrize("qui", ["client_bob", "client_alice"])
def test_authentifie_peut_lire_les_reservations(
    reservation_active: dict[str, Any], qui: str, request: pytest.FixtureRequest
) -> None:
    client: TestClient = request.getfixturevalue(qui)

    assert client.get(f"/reservations/{reservation_active['id']}").status_code == 200


# --- PATCH /reservations/{id} : emprunteur ou propriétaire du matériel ------------------------


def test_annulation_anonyme_401(client: TestClient, reservation_active: dict[str, Any]) -> None:
    response = client.patch(f"/reservations/{reservation_active['id']}", json={"statut": "annulee"})

    assert response.status_code == 401


@pytest.mark.parametrize("qui", ["client_bob", "client_alice"], ids=["emprunteur", "proprietaire"])
def test_annulation_emprunteur_ou_proprietaire_200(
    reservation_active: dict[str, Any], qui: str, request: pytest.FixtureRequest
) -> None:
    client: TestClient = request.getfixturevalue(qui)

    response = client.patch(f"/reservations/{reservation_active['id']}", json={"statut": "annulee"})

    assert response.status_code == 200


def test_annulation_par_un_tiers_403(
    client_chloe: TestClient, client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    url = f"/reservations/{reservation_active['id']}"

    response = client_chloe.patch(url, json={"statut": "annulee"})

    assert response.status_code == 403
    assert client_bob.get(url).json()["statut"] == "active"


# --- GET /auth/me : authentifié ----------------------------------------------------------------


def test_me_anonyme_401(client: TestClient) -> None:
    assert client.get("/auth/me").status_code == 401


def test_deux_clients_ont_deux_identites(client_alice: TestClient, client_bob: TestClient) -> None:
    # Garde-fou sur les fixtures elles-mêmes : instances distinctes, identités distinctes.
    assert client_alice.get("/auth/me").json()["display_name"] == "Alice"
    assert client_bob.get("/auth/me").json()["display_name"] == "Bob"
