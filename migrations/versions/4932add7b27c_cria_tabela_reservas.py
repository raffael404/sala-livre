"""cria tabela reservas

Revision ID: 4932add7b27c
Revises: b49a1da5d2a8
Create Date: 2026-12-11 23:23:51.901679

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '4932add7b27c'
down_revision: Union[str, Sequence[str], None] = 'b49a1da5d2a8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
    op.create_table('reservas',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('sala_id', sa.Integer(), nullable=False),
    sa.Column('usuario_id', sa.Integer(), nullable=False),
    sa.Column('inicio', sa.DateTime(timezone=True), nullable=False),
    sa.Column('fim', sa.DateTime(timezone=True), nullable=False),
    sa.Column('status', sa.Enum('ativa', 'cancelada', name='status_reserva'), server_default='ativa', nullable=False),
    sa.Column('criada_em', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('cancelada_em', sa.DateTime(timezone=True), nullable=True),
    postgresql.ExcludeConstraint((sa.column('sala_id'), '='), (sa.text("tstzrange(inicio, fim, '[)')"), '&&'), where=sa.text("status = 'ativa'"), using='gist', name='ex_reservas_sem_sobreposicao'),
    sa.CheckConstraint('fim > inicio', name=op.f('ck_reservas_fim_depois_do_inicio')),
    sa.ForeignKeyConstraint(['sala_id'], ['salas.id'], name=op.f('fk_reservas_sala_id_salas')),
    sa.ForeignKeyConstraint(['usuario_id'], ['usuarios.id'], name=op.f('fk_reservas_usuario_id_usuarios')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_reservas'))
    )
    op.create_index(op.f('ix_reservas_sala_id'), 'reservas', ['sala_id'], unique=False)
    op.create_index(op.f('ix_reservas_usuario_id'), 'reservas', ['usuario_id'], unique=False)
    # ### end Alembic commands ###


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_reservas_usuario_id'), table_name='reservas')
    op.drop_index(op.f('ix_reservas_sala_id'), table_name='reservas')
    op.drop_table('reservas')
    sa.Enum(name="status_reserva").drop(op.get_bind(), checkfirst=False)
    op.execute("DROP EXTENSION IF EXISTS btree_gist")
    # ### end Alembic commands ###
