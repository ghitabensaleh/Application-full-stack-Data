"""Feature « historique de mes prêts » : un test par critère d'acceptation de
docs/features/historique/fiche.md, nommé test_ac_<story>_<critère>_...

Acteurs : Alice possède le vélo (item_velo), Bob l'emprunte, Chloé est une tierce personne.
"""

from typing import Any

from fastapi.testclient import TestClient


def _reserver(client: TestClient, item_id: int, debut: str, fin: str) -> dict[str, Any]:
    response = client.post(
        "/reservations", json={"item_id": item_id, "date_debut": debut, "date_fin": fin}
    )
    assert response.status_code == 201
    return response.json()


# --- US-01 : voir mes emprunts ----------------------------------------------------------------


def test_ac_01_1_je_vois_mes_emprunts_les_plus_recents_d_abord(
    client_alice: TestClient, client_bob: TestClient, item_velo: dict[str, Any]
) -> None:
    perceuse = client_alice.post("/items", json={"titre": "Perceuse", "tarif_jour": 5}).json()
    # La plus récente est créée EN PREMIER : l'ordre attendu suit les dates, pas la création.
    recente = _reserver(client_bob, perceuse["id"], "2030-10-01", "2030-10-03")
    ancienne = _reserver(client_bob, item_velo["id"], "2030-09-01", "2030-09-03")
    client_bob.patch(f"/reservations/{ancienne['id']}", json={"statut": "annulee"})

    response = client_bob.get("/auth/me/emprunts")

    assert response.status_code == 200
    lignes = response.json()
    assert [ligne["id"] for ligne in lignes] == [recente["id"], ancienne["id"]]
    assert lignes[0]["item"] == {"id": perceuse["id"], "titre": "Perceuse"}
    assert (lignes[1]["date_debut"], lignes[1]["date_fin"]) == ("2030-09-01", "2030-09-03")
    assert lignes[1]["statut"] == "annulee"  # tous les statuts sont affichés


def test_ac_01_2_je_ne_vois_pas_les_emprunts_des_autres(
    client_bob: TestClient, client_chloe: TestClient, item_velo: dict[str, Any]
) -> None:
    de_bob = _reserver(client_bob, item_velo["id"], "2030-09-01", "2030-09-03")
    _reserver(client_chloe, item_velo["id"], "2030-09-10", "2030-09-12")

    lignes = client_bob.get("/auth/me/emprunts").json()

    assert [ligne["id"] for ligne in lignes] == [de_bob["id"]]


def test_ac_01_3_emprunts_refuses_sans_connexion(client: TestClient) -> None:
    response = client.get("/auth/me/emprunts")

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_ac_01_4_aucun_emprunt(
    client_bob: TestClient, client_chloe: TestClient, item_velo: dict[str, Any]
) -> None:
    # Des réservations existent, mais aucune n'est à Chloé.
    _reserver(client_bob, item_velo["id"], "2030-09-01", "2030-09-03")

    response = client_chloe.get("/auth/me/emprunts")

    assert response.status_code == 200
    assert response.json() == []


def test_l_historique_n_expose_pas_l_email_de_l_emprunteur(
    client_bob: TestClient, item_velo: dict[str, Any], bob: Any
) -> None:
    _reserver(client_bob, item_velo["id"], "2030-09-01", "2030-09-03")

    ligne = client_bob.get("/auth/me/emprunts").json()[0]

    assert ligne["emprunteur"] == {"id": bob.id, "display_name": "Bob"}


def test_l_historique_est_limite_aux_50_plus_recents(
    client_alice: TestClient, client_bob: TestClient, item_velo: dict[str, Any]
) -> None:
    # 52 réservations jointives (chacune commence le jour où la précédente finit).
    from datetime import date, timedelta

    debut = date(2030, 1, 1)
    # Créées de la plus récente à la plus ancienne : l'ordre attendu suit les dates.
    for i in reversed(range(52)):
        _reserver(client_bob, item_velo["id"],
                  str(debut + timedelta(days=i)), str(debut + timedelta(days=i + 1)))

    lignes = client_bob.get("/auth/me/emprunts").json()

    assert len(lignes) == 50
    assert lignes[0]["date_debut"] == str(debut + timedelta(days=51))


# --- US-02 : voir les prêts de mon matériel ---------------------------------------------------


def test_ac_02_1_je_vois_les_prets_de_mon_materiel(
    client_alice: TestClient,
    client_bob: TestClient,
    client_chloe: TestClient,
    item_velo: dict[str, Any],
    bob: Any,
    chloe: Any,
) -> None:
    # La plus récente (Chloé) est créée en premier : l'ordre attendu suit les dates.
    de_chloe = _reserver(client_chloe, item_velo["id"], "2030-09-10", "2030-09-12")
    de_bob = _reserver(client_bob, item_velo["id"], "2030-09-01", "2030-09-03")

    response = client_alice.get("/auth/me/prets")

    assert response.status_code == 200
    lignes = response.json()
    assert [ligne["id"] for ligne in lignes] == [de_chloe["id"], de_bob["id"]]
    assert lignes[0]["item"]["titre"] == "Vélo de ville"
    assert lignes[0]["emprunteur"] == {"id": chloe.id, "display_name": "Chloe"}
    assert lignes[1]["emprunteur"] == {"id": bob.id, "display_name": "Bob"}
    assert lignes[1]["statut"] == "active"


def test_ac_02_2_je_ne_vois_pas_les_prets_du_materiel_des_autres(
    client_alice: TestClient, client_bob: TestClient, item_velo: dict[str, Any]
) -> None:
    # Bob possède une tente, réservée par Alice : ce prêt est celui de Bob, pas d'Alice.
    tente = client_bob.post("/items", json={"titre": "Tente", "tarif_jour": 12}).json()
    _reserver(client_alice, tente["id"], "2030-09-01", "2030-09-03")
    pret_d_alice = _reserver(client_bob, item_velo["id"], "2030-09-05", "2030-09-07")

    prets_alice = client_alice.get("/auth/me/prets").json()

    assert [ligne["id"] for ligne in prets_alice] == [pret_d_alice["id"]]


def test_ac_02_3_prets_refuses_sans_connexion(client: TestClient) -> None:
    response = client.get("/auth/me/prets")

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_ac_02_4_aucun_pret(
    client_bob: TestClient, client_chloe: TestClient, item_velo: dict[str, Any]
) -> None:
    # Chloé ne possède rien ; le vélo d'Alice est réservé par Bob et par Chloé elle-même.
    _reserver(client_bob, item_velo["id"], "2030-09-01", "2030-09-03")
    _reserver(client_chloe, item_velo["id"], "2030-09-10", "2030-09-12")

    response = client_chloe.get("/auth/me/prets")

    assert response.status_code == 200
    assert response.json() == []
