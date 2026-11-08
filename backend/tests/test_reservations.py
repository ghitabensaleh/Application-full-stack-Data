from datetime import date
from typing import Any
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from app.routers import reservations
from tests.conftest import Storage


def _payload(item_id: int = 1, debut: str = "2030-09-01", fin: str = "2030-09-05") -> dict:
    return {"item_id": item_id, "date_debut": debut, "date_fin": fin}


# --- Création -------------------------------------------------------------------------------


def test_creer_reservation_renvoie_201_au_statut_active(
    client: TestClient, item_velo: dict[str, Any]
) -> None:
    response = client.post("/reservations", json=_payload(item_velo["id"]))

    assert response.status_code == 201
    corps = response.json()
    assert corps["statut"] == "active"
    assert corps["item_id"] == item_velo["id"]


def test_reservation_creee_est_relisible(
    client: TestClient, reservation_active: dict[str, Any]
) -> None:
    response = client.get(f"/reservations/{reservation_active['id']}")

    assert response.status_code == 200
    assert response.json() == reservation_active


@pytest.mark.parametrize(
    ("debut", "fin"),
    [("2030-09-05", "2030-09-05"), ("2030-09-05", "2030-09-01")],
    ids=["dates_egales", "dates_inversees"],
)
def test_date_fin_pas_apres_date_debut_renvoie_422(
    client: TestClient, debut: str, fin: str
) -> None:
    response = client.post("/reservations", json=_payload(debut=debut, fin=fin))

    assert response.status_code == 422


@pytest.mark.parametrize(
    ("payload", "champ_en_erreur"),
    [
        ({"item_id": 0, "date_debut": "2030-09-01", "date_fin": "2030-09-05"}, "item_id"),
        ({"item_id": 1, "date_debut": "pas-une-date", "date_fin": "2030-09-05"}, "date_debut"),
        ({"item_id": 1, "date_debut": "2030-09-01"}, "date_fin"),
        ({**_payload(), "commentaire": "merci"}, "commentaire"),
    ],
)
def test_creation_reservation_invalide_renvoie_422(
    client: TestClient, payload: dict[str, Any], champ_en_erreur: str
) -> None:
    response = client.post("/reservations", json=payload)

    assert response.status_code == 422
    champs = [erreur["loc"][-1] for erreur in response.json()["detail"]]
    assert champ_en_erreur in champs


# --- Liste et lecture -----------------------------------------------------------------------


def test_lister_filtre_par_item(client: TestClient, storage: Storage) -> None:
    for i, item_id in enumerate([1, 2, 1], start=1):
        storage.reservations[i] = {"id": i, "item_id": item_id, "date_debut": date(2030, 9, 1),
                                   "date_fin": date(2030, 9, 5), "statut": "active"}

    response = client.get("/reservations", params={"item_id": 1})

    assert response.status_code == 200
    assert [r["id"] for r in response.json()] == [1, 3]


def test_lister_respecte_limit(client: TestClient, storage: Storage) -> None:
    for i in range(1, 6):
        storage.reservations[i] = {"id": i, "item_id": 1, "date_debut": date(2030, 9, 1),
                                   "date_fin": date(2030, 9, 5), "statut": "active"}

    assert len(client.get("/reservations", params={"limit": 2}).json()) == 2


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 101}, {"item_id": 0}])
def test_lister_avec_parametre_invalide_renvoie_422(
    client: TestClient, params: dict[str, Any]
) -> None:
    assert client.get("/reservations", params=params).status_code == 422


def test_lire_reservation_absente_renvoie_404(client: TestClient) -> None:
    assert client.get("/reservations/999").status_code == 404


# --- Annulation -----------------------------------------------------------------------------


def test_annuler_passe_le_statut_a_annulee(
    client: TestClient, reservation_active: dict[str, Any]
) -> None:
    response = client.post(f"/reservations/{reservation_active['id']}/annuler")

    assert response.status_code == 200
    assert response.json()["statut"] == "annulee"
    # Effet de bord : le statut est persisté, pas seulement renvoyé.
    assert client.get(f"/reservations/{reservation_active['id']}").json()["statut"] == "annulee"


def test_annuler_une_reservation_deja_annulee_renvoie_409(
    client: TestClient, reservation_active: dict[str, Any]
) -> None:
    # Given : la réservation a déjà été annulée.
    reservation_id = reservation_active["id"]
    client.post(f"/reservations/{reservation_id}/annuler")

    # When : on demande une seconde annulation.
    response = client.post(f"/reservations/{reservation_id}/annuler")

    # Then : l'API refuse avec un conflit, et la réservation reste annulée.
    assert response.status_code == 409
    assert "detail" in response.json()
    assert client.get(f"/reservations/{reservation_id}").json()["statut"] == "annulee"


def test_annuler_reservation_absente_renvoie_404(client: TestClient) -> None:
    assert client.post("/reservations/999/annuler").status_code == 404


# --- Notification (effet de bord mocké) -----------------------------------------------------


def test_annulation_envoie_une_notification(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, reservation_active: dict[str, Any]
) -> None:
    notifier = Mock()
    monkeypatch.setattr(reservations, "envoyer_notification_annulation", notifier)

    response = client.post(f"/reservations/{reservation_active['id']}/annuler")

    assert response.status_code == 200
    notifier.assert_called_once_with(reservation_id=reservation_active["id"])


def test_double_annulation_n_envoie_qu_une_notification(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, reservation_active: dict[str, Any]
) -> None:
    notifier = Mock()
    monkeypatch.setattr(reservations, "envoyer_notification_annulation", notifier)

    client.post(f"/reservations/{reservation_active['id']}/annuler")
    client.post(f"/reservations/{reservation_active['id']}/annuler")

    notifier.assert_called_once()


def test_annulation_reussit_meme_si_la_notification_echoue(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, reservation_active: dict[str, Any]
) -> None:
    notifier = Mock(side_effect=ConnectionError("serveur mail injoignable"))
    monkeypatch.setattr(reservations, "envoyer_notification_annulation", notifier)

    response = client.post(f"/reservations/{reservation_active['id']}/annuler")

    assert response.status_code == 200
    assert response.json()["statut"] == "annulee"


# --- Annulation par PATCH (contrat utilisé par le frontend, séance 4) ------------------------


def test_patch_statut_annulee_annule_la_reservation(
    client: TestClient, reservation_active: dict[str, Any]
) -> None:
    response = client.patch(
        f"/reservations/{reservation_active['id']}", json={"statut": "annulee"}
    )

    assert response.status_code == 200
    assert response.json()["statut"] == "annulee"


def test_patch_sur_reservation_deja_annulee_renvoie_409(
    client: TestClient, reservation_active: dict[str, Any]
) -> None:
    url = f"/reservations/{reservation_active['id']}"
    client.patch(url, json={"statut": "annulee"})

    assert client.patch(url, json={"statut": "annulee"}).status_code == 409


def test_patch_sur_reservation_absente_renvoie_404(client: TestClient) -> None:
    assert client.patch("/reservations/999", json={"statut": "annulee"}).status_code == 404


@pytest.mark.parametrize("payload", [{"statut": "active"}, {"statut": "terminee"}, {}])
def test_patch_avec_un_autre_statut_renvoie_422(
    client: TestClient, reservation_active: dict[str, Any], payload: dict[str, Any]
) -> None:
    response = client.patch(f"/reservations/{reservation_active['id']}", json=payload)

    assert response.status_code == 422
