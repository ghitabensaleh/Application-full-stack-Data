from collections.abc import Callable, Iterator
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_reservation_service
from app.core.config import settings
from app.main import app
from app.models import User
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository
from app.repositories.user import UserRepository
from app.services.reservation import ReservationService

@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    """Base de test construite par les MIGRATIONS (et non create_all) : la suite vérifie aussi
    à chaque lancement que downgrade et upgrade passent."""
    assert settings.test_database_url, "TEST_DATABASE_URL manquante (voir .env.example)"
    cfg = Config("alembic.ini")
    cfg.set_main_option("sqlalchemy.url", settings.test_database_url)
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    engine = create_engine(settings.test_database_url)
    yield engine
    engine.dispose()


@pytest.fixture
def db(engine: Engine) -> Iterator[Session]:
    """Une session par test, dans une transaction annulée à la fin : la base est identique avant
    et après chaque test (l'équivalent du reset_all() de la séance 2)."""
    connection = engine.connect()
    transaction = connection.begin()
    # create_savepoint : un rollback() fait par le code testé n'annule que son savepoint,
    # pas la transaction du test.
    session = Session(bind=connection, autoflush=False, join_transaction_mode="create_savepoint")
    yield session
    session.close()
    transaction.rollback()
    connection.close()


def reservation_service(db: Session, **options: Any) -> ReservationService:
    return ReservationService(
        ReservationRepository(db), ItemRepository(db), UserRepository(db), **options
    )


@pytest.fixture
def override_reservation_service(db: Session) -> Iterator[Callable[..., None]]:
    """Permet à un test HTTP de remplacer la notification du service."""

    def override(**options: Any) -> None:
        app.dependency_overrides[get_reservation_service] = lambda: reservation_service(
            db, **options
        )

    yield override


@pytest.fixture
def client(db: Session, override_reservation_service: Callable[..., None]) -> Iterator[TestClient]:
    # get_db de production fait un commit() ; la session de test ne doit jamais valider.
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def _user(db: Session, nom: str) -> User:
    user = User(email=f"{nom.lower()}@esiee.fr", display_name=nom, password_hash="x")
    db.add(user)
    db.flush()
    return user


@pytest.fixture
def alice(db: Session) -> User:
    return _user(db, "Alice")


@pytest.fixture
def bob(db: Session) -> User:
    return _user(db, "Bob")


@pytest.fixture
def chloe(db: Session) -> User:
    return _user(db, "Chloe")


@pytest.fixture
def item_velo(client: TestClient, alice: User) -> dict[str, Any]:
    """Un item d'Alice, créé par l'API et renvoyé tel qu'elle l'expose."""
    response = client.post(
        "/items",
        json={"owner_id": alice.id, "titre": "Vélo de ville", "description": "Trois vitesses",
              "tarif_jour": 8.5},
    )
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def reservation_active(client: TestClient, item_velo: dict[str, Any], bob: User) -> dict[str, Any]:
    """Bob réserve le vélo d'Alice du 1er au 5 septembre 2030."""
    response = client.post(
        "/reservations",
        json={"item_id": item_velo["id"], "borrower_id": bob.id,
              "date_debut": "2030-09-01", "date_fin": "2030-09-05"},
    )
    assert response.status_code == 201
    return response.json()
