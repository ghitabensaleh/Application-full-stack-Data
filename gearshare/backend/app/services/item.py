from typing import Any

from app.core.exceptions import AccesRefuse, RessourceIntrouvable
from app.models.item import Item
from app.repositories.avis import AvisRepository
from app.repositories.item import ItemRepository


class ItemService:
    def __init__(self, items: ItemRepository, avis: AvisRepository) -> None:
        self.items = items
        self.avis = avis

    def get(self, item_id: int) -> Item:
        item = self.items.get(item_id)
        if item is None:
            raise RessourceIntrouvable(f"Item {item_id} introuvable")
        return item

    def reputation(self, item_id: int) -> tuple[float | None, int]:
        """Note moyenne (arrondie à une décimale, None sans avis) et nombre d'avis."""
        moyenne, nombre = self.avis.reputation_item(item_id)
        return (round(moyenne, 1) if moyenne is not None else None), nombre

    def _get_possede(self, item_id: int, current_user_id: int) -> Item:
        # Règle métier : seul le propriétaire modifie son matériel, quel que soit le point
        # d'entrée. D'où sa place dans le service, et non dans le router.
        item = self.get(item_id)
        if item.owner_id != current_user_id:
            raise AccesRefuse("Vous n'êtes pas le propriétaire de ce matériel")
        return item

    def lister(self, **filtres: Any) -> list[Item]:
        return self.items.lister(**filtres)

    def creer(self, data: dict[str, Any], *, owner_id: int) -> Item:
        return self.items.add(Item(**data, owner_id=owner_id))

    def remplacer(self, item_id: int, data: dict[str, Any], *, current_user_id: int) -> Item:
        return self.items.update(self._get_possede(item_id, current_user_id), data)

    def modifier(self, item_id: int, champs: dict[str, Any], *, current_user_id: int) -> Item:
        return self.items.update(self._get_possede(item_id, current_user_id), champs)

    def supprimer(self, item_id: int, *, current_user_id: int) -> None:
        self.items.delete(self._get_possede(item_id, current_user_id))
