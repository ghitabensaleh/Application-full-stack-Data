"""cible des avis

Un avis note soit l'objet prêté (avis de l'emprunteur), soit l'emprunteur (note du prêteur).
L'unicité passe d'« un avis par réservation » à « un avis par réservation et par cible ».

Écrite à la main : --autogenerate ne détecte pas les CHECK, et ne sait pas qu'il faut donner une
cible aux avis existants.

Revision ID: bbc304c3cd97
Revises: 10b2a865dd0e
Create Date: 2026-12-18 11:59:04.214692

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'bbc304c3cd97'
down_revision: Union[str, None] = '10b2a865dd0e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Les avis existants sont des avis d'emprunteurs sur l'objet : la valeur par défaut les
    # remplit, puis on la retire pour que le code doive toujours dire ce qu'il note.
    op.add_column(
        "avis",
        sa.Column("cible", sa.String(length=20), nullable=False, server_default="objet"),
    )
    op.alter_column("avis", "cible", server_default=None)
    op.create_check_constraint("avis_cible_valide", "avis", "cible IN ('objet', 'emprunteur')")
    # Le nouvel index commence par reservation_id : la clé étrangère reste indexée.
    op.drop_constraint("avis_reservation_id_unique", "avis", type_="unique")
    op.create_unique_constraint(
        "avis_reservation_cible_unique", "avis", ["reservation_id", "cible"]
    )


def downgrade() -> None:
    # L'ancien schéma n'admet qu'un avis par réservation : les notes d'emprunteurs ne peuvent
    # pas y être gardées. Seules les données de cette feature sont perdues.
    op.execute("DELETE FROM avis WHERE cible = 'emprunteur'")
    op.drop_constraint("avis_reservation_cible_unique", "avis", type_="unique")
    op.create_unique_constraint("avis_reservation_id_unique", "avis", ["reservation_id"])
    op.drop_constraint("avis_cible_valide", "avis", type_="check")
    op.drop_column("avis", "cible")
