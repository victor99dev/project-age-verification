"""criar tabela aplicacoes

Revision ID: 0001_criar_aplicacoes
Revises:
Create Date: 2026-12-22

"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001_criar_aplicacoes"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "aplicacoes",
        sa.Column("id", sa.String(length=40), nullable=False),
        sa.Column("nome", sa.String(length=120), nullable=False),
        sa.Column("chave_api_hash", sa.String(length=128), nullable=False),
        sa.Column("chave_api_prefixo", sa.String(length=16), nullable=False),
        sa.Column("dominios_autorizados", sa.JSON(), nullable=False),
        sa.Column("idade_minima", sa.Integer(), nullable=False),
        sa.Column("metodos_permitidos", sa.JSON(), nullable=False),
        sa.Column("expiracao_sessao_minutos", sa.Integer(), nullable=False),
        sa.Column(
            "criado_em",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "atualizado_em",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("chave_api_hash"),
    )


def downgrade() -> None:
    op.drop_table("aplicacoes")
