from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.conftest import Storage


def _item(i: int, **champs: Any) -> dict[str, Any]:
    return {"id": i, "titre": f"Item {i}", "description": None, "tarif_jour": 5.0,
            "disponible": True, **champs}


# --- Création -------------------------------------------------------------------------------


def test_creer_item_valide_renvoie_201_et_l_item(client: TestClient) -> None:
    response = client.post("/items", json={"titre": "Perceuse", "tarif_jour": 12.5})

    assert response.status_code == 201
    corps = response.json()
    assert corps["titre"] == "Perceuse"
    assert corps["disponible"] is True  # valeur par défaut
    assert corps["description"] is None


def test_item_cree_est_relisible(client: TestClient, item_velo: dict[str, Any]) -> None:
    response = client.get(f"/items/{item_velo['id']}")

    assert response.status_code == 200
    assert response.json() == item_velo


def test_deux_creations_donnent_deux_identifiants_differents(client: TestClient) -> None:
    a = client.post("/items", json={"titre": "Perceuse", "tarif_jour": 12.5}).json()
    b = client.post("/items", json={"titre": "Tente", "tarif_jour": 20}).json()

    assert a["id"] != b["id"]


@pytest.mark.parametrize(
    ("payload", "champ_en_erreur"),
    [
        ({"titre": "ab", "tarif_jour": 8.5}, "titre"),  # trop court
        ({"titre": "x" * 121, "tarif_jour": 8.5}, "titre"),  # trop long
        ({"titre": "Vélo de ville", "tarif_jour": 0}, "tarif_jour"),  # nul
        ({"titre": "Vélo de ville", "tarif_jour": -3}, "tarif_jour"),  # négatif
        ({"titre": "Vélo de ville"}, "tarif_jour"),  # manquant
        ({"tarif_jour": 8.5}, "titre"),  # manquant
        ({"titre": "Vélo de ville", "tarif_jour": 8.5, "couleur": "rouge"}, "couleur"),  # inconnu
        ({"titre": "Vélo", "tarif_jour": 8.5, "description": "x" * 1001}, "description"),
    ],
)
def test_creation_item_invalide_renvoie_422(
    client: TestClient, payload: dict[str, Any], champ_en_erreur: str
) -> None:
    response = client.post("/items", json=payload)

    assert response.status_code == 422
    champs = [erreur["loc"][-1] for erreur in response.json()["detail"]]
    assert champ_en_erreur in champs


# --- Lecture et liste -----------------------------------------------------------------------


def test_lister_sans_item_renvoie_une_liste_vide(client: TestClient) -> None:
    response = client.get("/items")

    assert response.status_code == 200
    assert response.json() == []


def test_lire_item_absent_renvoie_404(client: TestClient) -> None:
    response = client.get("/items/999")

    assert response.status_code == 404
    assert "999" in response.json()["detail"]


@pytest.mark.parametrize("item_id", ["abc", "0", "-1"])
def test_lire_item_avec_identifiant_invalide_renvoie_422(client: TestClient, item_id: str) -> None:
    assert client.get(f"/items/{item_id}").status_code == 422


def test_lister_avec_skip_saute_les_premiers(client: TestClient, storage: Storage) -> None:
    # Given : cinquante items, insérés sans passer par cinquante requêtes HTTP.
    for i in range(1, 51):
        storage.items[i] = _item(i)

    response = client.get("/items", params={"skip": 40, "limit": 20})

    assert [item["id"] for item in response.json()] == list(range(41, 51))


def test_lister_sans_limit_renvoie_20_items_au_plus(client: TestClient, storage: Storage) -> None:
    for i in range(1, 31):
        storage.items[i] = _item(i)

    assert len(client.get("/items").json()) == 20


@pytest.mark.parametrize(
    "params", [{"limit": 0}, {"limit": 101}, {"skip": -1}, {"disponible": "peut-etre"}]
)
def test_lister_avec_parametre_invalide_renvoie_422(
    client: TestClient, params: dict[str, Any]
) -> None:
    assert client.get("/items", params=params).status_code == 422


def test_filtre_q_cherche_dans_le_titre_sans_casse(client: TestClient, storage: Storage) -> None:
    storage.items[1] = _item(1, titre="Vélo de course")
    storage.items[2] = _item(2, titre="Tente")

    response = client.get("/items", params={"q": "VÉLO"})

    assert [item["id"] for item in response.json()] == [1]


def test_filtre_disponible(client: TestClient, storage: Storage) -> None:
    storage.items[1] = _item(1, disponible=True)
    storage.items[2] = _item(2, disponible=False)

    response = client.get("/items", params={"disponible": "false"})

    assert [item["id"] for item in response.json()] == [2]


# --- Remplacement (PUT) ---------------------------------------------------------------------


def test_put_remplace_tous_les_champs(client: TestClient, item_velo: dict[str, Any]) -> None:
    response = client.put(
        f"/items/{item_velo['id']}", json={"titre": "Vélo pliant", "tarif_jour": 6}
    )

    assert response.status_code == 200
    corps = response.json()
    assert corps["titre"] == "Vélo pliant"
    # Un champ omis reprend sa valeur par défaut : c'est la différence avec PATCH.
    assert corps["description"] is None


def test_put_item_absent_renvoie_404(client: TestClient) -> None:
    response = client.put("/items/999", json={"titre": "Vélo pliant", "tarif_jour": 6})

    assert response.status_code == 404


def test_put_incomplet_renvoie_422(client: TestClient, item_velo: dict[str, Any]) -> None:
    response = client.put(f"/items/{item_velo['id']}", json={"titre": "Vélo pliant"})

    assert response.status_code == 422


# --- Modification partielle (PATCH) ---------------------------------------------------------


def test_patch_un_seul_champ_laisse_les_autres_inchanges(
    client: TestClient, item_velo: dict[str, Any]
) -> None:
    response = client.patch(f"/items/{item_velo['id']}", json={"titre": "Vélo pliant"})

    assert response.status_code == 200
    assert response.json() == {**item_velo, "titre": "Vélo pliant"}


def test_patch_est_persiste(client: TestClient, item_velo: dict[str, Any]) -> None:
    client.patch(f"/items/{item_velo['id']}", json={"tarif_jour": 3})

    assert client.get(f"/items/{item_velo['id']}").json()["tarif_jour"] == 3


@pytest.mark.parametrize("champ", ["titre", "tarif_jour", "disponible"])
def test_patch_null_sur_champ_obligatoire_renvoie_422(
    client: TestClient, item_velo: dict[str, Any], champ: str
) -> None:
    response = client.patch(f"/items/{item_velo['id']}", json={champ: None})

    assert response.status_code == 422


def test_patch_description_null_efface_la_description(
    client: TestClient, item_velo: dict[str, Any]
) -> None:
    response = client.patch(f"/items/{item_velo['id']}", json={"description": None})

    assert response.status_code == 200
    assert response.json()["description"] is None


def test_patch_item_absent_renvoie_404(client: TestClient) -> None:
    assert client.patch("/items/999", json={"titre": "Vélo pliant"}).status_code == 404


# --- Suppression ----------------------------------------------------------------------------


def test_delete_renvoie_204_sans_corps(client: TestClient, item_velo: dict[str, Any]) -> None:
    response = client.delete(f"/items/{item_velo['id']}")

    assert response.status_code == 204
    assert response.content == b""


def test_item_supprime_n_est_plus_lisible(client: TestClient, item_velo: dict[str, Any]) -> None:
    client.delete(f"/items/{item_velo['id']}")

    assert client.get(f"/items/{item_velo['id']}").status_code == 404


def test_delete_item_absent_renvoie_404(client: TestClient) -> None:
    assert client.delete("/items/999").status_code == 404
