from typing import Any

from app.core.exceptions import RessourceIntrouvable
from app.models.item import Item
from app.repositories.item import ItemRepository
from app.repositories.user import UserRepository


class ItemService:
    def __init__(self, items: ItemRepository, users: UserRepository) -> None:
        self.items = items
        self.users = users

    def get(self, item_id: int) -> Item:
        item = self.items.get(item_id)
        if item is None:
            raise RessourceIntrouvable(f"Item {item_id} introuvable")
        return item

    def lister(self, **filtres: Any) -> list[Item]:
        return self.items.lister(**filtres)

    def creer(self, data: dict[str, Any]) -> Item:
        # Vérifié ici plutôt que laissé à la clé étrangère : sinon l'IntegrityError de la base
        # remonterait en 500 au lieu d'un message clair.
        if self.users.get(data["owner_id"]) is None:
            raise RessourceIntrouvable(f"Utilisateur {data['owner_id']} introuvable")
        return self.items.add(Item(**data))

    def remplacer(self, item_id: int, data: dict[str, Any]) -> Item:
        return self.items.update(self.get(item_id), data)

    def modifier(self, item_id: int, champs: dict[str, Any]) -> Item:
        return self.items.update(self.get(item_id), champs)

    def supprimer(self, item_id: int) -> None:
        self.items.delete(self.get(item_id))
