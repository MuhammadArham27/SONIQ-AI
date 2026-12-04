"""Appearance-only Alembic environment. Legacy users/mood catalogue must already exist."""
from alembic import context
from soniq.db.theme_schema_v1 import META,TABLES
connection=context.config.attributes.get('connection')
if connection is None:raise RuntimeError('Use the scoped appearance migration with an existing legacy database connection')
context.configure(connection=connection,target_metadata=META,version_table='theme_schema_revision',include_object=lambda obj,name,type_,reflected,compare_to: name in {t.name for t in TABLES} if type_=='table' else True)
with context.begin_transaction():context.run_migrations()
