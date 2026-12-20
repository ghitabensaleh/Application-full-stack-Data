"""Exceptions métier. Aucune ne connaît HTTP : la traduction en codes de statut est faite à un
seul endroit, le gestionnaire global de app/main.py."""


class DomainError(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class RessourceIntrouvable(DomainError):
    """L'objet demandé (ou référencé) n'existe pas."""


class ConflitMetier(DomainError):
    """L'opération est incompatible avec l'état actuel des données."""


class AccesRefuse(DomainError):
    """L'utilisateur est authentifié mais n'a pas le droit de faire cette opération."""


class EmailDejaUtilise(DomainError):
    """Un compte existe déjà avec cet email."""
