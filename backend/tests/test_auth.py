import base64
import json
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import create_access_token
from app.models import User

ALICE = {"email": "alice@esiee.fr", "password": "motdepasse-alice", "display_name": "Alice"}


@pytest.fixture
def alice_inscrite(client: TestClient) -> dict[str, Any]:
    response = client.post("/auth/register", json=ALICE)
    assert response.status_code == 201
    return response.json()


def _login(client: TestClient, email: str, password: str):
    return client.post("/auth/login", data={"username": email, "password": password})


# --- Inscription ----------------------------------------------------------------------------


def test_inscription_valide_renvoie_201_sans_mot_de_passe(client: TestClient) -> None:
    response = client.post("/auth/register", json=ALICE)

    assert response.status_code == 201
    corps = response.json()
    assert set(corps) == {"id", "email", "display_name"}  # ni password ni password_hash


def test_le_mot_de_passe_est_hache_en_base(
    client: TestClient, db: Session, alice_inscrite: dict[str, Any]
) -> None:
    user = db.get(User, alice_inscrite["id"])

    assert user.password_hash.startswith("pbkdf2_sha256$600000$")
    assert ALICE["password"] not in user.password_hash


def test_meme_email_une_seconde_fois_renvoie_409(
    client: TestClient, alice_inscrite: dict[str, Any]
) -> None:
    response = client.post("/auth/register", json=ALICE)

    assert response.status_code == 409


@pytest.mark.parametrize(
    ("modif", "champ"),
    [
        ({"email": "pas-un-email"}, "email"),
        ({"password": "abcd"}, "password"),
        ({"password": "x" * 200}, "password"),
        ({"display_name": "A"}, "display_name"),
    ],
    ids=["email_invalide", "mot_de_passe_4_caracteres", "mot_de_passe_200_caracteres", "nom_court"],
)
def test_inscription_invalide_renvoie_422(
    client: TestClient, modif: dict[str, Any], champ: str
) -> None:
    response = client.post("/auth/register", json={**ALICE, **modif})

    assert response.status_code == 422
    assert champ in [erreur["loc"][-1] for erreur in response.json()["detail"]]


# --- Connexion ------------------------------------------------------------------------------


def test_login_renvoie_un_jeton_bearer(client: TestClient, alice_inscrite: dict[str, Any]) -> None:
    response = _login(client, ALICE["email"], ALICE["password"])

    assert response.status_code == 200
    corps = response.json()
    assert corps["token_type"] == "bearer"
    assert corps["expires_in"] == settings.jwt_expire_minutes * 60


def test_le_payload_ne_contient_que_sub_iat_exp(
    client: TestClient, alice_inscrite: dict[str, Any]
) -> None:
    jeton = _login(client, ALICE["email"], ALICE["password"]).json()["access_token"]
    partie = jeton.split(".")[1]

    # Lisible sans aucune clé : base64, pas chiffrement.
    payload = json.loads(base64.urlsafe_b64decode(partie + "=" * (-len(partie) % 4)))

    assert set(payload) == {"sub", "iat", "exp"}
    assert payload["sub"] == str(alice_inscrite["id"])


@pytest.mark.parametrize(
    ("email", "password"),
    [("alice@esiee.fr", "mauvais-mot-de-passe"), ("inconnu@esiee.fr", "motdepasse-alice")],
    ids=["mauvais_mot_de_passe", "email_inexistant"],
)
def test_echec_de_login_meme_401_et_meme_corps(
    client: TestClient, alice_inscrite: dict[str, Any], email: str, password: str
) -> None:
    response = _login(client, email, password)

    # Identiques dans les deux cas : on ne peut pas savoir si le compte existe.
    assert response.status_code == 401
    assert response.json() == {"detail": "Email ou mot de passe incorrect"}
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_login_d_un_compte_au_condensat_malforme_renvoie_401(
    client: TestClient, alice: User
) -> None:
    # alice a password_hash = "x" (comme l'utilisateur Démo de la séance 4) : 401, pas 500.
    assert _login(client, alice.email, "nimporte-quoi-de-long").status_code == 401


# --- /auth/me et get_current_user -----------------------------------------------------------


def test_me_renvoie_l_utilisateur_du_jeton(client_alice: TestClient, alice: User) -> None:
    response = client_alice.get("/auth/me")

    assert response.status_code == 200
    assert response.json() == {"id": alice.id, "email": alice.email, "display_name": "Alice"}


def _jeton(sub: str, *, secret: str | None = None, algorithm: str = "HS256",
           exp: timedelta = timedelta(minutes=5)) -> str:
    maintenant = datetime.now(timezone.utc)
    return jwt.encode({"sub": sub, "iat": maintenant, "exp": maintenant + exp},
                      secret or settings.jwt_secret, algorithm=algorithm)


@pytest.mark.parametrize(
    "en_tete",
    [
        None,  # pas de jeton
        "Bearer nimportequoi",  # malformé
        "Bearer " + _jeton("1", exp=timedelta(minutes=-1)),  # expiré
        "Bearer " + _jeton("1", secret="un-autre-secret-de-plus-de-32-caracteres"),  # mal signé
        "Bearer " + jwt.encode({"sub": "1"}, key=None, algorithm="none"),  # alg none
        "Bearer " + _jeton("pas-un-entier"),  # sub invalide
    ],
    ids=["absent", "malforme", "expire", "mauvaise_signature", "alg_none", "sub_invalide"],
)
def test_me_renvoie_toujours_le_meme_401(client: TestClient, en_tete: str | None) -> None:
    headers = {"Authorization": en_tete} if en_tete else {}

    response = client.get("/auth/me", headers=headers)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert response.json() == {"detail": "Identifiants invalides"}


def test_jeton_d_un_utilisateur_supprime_renvoie_401(
    client: TestClient, db: Session, chloe: User
) -> None:
    jeton = create_access_token(chloe.id)
    db.delete(chloe)
    db.flush()

    response = client.get("/auth/me", headers={"Authorization": f"Bearer {jeton}"})

    assert response.status_code == 401
