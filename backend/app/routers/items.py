from fastapi import APIRouter, Path, Query, Response

from app.api.deps import ItemServiceDep
from app.models.item import Item
from app.schemas.item import ItemCreate, ItemRead, ItemReplace, ItemUpdate

router = APIRouter(prefix="/items", tags=["items"])


# Avec prefix="/items", la route de liste a pour chemin "" (et non "/items").
@router.get("", response_model=list[ItemRead])
def list_items(
    service: ItemServiceDep,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    q: str | None = None,
    disponible: bool | None = None,
) -> list[Item]:
    return service.lister(skip=skip, limit=limit, q=q, disponible=disponible)


@router.post("", response_model=ItemRead, status_code=201)
def create_item(payload: ItemCreate, service: ItemServiceDep) -> Item:
    return service.creer(payload.model_dump())


@router.get("/{item_id}", response_model=ItemRead)
def get_item(service: ItemServiceDep, item_id: int = Path(ge=1)) -> Item:
    return service.get(item_id)


@router.put("/{item_id}", response_model=ItemRead)
def replace_item(
    payload: ItemReplace, service: ItemServiceDep, item_id: int = Path(ge=1)
) -> Item:
    return service.remplacer(item_id, payload.model_dump())


@router.patch("/{item_id}", response_model=ItemRead)
def update_item(payload: ItemUpdate, service: ItemServiceDep, item_id: int = Path(ge=1)) -> Item:
    # exclude_unset : seuls les champs réellement envoyés par le client sont appliqués.
    return service.modifier(item_id, payload.model_dump(exclude_unset=True))


@router.delete("/{item_id}", status_code=204, response_class=Response)
def delete_item(service: ItemServiceDep, item_id: int = Path(ge=1)) -> None:
    service.supprimer(item_id)
