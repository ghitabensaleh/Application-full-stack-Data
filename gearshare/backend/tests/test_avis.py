"""Feature « avis sur les prêts terminés » : un test par critère d'acceptation de
docs/features/avis/fiche.md, nommé test_ac_<story>_<critère>_...

Acteurs : Alice possède le vélo (item_velo), Bob l'emprunte (reservation_active), Chloé est
une tierce personne.
"""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Avis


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


# --- US-02 : laisser un avis ----------------------------------------------------------------


@pytest.fixture
def pret_termine(client_alice: TestClient, reservation_active: dict[str, Any]) -> dict[str, Any]:
    """La réservation de Bob sur le vélo d'Alice, clôturée par Alice."""
    response = _cloturer(client_alice, reservation_active["id"])
    assert response.status_code == 200
    return response.json()


def _avis(client: TestClient, reservation_id: int, **corps: Any):
    return client.post(f"/reservations/{reservation_id}/avis", json=corps)


@pytest.mark.parametrize("commentaire", ["Vélo impeccable, prêteuse ponctuelle", None])
def test_ac_02_1_l_emprunteur_laisse_un_avis_sur_un_pret_termine(
    client_bob: TestClient, pret_termine: dict[str, Any], commentaire: str | None
) -> None:
    corps = {"note": 4} if commentaire is None else {"note": 4, "commentaire": commentaire}

    response = _avis(client_bob, pret_termine["id"], **corps)

    assert response.status_code == 201
    avis = response.json()
    assert avis["reservation_id"] == pret_termine["id"]
    assert avis["note"] == 4
    assert avis["commentaire"] == commentaire
    # L'avis est bien enregistré : il compte dans la réputation de l'annonce.
    annonce = client_bob.get(f"/items/{pret_termine['item_id']}").json()
    assert (annonce["note_moyenne"], annonce["nb_avis"]) == (4.0, 1)


def test_ac_02_2_avis_refuse_sans_connexion(
    client: TestClient, pret_termine: dict[str, Any]
) -> None:
    assert _avis(client, pret_termine["id"], note=4).status_code == 401


@pytest.mark.parametrize("qui", ["client_alice", "client_chloe"], ids=["preteur", "tiers"])
def test_ac_02_3_avis_refuse_si_pas_l_emprunteur(
    pret_termine: dict[str, Any], qui: str, request: pytest.FixtureRequest
) -> None:
    client: TestClient = request.getfixturevalue(qui)

    assert _avis(client, pret_termine["id"], note=5).status_code == 403
    # Rien n'a été écrit.
    annonce = client.get(f"/items/{pret_termine['item_id']}").json()
    assert annonce["nb_avis"] == 0


@pytest.mark.parametrize("statut", ["active", "annulee"])
def test_ac_02_4_avis_refuse_si_pret_pas_termine(
    client_bob: TestClient, reservation_active: dict[str, Any], statut: str
) -> None:
    if statut == "annulee":
        url = f"/reservations/{reservation_active['id']}"
        assert client_bob.patch(url, json={"statut": "annulee"}).status_code == 200

    response = _avis(client_bob, reservation_active["id"], note=4)

    assert response.status_code == 409


def test_ac_02_5_second_avis_refuse(
    client_bob: TestClient, pret_termine: dict[str, Any], db: Session
) -> None:
    premier = _avis(client_bob, pret_termine["id"], note=5, commentaire="Parfait")
    assert premier.status_code == 201

    response = _avis(client_bob, pret_termine["id"], note=1, commentaire="Changement d'avis")

    assert response.status_code == 409
    # Le premier avis est inchangé, et il n'y en a qu'un.
    avis = db.scalars(select(Avis).where(Avis.reservation_id == pret_termine["id"])).all()
    assert [(a.note, a.commentaire) for a in avis] == [(5, "Parfait")]


@pytest.mark.parametrize("note", [0, 6, 4.5, "quatre"])
def test_ac_02_6_note_invalide_refusee(
    client_bob: TestClient, pret_termine: dict[str, Any], note: Any
) -> None:
    response = _avis(client_bob, pret_termine["id"], note=note)

    assert response.status_code == 422
    assert "note" in [erreur["loc"][-1] for erreur in response.json()["detail"]]


def test_ac_02_7_avis_sur_une_reservation_inexistante(client_bob: TestClient) -> None:
    assert _avis(client_bob, 999, note=4).status_code == 404


# --- US-03 : voir la réputation sur l'annonce -------------------------------------------------


def _pret_termine_avec_avis(
    client_alice: TestClient, client_emprunteur: TestClient, item_id: int, debut: str, fin: str,
    note: int,
) -> None:
    """Un prêt de l'item, clôturé par Alice, puis noté par l'emprunteur."""
    resa = client_emprunteur.post(
        "/reservations", json={"item_id": item_id, "date_debut": debut, "date_fin": fin}
    ).json()
    assert _cloturer(client_alice, resa["id"]).status_code == 200
    assert _avis(client_emprunteur, resa["id"], note=note).status_code == 201


def test_ac_03_1_l_annonce_affiche_moyenne_et_nombre_d_avis(
    client_alice: TestClient,
    client_bob: TestClient,
    client_chloe: TestClient,
    item_velo: dict[str, Any],
) -> None:
    _pret_termine_avec_avis(client_alice, client_bob, item_velo["id"], "2030-09-01", "2030-09-03", 5)
    _pret_termine_avec_avis(client_alice, client_chloe, item_velo["id"], "2030-09-10", "2030-09-12", 4)

    annonce = client_bob.get(f"/items/{item_velo['id']}").json()

    assert annonce["note_moyenne"] == 4.5
    assert annonce["nb_avis"] == 2


def test_ac_03_2_annonce_sans_avis(client: TestClient, item_velo: dict[str, Any]) -> None:
    annonce = client.get(f"/items/{item_velo['id']}").json()

    assert annonce["nb_avis"] == 0
    assert annonce["note_moyenne"] is None


def test_ac_03_3_reputation_visible_sans_connexion(
    client: TestClient,
    client_alice: TestClient,
    client_bob: TestClient,
    item_velo: dict[str, Any],
) -> None:
    _pret_termine_avec_avis(client_alice, client_bob, item_velo["id"], "2030-09-01", "2030-09-03", 3)

    response = client.get(f"/items/{item_velo['id']}")

    assert response.status_code == 200
    assert (response.json()["note_moyenne"], response.json()["nb_avis"]) == (3.0, 1)


def test_la_reputation_ne_compte_que_les_avis_de_cet_item(
    client_alice: TestClient, client_bob: TestClient, item_velo: dict[str, Any]
) -> None:
    autre = client_alice.post("/items", json={"titre": "Perceuse", "tarif_jour": 5}).json()
    _pret_termine_avec_avis(client_alice, client_bob, autre["id"], "2030-09-01", "2030-09-03", 1)

    annonce = client_bob.get(f"/items/{item_velo['id']}").json()

    assert (annonce["note_moyenne"], annonce["nb_avis"]) == (None, 0)


# --- Contraintes de la table avis (garanties par la base, même si le service est contourné) ---


def test_la_base_refuse_deux_avis_de_meme_cible_sur_la_meme_reservation(
    db: Session, pret_termine: dict[str, Any]
) -> None:
    db.add(Avis(reservation_id=pret_termine["id"], cible="objet", note=5))
    db.flush()
    db.add(Avis(reservation_id=pret_termine["id"], cible="objet", note=1))

    with pytest.raises(IntegrityError, match="avis_reservation_cible_unique"):
        db.flush()


def test_la_base_accepte_un_avis_de_chaque_cible_sur_la_meme_reservation(
    db: Session, pret_termine: dict[str, Any]
) -> None:
    db.add(Avis(reservation_id=pret_termine["id"], cible="objet", note=5))
    db.add(Avis(reservation_id=pret_termine["id"], cible="emprunteur", note=2))

    db.flush()  # aucune erreur : l'unicité porte sur le couple (réservation, cible)


def test_la_base_refuse_une_cible_inconnue(db: Session, pret_termine: dict[str, Any]) -> None:
    db.add(Avis(reservation_id=pret_termine["id"], cible="proprietaire", note=3))

    with pytest.raises(IntegrityError, match="avis_cible_valide"):
        db.flush()


@pytest.mark.parametrize("note", [0, 6])
def test_la_base_refuse_une_note_hors_bornes(
    db: Session, pret_termine: dict[str, Any], note: int
) -> None:
    db.add(Avis(reservation_id=pret_termine["id"], cible="objet", note=note))

    with pytest.raises(IntegrityError, match="avis_note_bornee"):
        db.flush()


# --- Tests ajoutés après la revue en contexte vierge ------------------------------------------


def test_le_proprietaire_ne_peut_pas_noter_son_propre_materiel(
    client_alice: TestClient, item_velo: dict[str, Any]
) -> None:
    # Alice réserve son propre vélo, clôture le prêt et tente de le noter.
    sienne = client_alice.post(
        "/reservations",
        json={"item_id": item_velo["id"], "date_debut": "2030-11-01", "date_fin": "2030-11-02"},
    ).json()
    assert _cloturer(client_alice, sienne["id"]).status_code == 200

    response = _avis(client_alice, sienne["id"], note=5)

    assert response.status_code == 409
    annonce = client_alice.get(f"/items/{item_velo['id']}").json()
    assert annonce["nb_avis"] == 0


def test_la_note_d_une_annonce_est_arrondie_a_une_decimale(
    client_alice: TestClient,
    client_bob: TestClient,
    client_chloe: TestClient,
    item_velo: dict[str, Any],
) -> None:
    # Notes 4, 4 et 5 : moyenne 4.333… affichée 4.3.
    _pret_termine_avec_avis(client_alice, client_bob, item_velo["id"], "2030-09-01", "2030-09-03", 4)
    _pret_termine_avec_avis(client_alice, client_chloe, item_velo["id"], "2030-09-10", "2030-09-12", 4)
    _pret_termine_avec_avis(client_alice, client_bob, item_velo["id"], "2030-09-20", "2030-09-22", 5)

    annonce = client_bob.get(f"/items/{item_velo['id']}").json()

    assert (annonce["note_moyenne"], annonce["nb_avis"]) == (4.3, 3)



def test_mes_emprunts_indique_si_l_avis_a_ete_laisse(
    client_bob: TestClient, pret_termine: dict[str, Any]
) -> None:
    # Le frontend s'en sert pour ne plus afficher le formulaire d'avis une fois l'avis laissé.
    def avis_laisse() -> bool:
        lignes = client_bob.get("/auth/me/emprunts").json()
        return next(ligne for ligne in lignes if ligne["id"] == pret_termine["id"])["avis_laisse"]

    assert avis_laisse() is False
    assert _avis(client_bob, pret_termine["id"], note=4).status_code == 201
    assert avis_laisse() is True


def test_la_note_de_l_emprunteur_ne_compte_pas_comme_avis_laisse(
    client_alice: TestClient, client_bob: TestClient, pret_termine: dict[str, Any]
) -> None:
    # Seul l'avis de l'emprunteur sur l'objet compte, pas la note que le prêteur lui donne.
    url = f"/reservations/{pret_termine['id']}/note-emprunteur"
    assert client_alice.post(url, json={"note": 5}).status_code == 201

    lignes = client_bob.get("/auth/me/emprunts").json()
    ligne = next(ligne for ligne in lignes if ligne["id"] == pret_termine["id"])

    assert ligne["avis_laisse"] is False
