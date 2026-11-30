from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.item import Item


class ItemRepository:
    """Sait chercher et écrire des items. Aucune règle métier, aucun commit() : la transaction
    appartient à l'appelant (get_db), pour pouvoir regrouper plusieurs écritures."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, item_id: int) -> Item | None:
        return self.db.get(Item, item_id)

    def lister(
        self,
        *,
        skip: int = 0,
        limit: int = 20,
        q: str | None = None,
        disponible: bool | None = None,
    ) -> list[Item]:
        # selectinload : les propriétaires de toute la page sont chargés en UNE requête,
        # au lieu d'une par item au moment de la sérialisation (N+1, voir docs/notes-perf.md).
        stmt = select(Item).options(selectinload(Item.owner))
        if q:
            # Paramètre lié par SQLAlchemy : pas de f-string dans le SQL, pas d'injection.
            stmt = stmt.where(Item.titre.ilike(f"%{q}%"))
        if disponible is not None:
            stmt = stmt.where(Item.disponible == disponible)
        stmt = stmt.order_by(Item.id).offset(skip).limit(limit)
        return list(self.db.scalars(stmt))

    def add(self, item: Item) -> Item:
        self.db.add(item)
        self.db.flush()  # envoie l'INSERT : l'id est attribué, rien n'est encore validé
        self.db.refresh(item)
        return item

    def update(self, item: Item, champs: dict) -> Item:
        for nom, valeur in champs.items():
            setattr(item, nom, valeur)
        self.db.flush()
        self.db.refresh(item)
        return item

    def delete(self, item: Item) -> None:
        self.db.delete(item)
        self.db.flush()
