from decimal import Decimal
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Item, User


def _items(db: Session, owner: User, n: int, **champs: Any) -> list[Item]:
    """Insère n items sans passer par n requêtes HTTP (Given volumineux)."""
    items = [Item(owner_id=owner.id, titre=f"Item {i:02d}", tarif_jour=Decimal("5"), **champs)
             for i in range(1, n + 1)]
    db.add_all(items)
    db.flush()
    return items


# --- Création -------------------------------------------------------------------------------


def test_creer_item_valide_renvoie_201_et_l_item(client_alice: TestClient, alice: User) -> None:
    response = client_alice.post("/items", json={"titre": "Perceuse", "tarif_jour": 12.5})

    assert response.status_code == 201
    corps = response.json()
    assert corps["titre"] == "Perceuse"
    assert corps["disponible"] is True  # valeur par défaut
    assert corps["tarif_jour"] == "12.50"  # Decimal sérialisé en chaîne exacte
    assert corps["owner"] == {"id": alice.id, "display_name": "Alice"}


def test_item_cree_est_relisible(client: TestClient, item_velo: dict[str, Any]) -> None:
    response = client.get(f"/items/{item_velo['id']}")

    assert response.status_code == 200
    assert response.json() == {**item_velo, "note_moyenne": None, "nb_avis": 0}


def test_le_proprietaire_n_expose_ni_email_ni_hash(
    client: TestClient, item_velo: dict[str, Any]
) -> None:
    owner = client.get(f"/items/{item_velo['id']}").json()["owner"]

    assert set(owner) == {"id", "display_name"}


def test_owner_id_dans_le_corps_est_refuse(
    client_alice: TestClient, alice: User, bob: User
) -> None:
    # Alice tente de publier au nom de Bob. ItemCreate a extra="forbid" : le champ est refusé
    # (422) plutôt qu'ignoré, et rien n'est créé. L'identité vient du jeton, jamais du corps.
    response = client_alice.post(
        "/items", json={"owner_id": bob.id, "titre": "Usurpation", "tarif_jour": 5}
    )

    assert response.status_code == 422
    assert client_alice.get("/items", params={"q": "Usurpation"}).json() == []


def test_l_item_publie_appartient_a_l_utilisateur_du_jeton(
    client_alice: TestClient, alice: User
) -> None:
    response = client_alice.post("/items", json={"titre": "Perceuse", "tarif_jour": 5})

    assert response.json()["owner"]["id"] == alice.id


@pytest.mark.parametrize(
    ("payload", "champ_en_erreur"),
    [
        ({"titre": "ab", "tarif_jour": 8.5}, "titre"),  # trop court
        ({"titre": "x" * 121, "tarif_jour": 8.5}, "titre"),  # trop long
        ({"titre": "Vélo de ville", "tarif_jour": 0}, "tarif_jour"),  # nul
        ({"titre": "Vélo de ville", "tarif_jour": -3}, "tarif_jour"),  # négatif
        ({"titre": "Vélo de ville", "tarif_jour": 1.234}, "tarif_jour"),  # 3 décimales
        ({"titre": "Vélo de ville", "tarif_jour": 1234567.5}, "tarif_jour"),  # > NUMERIC(8, 2)
        ({"titre": "Vélo de ville"}, "tarif_jour"),  # manquant
        ({"tarif_jour": 8.5}, "titre"),  # manquant
        ({"titre": "Vélo de ville", "tarif_jour": 8.5, "couleur": "rouge"}, "couleur"),  # inconnu
    ],
)
def test_creation_item_invalide_renvoie_422(
    client_alice: TestClient, payload: dict[str, Any], champ_en_erreur: str
) -> None:
    response = client_alice.post("/items", json=payload)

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


def test_lister_avec_skip_saute_les_premiers(client: TestClient, db: Session, alice: User) -> None:
    items = _items(db, alice, 50)

    response = client.get("/items", params={"skip": 40, "limit": 20})

    assert [item["id"] for item in response.json()] == [i.id for i in items[40:]]


def test_lister_sans_limit_renvoie_20_items_au_plus(
    client: TestClient, db: Session, alice: User
) -> None:
    _items(db, alice, 30)

    assert len(client.get("/items").json()) == 20


@pytest.mark.parametrize(
    "params", [{"limit": 0}, {"limit": 101}, {"skip": -1}, {"disponible": "peut-etre"}]
)
def test_lister_avec_parametre_invalide_renvoie_422(
    client: TestClient, params: dict[str, Any]
) -> None:
    assert client.get("/items", params=params).status_code == 422


def test_filtre_q_cherche_dans_le_titre_sans_casse(
    client: TestClient, db: Session, alice: User
) -> None:
    db.add_all([Item(owner_id=alice.id, titre="Vélo de course", tarif_jour=Decimal("5")),
                Item(owner_id=alice.id, titre="Tente", tarif_jour=Decimal("5"))])
    db.flush()

    response = client.get("/items", params={"q": "VÉLO"})

    assert [item["titre"] for item in response.json()] == ["Vélo de course"]


def test_filtre_disponible(client: TestClient, db: Session, alice: User) -> None:
    db.add_all([Item(owner_id=alice.id, titre="Dispo", tarif_jour=Decimal("5"), disponible=True),
                Item(owner_id=alice.id, titre="Prêté", tarif_jour=Decimal("5"), disponible=False)])
    db.flush()

    response = client.get("/items", params={"disponible": "false"})

    assert [item["titre"] for item in response.json()] == ["Prêté"]


# --- Remplacement (PUT) ---------------------------------------------------------------------


def test_put_remplace_tous_les_champs(client_alice: TestClient, item_velo: dict[str, Any]) -> None:
    response = client_alice.put(
        f"/items/{item_velo['id']}", json={"titre": "Vélo pliant", "tarif_jour": 6}
    )

    assert response.status_code == 200
    corps = response.json()
    assert corps["titre"] == "Vélo pliant"
    # Un champ omis reprend sa valeur par défaut : c'est la différence avec PATCH.
    assert corps["description"] is None
    assert corps["owner"] == item_velo["owner"]  # le propriétaire ne change pas


def test_put_item_absent_renvoie_404(client_alice: TestClient) -> None:
    response = client_alice.put("/items/999", json={"titre": "Vélo pliant", "tarif_jour": 6})

    assert response.status_code == 404


def test_put_incomplet_renvoie_422(client_alice: TestClient, item_velo: dict[str, Any]) -> None:
    response = client_alice.put(f"/items/{item_velo['id']}", json={"titre": "Vélo pliant"})

    assert response.status_code == 422


# --- Modification partielle (PATCH) ---------------------------------------------------------


def test_patch_un_seul_champ_laisse_les_autres_inchanges(
    client_alice: TestClient, item_velo: dict[str, Any]
) -> None:
    response = client_alice.patch(f"/items/{item_velo['id']}", json={"titre": "Vélo pliant"})

    assert response.status_code == 200
    assert response.json() == {**item_velo, "titre": "Vélo pliant"}


def test_patch_est_persiste(client_alice: TestClient, item_velo: dict[str, Any]) -> None:
    client_alice.patch(f"/items/{item_velo['id']}", json={"tarif_jour": 3})

    assert client_alice.get(f"/items/{item_velo['id']}").json()["tarif_jour"] == "3.00"


@pytest.mark.parametrize("champ", ["titre", "tarif_jour", "disponible"])
def test_patch_null_sur_champ_obligatoire_renvoie_422(
    client_alice: TestClient, item_velo: dict[str, Any], champ: str
) -> None:
    response = client_alice.patch(f"/items/{item_velo['id']}", json={champ: None})

    assert response.status_code == 422


def test_patch_description_null_efface_la_description(
    client_alice: TestClient, item_velo: dict[str, Any]
) -> None:
    response = client_alice.patch(f"/items/{item_velo['id']}", json={"description": None})

    assert response.status_code == 200
    assert response.json()["description"] is None


def test_patch_item_absent_renvoie_404(client_alice: TestClient) -> None:
    assert client_alice.patch("/items/999", json={"titre": "Vélo pliant"}).status_code == 404


# --- Suppression ----------------------------------------------------------------------------


def test_delete_renvoie_204_sans_corps(client_alice: TestClient, item_velo: dict[str, Any]) -> None:
    response = client_alice.delete(f"/items/{item_velo['id']}")

    assert response.status_code == 204
    assert response.content == b""


def test_item_supprime_n_est_plus_lisible(client_alice: TestClient, item_velo: dict[str, Any]) -> None:
    client_alice.delete(f"/items/{item_velo['id']}")

    assert client_alice.get(f"/items/{item_velo['id']}").status_code == 404


def test_supprimer_un_item_supprime_ses_reservations(
    client_alice: TestClient, reservation_active: dict[str, Any]
) -> None:
    # ON DELETE CASCADE de reservations.item_id (décision du schéma, séance 3).
    client_alice.delete(f"/items/{reservation_active['item_id']}")

    assert client_alice.get(f"/reservations/{reservation_active['id']}").status_code == 404


def test_delete_item_absent_renvoie_404(client_alice: TestClient) -> None:
    assert client_alice.delete("/items/999").status_code == 404
