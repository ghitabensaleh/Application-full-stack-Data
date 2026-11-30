"""Importer ce paquet enregistre TOUS les modèles dans Base.metadata.

Alembic (autogenerate) et les tests (create_all) ne voient que les tables dont le module a été
importé : une table oubliée ici serait considérée comme supprimée, et autogenerate proposerait
de la DROP.
"""

from app.models.avis import Avis
from app.models.base import Base
from app.models.item import Item
from app.models.reservation import Reservation
from app.models.user import User

__all__ = ["Avis", "Base", "Item", "Reservation", "User"]
