from fastapi import APIRouter, Path, Query, Response

from app.api.deps import CurrentUser, ItemServiceDep
from app.models.item import Item
from app.schemas.item import ItemCreate, ItemDetail, ItemRead, ItemReplace, ItemUpdate

router = APIRouter(prefix="/items", tags=["items"])


# Lecture publique.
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


# Authentifié : le propriétaire vient du jeton, jamais du corps.
@router.post("", response_model=ItemRead, status_code=201)
def create_item(payload: ItemCreate, current_user: CurrentUser, service: ItemServiceDep) -> Item:
    return service.creer(payload.model_dump(), owner_id=current_user.id)


# Lecture publique d'une annonce, avec sa réputation (note moyenne et nombre d'avis).
@router.get("/{item_id}", response_model=ItemDetail)
def get_item(service: ItemServiceDep, item_id: int = Path(ge=1)) -> ItemDetail:
    item = service.get(item_id)
    note_moyenne, nb_avis = service.reputation(item_id)
    return ItemDetail(
        **ItemRead.model_validate(item).model_dump(), note_moyenne=note_moyenne, nb_avis=nb_avis
    )


# Écritures réservées au propriétaire : vérifié dans le service (403 sinon).
@router.put("/{item_id}", response_model=ItemRead)
def replace_item(
    payload: ItemReplace,
    current_user: CurrentUser,
    service: ItemServiceDep,
    item_id: int = Path(ge=1),
) -> Item:
    return service.remplacer(item_id, payload.model_dump(), current_user_id=current_user.id)


@router.patch("/{item_id}", response_model=ItemRead)
def update_item(
    payload: ItemUpdate,
    current_user: CurrentUser,
    service: ItemServiceDep,
    item_id: int = Path(ge=1),
) -> Item:
    # exclude_unset : seuls les champs réellement envoyés par le client sont appliqués.
    return service.modifier(
        item_id, payload.model_dump(exclude_unset=True), current_user_id=current_user.id
    )


@router.delete("/{item_id}", status_code=204, response_class=Response)
def delete_item(
    current_user: CurrentUser, service: ItemServiceDep, item_id: int = Path(ge=1)
) -> None:
    service.supprimer(item_id, current_user_id=current_user.id)
