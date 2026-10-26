from fastapi import FastAPI, HTTPException, Path, Query, Response

from app.schemas.item import ItemCreate, ItemRead, ItemUpdate

app = FastAPI(title="GearShare API", version="0.1.0")

FAKE_DB: dict[int, dict] = {}
_next_id = 1


@app.get("/health", tags=["monitoring"])
def health() -> dict[str, str]:
    return {"status": "ok"}


def _get_or_404(item_id: int) -> dict:
    item = FAKE_DB.get(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail=f"Item {item_id} introuvable")
    return item


@app.get("/items", response_model=list[ItemRead])
def list_items(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    q: str | None = None,
    disponible: bool | None = None,
):
    items = list(FAKE_DB.values())
    if q is not None:
        items = [i for i in items if q.lower() in i["titre"].lower()]
    if disponible is not None:
        items = [i for i in items if i["disponible"] == disponible]
    return items[skip : skip + limit]


@app.post("/items", response_model=ItemRead, status_code=201)
def create_item(payload: ItemCreate):
    global _next_id
    item = {"id": _next_id, **payload.model_dump()}
    FAKE_DB[_next_id] = item
    _next_id += 1
    return item


@app.get("/items/{item_id}", response_model=ItemRead)
def get_item(item_id: int = Path(ge=1)):
    return _get_or_404(item_id)


@app.put("/items/{item_id}", response_model=ItemRead)
def replace_item(payload: ItemCreate, item_id: int = Path(ge=1)):
    _get_or_404(item_id)
    item = {"id": item_id, **payload.model_dump()}
    FAKE_DB[item_id] = item
    return item


@app.patch("/items/{item_id}", response_model=ItemRead)
def update_item(payload: ItemUpdate, item_id: int = Path(ge=1)):
    item = _get_or_404(item_id)
    # exclude_unset : seuls les champs réellement envoyés par le client sont appliqués.
    item.update(payload.model_dump(exclude_unset=True))
    return item


@app.delete("/items/{item_id}", status_code=204, response_class=Response)
def delete_item(item_id: int = Path(ge=1)):
    _get_or_404(item_id)
    del FAKE_DB[item_id]
