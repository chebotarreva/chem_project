"""создание таблицы молекул"""

import sqlalchemy as sa
from alembic import context, op

revision = "42e01a7b593d"
down_revision = "ea94da5d9cce"
branch_labels = None
depends_on = None


def upgrade() -> None:
    indexes = set()
    inspector = None if context.is_offline_mode() else sa.inspect(op.get_bind())

    if inspector is None or not inspector.has_table("molecules"):
        op.create_table(
            "molecules",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("smiles", sa.String(1000), nullable=False),
            sa.Column("name", sa.String(255)),
        )
    else:
        indexes = {index["name"] for index in inspector.get_indexes("molecules")}
        id_column = next(column for column in inspector.get_columns("molecules") if column["name"] == "id")
        # в старой инструкции таблица создавалась вручную, без генерации id
        if op.get_bind().dialect.name == "postgresql" and not (id_column["default"] or id_column.get("identity")):
            op.execute("LOCK TABLE molecules IN ACCESS EXCLUSIVE MODE")
            op.execute("CREATE SEQUENCE IF NOT EXISTS molecules_id_seq OWNED BY molecules.id")
            op.execute(
                "SELECT setval('molecules_id_seq', GREATEST(COALESCE(MAX(id), 0), 0) + 1, false) "
                "FROM molecules"
            )
            op.execute("ALTER TABLE molecules ALTER COLUMN id SET DEFAULT nextval('molecules_id_seq')")

    if "ix_molecules_id" not in indexes:
        op.create_index("ix_molecules_id", "molecules", ["id"])
    if "idx_smiles" not in indexes:
        op.create_index("idx_smiles", "molecules", ["smiles"])


def downgrade() -> None:
    op.drop_table("molecules")
