"""Feature « le prêteur note l'emprunteur » : un test par critère d'acceptation de
docs/features/note-emprunteur/fiche.md, nommé test_ac_<story>_<critère>_...

Acteurs : Alice possède le vélo (item_velo), Bob l'emprunte (reservation_active), Chloé est
une tierce personne.
"""

from typing import Any

import pytest
from fastapi.testclient import TestClient


def _cloturer(client: TestClient, reservation_id: int) -> None:
    response = client.patch(f"/reservations/{reservation_id}", json={"statut": "terminee"})
    assert response.status_code == 200


def _noter(client: TestClient, reservation_id: int, **corps: Any):
    return client.post(f"/reservations/{reservation_id}/note-emprunteur", json=corps)


@pytest.fixture
def pret_termine(client_alice: TestClient, reservation_active: dict[str, Any]) -> dict[str, Any]:
    """La réservation de Bob sur le vélo d'Alice, clôturée par Alice."""
    _cloturer(client_alice, reservation_active["id"])
    return reservation_active


# --- US-01 : noter l'emprunteur d'un prêt terminé --------------------------------------------


@pytest.mark.parametrize("commentaire", ["Rendu propre et à l'heure", None])
def test_ac_01_1_le_preteur_note_l_emprunteur_d_un_pret_termine(
    client_alice: TestClient, pret_termine: dict[str, Any], commentaire: str | None
) -> None:
    corps = {"note": 4} if commentaire is None else {"note": 4, "commentaire": commentaire}

    response = _noter(client_alice, pret_termine["id"], **corps)

    assert response.status_code == 201
    note = response.json()
    assert note["reservation_id"] == pret_termine["id"]
    assert note["cible"] == "emprunteur"
    assert note["note"] == 4
    assert note["commentaire"] == commentaire


def test_ac_01_2_noter_refuse_sans_connexion(
    client: TestClient, pret_termine: dict[str, Any]
) -> None:
    assert _noter(client, pret_termine["id"], note=4).status_code == 401


@pytest.mark.parametrize("qui", ["client_bob", "client_chloe"], ids=["emprunteur", "tiers"])
def test_ac_01_3_l_emprunteur_et_un_tiers_ne_peuvent_pas_noter(
    pret_termine: dict[str, Any],
    client_alice: TestClient,
    qui: str,
    request: pytest.FixtureRequest,
) -> None:
    client: TestClient = request.getfixturevalue(qui)

    response = _noter(client, pret_termine["id"], note=5)

    assert response.status_code == 403
    # Rien n'a été écrit : Alice peut toujours noter.
    assert _noter(client_alice, pret_termine["id"], note=3).status_code == 201


@pytest.mark.parametrize("statut", ["active", "annulee"])
def test_ac_01_4_pret_pas_termine_refuse(
    client_alice: TestClient,
    client_bob: TestClient,
    reservation_active: dict[str, Any],
    statut: str,
) -> None:
    if statut == "annulee":
        url = f"/reservations/{reservation_active['id']}"
        assert client_bob.patch(url, json={"statut": "annulee"}).status_code == 200

    response = _noter(client_alice, reservation_active["id"], note=4)

    assert response.status_code == 409
    assert "pas terminé" in response.json()["detail"]


def test_ac_01_5_une_seule_note_par_pret(
    client_alice: TestClient, pret_termine: dict[str, Any]
) -> None:
    assert _noter(client_alice, pret_termine["id"], note=4).status_code == 201

    response = _noter(client_alice, pret_termine["id"], note=1)

    assert response.status_code == 409
    assert "déjà été noté" in response.json()["detail"]


@pytest.mark.parametrize("note", [0, 6, 4.5, "quatre"])
def test_ac_01_6_note_invalide_refusee(
    client_alice: TestClient, pret_termine: dict[str, Any], note: Any
) -> None:
    response = _noter(client_alice, pret_termine["id"], note=note)

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "note"]


def test_ac_01_7_pret_introuvable(client_alice: TestClient) -> None:
    assert _noter(client_alice, 999, note=4).status_code == 404


def test_ac_01_8_avis_et_note_coexistent_sur_un_pret(
    client_alice: TestClient, client_bob: TestClient, pret_termine: dict[str, Any]
) -> None:
    avis = client_bob.post(f"/reservations/{pret_termine['id']}/avis", json={"note": 5})
    assert avis.status_code == 201

    response = _noter(client_alice, pret_termine["id"], note=2)

    assert response.status_code == 201
    assert (avis.json()["cible"], response.json()["cible"]) == ("objet", "emprunteur")


# --- US-02 : réputation -----------------------------------------------------------------------


def test_ac_02_4_notes_d_objet_et_d_emprunteur_ne_se_melangent_pas(
    client_alice: TestClient,
    client_bob: TestClient,
    item_velo: dict[str, Any],
    pret_termine: dict[str, Any],
) -> None:
    avis = client_bob.post(f"/reservations/{pret_termine['id']}/avis", json={"note": 5})
    assert avis.status_code == 201
    assert _noter(client_alice, pret_termine["id"], note=1).status_code == 201

    annonce = client_alice.get(f"/items/{item_velo['id']}").json()

    # La note de Bob comme emprunteur (1) ne compte pas dans la note du vélo.
    assert (annonce["note_moyenne"], annonce["nb_avis"]) == (5.0, 1)
