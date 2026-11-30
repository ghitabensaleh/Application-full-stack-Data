"""Contrat HTTP de /reservations. Les règles métier et leurs cas limites sont testés une seule
fois, dans le service (test_services.py) ; ici, on vérifie les codes et les corps. Les cas
d'autorisation (anonyme / propriétaire / autre) sont dans test_autorisations.py."""

from typing import Any, Callable
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from app.models import User


def _payload(item_id: int, debut: str = "2030-09-01", fin: str = "2030-09-05") -> dict:
    return {"item_id": item_id, "date_debut": debut, "date_fin": fin}


# --- Création -------------------------------------------------------------------------------


def test_creer_reservation_renvoie_201_au_statut_active(
    client_bob: TestClient, item_velo: dict[str, Any], bob: User
) -> None:
    response = client_bob.post("/reservations", json=_payload(item_velo["id"]))

    assert response.status_code == 201
    corps = response.json()
    assert corps["statut"] == "active"
    assert corps["item_id"] == item_velo["id"]
    assert corps["borrower_id"] == bob.id  # l'emprunteur vient du jeton


def test_reservation_creee_est_relisible(
    client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    response = client_bob.get(f"/reservations/{reservation_active['id']}")

    assert response.status_code == 200
    assert response.json() == reservation_active


@pytest.mark.parametrize(
    ("debut", "fin"),
    [("2030-09-05", "2030-09-05"), ("2030-09-05", "2030-09-01")],
    ids=["dates_egales", "dates_inversees"],
)
def test_date_fin_pas_apres_date_debut_renvoie_422(
    client_bob: TestClient, item_velo: dict[str, Any], debut: str, fin: str
) -> None:
    response = client_bob.post("/reservations", json=_payload(item_velo["id"], debut, fin))

    assert response.status_code == 422


@pytest.mark.parametrize(
    ("modif", "champ_en_erreur"),
    [
        ({"item_id": 0}, "item_id"),
        ({"date_debut": "pas-une-date"}, "date_debut"),
        ({"commentaire": "merci"}, "commentaire"),
        # L'emprunteur vient du jeton : un borrower_id dans le corps est refusé, pas ignoré.
        ({"borrower_id": 1}, "borrower_id"),
    ],
)
def test_creation_reservation_invalide_renvoie_422(
    client_bob: TestClient, modif: dict[str, Any], champ_en_erreur: str
) -> None:
    response = client_bob.post("/reservations", json={**_payload(1), **modif})

    assert response.status_code == 422
    champs = [erreur["loc"][-1] for erreur in response.json()["detail"]]
    assert champ_en_erreur in champs


def test_reserver_un_item_absent_renvoie_404(client_bob: TestClient) -> None:
    assert client_bob.post("/reservations", json=_payload(999)).status_code == 404


def test_creneau_deja_pris_renvoie_409(
    client_chloe: TestClient, reservation_active: dict[str, Any]
) -> None:
    response = client_chloe.post(
        "/reservations", json=_payload(reservation_active["item_id"], "2030-09-03", "2030-09-08")
    )

    assert response.status_code == 409
    assert "déjà réservé" in response.json()["detail"]


# --- Liste et lecture -----------------------------------------------------------------------


def test_lister_filtre_par_item(
    client_alice: TestClient, client_bob: TestClient, item_velo: dict[str, Any]
) -> None:
    autre = client_alice.post("/items", json={"titre": "Perceuse", "tarif_jour": 5}).json()
    client_bob.post("/reservations", json=_payload(item_velo["id"]))
    client_bob.post("/reservations", json=_payload(autre["id"]))

    response = client_bob.get("/reservations", params={"item_id": item_velo["id"]})

    assert response.status_code == 200
    assert [r["item_id"] for r in response.json()] == [item_velo["id"]]


def test_lister_respecte_skip_et_limit(client_bob: TestClient, item_velo: dict[str, Any]) -> None:
    for jour in (1, 10, 20):
        client_bob.post("/reservations", json=_payload(
            item_velo["id"], f"2030-09-{jour:02d}", f"2030-09-{jour + 2:02d}"))

    response = client_bob.get("/reservations", params={"skip": 1, "limit": 1})

    assert [r["date_debut"] for r in response.json()] == ["2030-09-10"]


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 101}, {"item_id": 0}, {"skip": -1}])
def test_lister_avec_parametre_invalide_renvoie_422(
    client_bob: TestClient, params: dict[str, Any]
) -> None:
    assert client_bob.get("/reservations", params=params).status_code == 422


def test_lire_reservation_absente_renvoie_404(client_bob: TestClient) -> None:
    assert client_bob.get("/reservations/999").status_code == 404


# --- Annulation (PATCH) ---------------------------------------------------------------------


def test_annuler_passe_le_statut_a_annulee(
    client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    url = f"/reservations/{reservation_active['id']}"

    response = client_bob.patch(url, json={"statut": "annulee"})

    assert response.status_code == 200
    assert response.json()["statut"] == "annulee"
    assert client_bob.get(url).json()["statut"] == "annulee"  # persisté


def test_annuler_une_reservation_deja_annulee_renvoie_409(
    client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    url = f"/reservations/{reservation_active['id']}"
    client_bob.patch(url, json={"statut": "annulee"})

    response = client_bob.patch(url, json={"statut": "annulee"})

    assert response.status_code == 409
    assert client_bob.get(url).json()["statut"] == "annulee"


def test_annuler_reservation_absente_renvoie_404(client_bob: TestClient) -> None:
    assert client_bob.patch("/reservations/999", json={"statut": "annulee"}).status_code == 404


@pytest.mark.parametrize("payload", [{"statut": "active"}, {"statut": "terminee"}, {}])
def test_patch_avec_un_autre_statut_renvoie_422(
    client_bob: TestClient, reservation_active: dict[str, Any], payload: dict[str, Any]
) -> None:
    response = client_bob.patch(f"/reservations/{reservation_active['id']}", json=payload)

    assert response.status_code == 422


def test_annulation_reussit_meme_si_la_notification_echoue(
    client_bob: TestClient,
    reservation_active: dict[str, Any],
    override_reservation_service: Callable[..., None],
) -> None:
    override_reservation_service(notifier=Mock(side_effect=ConnectionError("SMTP injoignable")))

    response = client_bob.patch(
        f"/reservations/{reservation_active['id']}", json={"statut": "annulee"}
    )

    assert response.status_code == 200
    assert response.json()["statut"] == "annulee"
