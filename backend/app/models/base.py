from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

# Sans convention, autogenerate laisse PostgreSQL nommer les clés étrangères et les UNIQUE
# (items_owner_id_fkey…) : des noms qu'on ne contrôle pas, et qu'une migration ultérieure ne
# saurait pas retrouver. Les CHECK, eux, sont nommés à la main dans chaque modèle.
NAMING_CONVENTION = {
    "pk": "%(table_name)s_pkey",
    "fk": "%(table_name)s_%(column_0_name)s_fk",
    "uq": "%(table_name)s_%(column_0_name)s_unique",
    "ix": "ix_%(table_name)s_%(column_0_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)
