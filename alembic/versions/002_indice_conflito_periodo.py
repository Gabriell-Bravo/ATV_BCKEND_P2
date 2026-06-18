"""indice de conflito de periodo por veiculo

Revision ID: 002
Revises: 001
Create Date: 2026-06-16

Justificativa (RN-003): consultas de sobreposição de locações por veículo
e período são críticas na confirmação. O índice composto acelera a verificação.
"""

from typing import Sequence, Union

from alembic import op

revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        "ix_locacoes_veiculo_periodo",
        "locacoes",
        ["veiculo_id", "data_inicio", "data_fim"],
    )
    op.create_index("ix_veiculos_categoria", "veiculos", ["categoria"])


def downgrade() -> None:
    op.drop_index("ix_veiculos_categoria", table_name="veiculos")
    op.drop_index("ix_locacoes_veiculo_periodo", table_name="locacoes")
