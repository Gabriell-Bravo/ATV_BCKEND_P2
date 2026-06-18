"""manutencoes e historico de locacao

Revision ID: 003
Revises: 002
Create Date: 2026-06-16

Justificativa: tabela de auditoria para transições de estado da locação
e entidade de manutenção com impacto na disponibilidade do veículo.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "003"
down_revision: Union[str, None] = "002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

status_manutencao = sa.Enum(
    "agendada", "em_execucao", "concluida", "cancelada", name="status_manutencao"
)


def upgrade() -> None:
    status_manutencao.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "manutencoes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("veiculo_id", sa.Integer(), nullable=False),
        sa.Column("descricao", sa.Text(), nullable=False),
        sa.Column("data_inicio", sa.Date(), nullable=False),
        sa.Column("data_fim_prevista", sa.Date(), nullable=False),
        sa.Column("data_fim_real", sa.Date(), nullable=True),
        sa.Column(
            "status",
            status_manutencao,
            nullable=False,
            server_default="agendada",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["veiculo_id"], ["veiculos.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "locacao_historico",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("locacao_id", sa.Integer(), nullable=False),
        sa.Column("status_anterior", sa.String(length=30), nullable=True),
        sa.Column("status_novo", sa.String(length=30), nullable=False),
        sa.Column("observacao", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["locacao_id"], ["locacoes.id"]),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("locacao_historico")
    op.drop_table("manutencoes")
    status_manutencao.drop(op.get_bind(), checkfirst=True)
