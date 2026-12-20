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


def _ligne(client: TestClient, reservation_id: int) -> dict[str, Any]:
    """La ligne de « mes prêts » de ce client pour cette réservation."""
    response = client.get("/auth/me/prets")
    assert response.status_code == 200
    return next(ligne for ligne in response.json() if ligne["id"] == reservation_id)


def test_ac_02_1_je_vois_la_reputation_de_l_emprunteur(
    client_alice: TestClient,
    client_bob: TestClient,
    client_chloe: TestClient,
    pret_termine: dict[str, Any],
) -> None:
    # Bob est noté 4 par Alice (sur le vélo) et 1 par Chloé (sur sa perceuse).
    assert _noter(client_alice, pret_termine["id"], note=4).status_code == 201
    perceuse = client_chloe.post("/items", json={"titre": "Perceuse", "tarif_jour": 5}).json()
    chez_chloe = client_bob.post(
        "/reservations",
        json={"item_id": perceuse["id"], "date_debut": "2030-10-01", "date_fin": "2030-10-02"},
    ).json()
    _cloturer(client_chloe, chez_chloe["id"])
    assert _noter(client_chloe, chez_chloe["id"], note=1).status_code == 201

    ligne = _ligne(client_alice, pret_termine["id"])

    # Toutes les notes reçues comme emprunteur, de tous les prêteurs : (4 + 1) / 2.
    assert ligne["emprunteur"]["display_name"] == "Bob"
    assert (ligne["emprunteur_note_moyenne"], ligne["emprunteur_nb_notes"]) == (2.5, 2)


def test_ac_02_2_emprunteur_sans_note(
    client_alice: TestClient, client_bob: TestClient, pret_termine: dict[str, Any]
) -> None:
    # Un avis de Bob sur l'objet n'est pas une note de Bob comme emprunteur.
    client_bob.post(f"/reservations/{pret_termine['id']}/avis", json={"note": 5})

    ligne = _ligne(client_alice, pret_termine["id"])

    assert (ligne["emprunteur_note_moyenne"], ligne["emprunteur_nb_notes"]) == (None, 0)


def test_ac_02_3_je_vois_si_le_pret_est_deja_note(
    client_alice: TestClient, pret_termine: dict[str, Any]
) -> None:
    assert _ligne(client_alice, pret_termine["id"])["emprunteur_deja_note"] is False

    assert _noter(client_alice, pret_termine["id"], note=3).status_code == 201

    assert _ligne(client_alice, pret_termine["id"])["emprunteur_deja_note"] is True


def test_ac_02_5_prets_refuses_sans_connexion(client: TestClient) -> None:
    assert client.get("/auth/me/prets").status_code == 401


# --- Tests ajoutés après la revue -------------------------------------------------------------


def test_le_proprietaire_ne_peut_pas_se_noter_lui_meme(
    client_alice: TestClient, item_velo: dict[str, Any]
) -> None:
    # Alice réserve son propre vélo, clôture le prêt et tente de se noter.
    sienne = client_alice.post(
        "/reservations",
        json={"item_id": item_velo["id"], "date_debut": "2030-11-01", "date_fin": "2030-11-02"},
    ).json()
    _cloturer(client_alice, sienne["id"])

    response = _noter(client_alice, sienne["id"], note=5)

    assert response.status_code == 409
    assert "vous-même" in response.json()["detail"]


def test_la_reputation_est_arrondie_a_une_decimale(
    client_alice: TestClient, client_bob: TestClient, item_velo: dict[str, Any]
) -> None:
    # Trois prêts du vélo à Bob, notés 4, 4 et 5 : moyenne 4.333… affichée 4.3.
    for jour, note in ((1, 4), (5, 4), (9, 5)):
        pret = client_bob.post(
            "/reservations",
            json={
                "item_id": item_velo["id"],
                "date_debut": f"2030-12-{jour:02d}",
                "date_fin": f"2030-12-{jour + 1:02d}",
            },
        ).json()
        _cloturer(client_alice, pret["id"])
        assert _noter(client_alice, pret["id"], note=note).status_code == 201

    ligne = client_alice.get("/auth/me/prets").json()[0]

    assert (ligne["emprunteur_note_moyenne"], ligne["emprunteur_nb_notes"]) == (4.3, 3)


def test_l_emprunteur_ne_voit_pas_sa_reputation_dans_ses_emprunts(
    client_alice: TestClient, client_bob: TestClient, pret_termine: dict[str, Any]
) -> None:
    assert _noter(client_alice, pret_termine["id"], note=2).status_code == 201

    emprunt = client_bob.get("/auth/me/emprunts").json()[0]

    assert not [champ for champ in emprunt if champ.startswith("emprunteur_")]

