"""Persist minimized verification sessions and one-time receipt consumption."""
import sqlalchemy as sa
from alembic import op

revision = "0002_verificacoes"
down_revision = "0001_criar_aplicacoes"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "verificacoes",
        sa.Column("id", sa.String(40), primary_key=True),
        sa.Column("aplicacao_id", sa.String(40), sa.ForeignKey("aplicacoes.id"), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("origin", sa.String(255), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("idade_minima", sa.Integer(), nullable=False),
        sa.Column("metodos", sa.JSON(), nullable=False),
        sa.Column("evidencias", sa.JSON(), nullable=False),
        sa.Column("criada_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expira_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("processamento_ms", sa.Float(), nullable=False),
        sa.Column("jti", sa.String(64), unique=True),
        sa.Column("emitido_em", sa.Integer()),
        sa.Column("consumido", sa.Boolean(), nullable=False),
    )
    op.create_index("ix_verificacoes_aplicacao_id", "verificacoes", ["aplicacao_id"])


def downgrade():
    op.drop_table("verificacoes")

