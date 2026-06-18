"""estrutura inicial

Revision ID: 001
Revises:
Create Date: 2026-06-16
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

status_veiculo = sa.Enum(
    "disponivel", "alugado", "em_manutencao", "inativo", name="status_veiculo"
)
status_locacao = sa.Enum(
    "rascunho",
    "confirmada",
    "em_andamento",
    "concluida",
    "cancelada",
    name="status_locacao",
)


def upgrade() -> None:
    status_veiculo.create(op.get_bind(), checkfirst=True)
    status_locacao.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "filiais",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("nome", sa.String(length=120), nullable=False),
        sa.Column("cidade", sa.String(length=80), nullable=False),
        sa.Column("endereco", sa.String(length=255), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "clientes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("nome", sa.String(length=120), nullable=False),
        sa.Column("cpf", sa.String(length=11), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("telefone", sa.String(length=20), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("cpf"),
    )
    op.create_index("ix_clientes_cpf", "clientes", ["cpf"])

    op.create_table(
        "veiculos",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("placa", sa.String(length=8), nullable=False),
        sa.Column("marca", sa.String(length=60), nullable=False),
        sa.Column("modelo", sa.String(length=80), nullable=False),
        sa.Column("categoria", sa.String(length=40), nullable=False),
        sa.Column("diaria", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("quilometragem", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("filial_id", sa.Integer(), nullable=False),
        sa.Column(
            "status",
            status_veiculo,
            nullable=False,
            server_default="disponivel",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["filial_id"], ["filiais.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("placa"),
    )
    op.create_index("ix_veiculos_placa", "veiculos", ["placa"])

    op.create_table(
        "locacoes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("cliente_id", sa.Integer(), nullable=False),
        sa.Column("veiculo_id", sa.Integer(), nullable=False),
        sa.Column("filial_retirada_id", sa.Integer(), nullable=False),
        sa.Column("filial_devolucao_id", sa.Integer(), nullable=True),
        sa.Column("data_inicio", sa.Date(), nullable=False),
        sa.Column("data_fim", sa.Date(), nullable=False),
        sa.Column(
            "status",
            status_locacao,
            nullable=False,
            server_default="rascunho",
        ),
        sa.Column("valor_total", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["cliente_id"], ["clientes.id"]),
        sa.ForeignKeyConstraint(["filial_devolucao_id"], ["filiais.id"]),
        sa.ForeignKeyConstraint(["filial_retirada_id"], ["filiais.id"]),
        sa.ForeignKeyConstraint(["veiculo_id"], ["veiculos.id"]),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("locacoes")
    op.drop_index("ix_veiculos_placa", table_name="veiculos")
    op.drop_table("veiculos")
    op.drop_index("ix_clientes_cpf", table_name="clientes")
    op.drop_table("clientes")
    op.drop_table("filiais")
    status_locacao.drop(op.get_bind(), checkfirst=True)
    status_veiculo.drop(op.get_bind(), checkfirst=True)
