"""Appearance tables, on top of existing legacy users and mood catalogue."""
from alembic import op
from soniq.db.theme_schema_v1 import schema_up,schema_down
revision='theme_0001'
down_revision=None
branch_labels=None
depends_on=None
def upgrade():schema_up(op.get_bind())
def downgrade():schema_down(op.get_bind())
