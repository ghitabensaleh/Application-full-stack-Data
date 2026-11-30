import os
from datetime import date
from typing import Any

import httpx


class ApiError(Exception):
    """Erreur renvoyée par le backend, ou backend injoignable."""

    def __init__(self, status_code: int, detail: Any) -> None:
        super().__init__(f"{status_code}: {detail}")
        self.status_code = status_code
        self.detail = detail

    def messages(self) -> list[str]:
        """Le `detail` du backend sous forme de messages affichables.

        `detail` est une chaîne pour une HTTPException (404, 409…), mais une liste d'erreurs
        (une par champ, avec `loc` et `msg`) quand FastAPI rejette la requête en 422.
        """
        if isinstance(self.detail, list):
            messages = []
            for erreur in self.detail:
                loc = [str(part) for part in erreur.get("loc", []) if part != "body"]
                champ = loc[-1] if loc else None
                msg = erreur.get("msg", "valeur invalide")
                messages.append(f"{champ} : {msg}" if champ else msg)
            return messages
        if self.detail:
            return [str(self.detail)]
        return ["Une erreur est survenue."]


class ApiClient:
    """Porte d'entrée unique du frontend vers l'API du backend."""

    def __init__(self, base_url: str, timeout: float = 10) -> None:
        self._http = httpx.Client(base_url=base_url, timeout=timeout)

    def _send(self, method: str, url: str, **kwargs: Any) -> Any:
        try:
            response = self._http.request(method, url, **kwargs)
        except httpx.RequestError as exc:
            raise ApiError(503, "Le service est momentanément indisponible.") from exc
        if response.is_error:
            try:
                detail = response.json().get("detail")
            except ValueError:
                detail = response.text
            raise ApiError(response.status_code, detail)
        return response.json() if response.content else None

    # --- Items ----------------------------------------------------------------------------

    def list_items(self, limit: int = 20) -> list[dict[str, Any]]:
        return self._send("GET", "/items", params={"limit": limit})

    def get_item(self, item_id: int) -> dict[str, Any]:
        return self._send("GET", f"/items/{item_id}")

    def create_item(self, data: dict[str, Any]) -> dict[str, Any]:
        return self._send("POST", "/items", json=data)

    # --- Réservations ---------------------------------------------------------------------

    def list_reservations(self, item_id: int) -> list[dict[str, Any]]:
        return self._send("GET", "/reservations", params={"item_id": item_id, "limit": 100})

    def create_reservation(
        self, item_id: int, borrower_id: int, date_debut: date, date_fin: date
    ) -> dict[str, Any]:
        return self._send(
            "POST",
            "/reservations",
            json={
                "item_id": item_id,
                "borrower_id": borrower_id,
                "date_debut": date_debut.isoformat(),
                "date_fin": date_fin.isoformat(),
            },
        )

    def update_reservation_statut(self, reservation_id: int, statut: str) -> dict[str, Any]:
        return self._send("PATCH", f"/reservations/{reservation_id}", json={"statut": statut})


# Instance unique : le seul endroit où l'adresse du backend est lue.
api_client = ApiClient(base_url=os.environ["API_BASE_URL"])
