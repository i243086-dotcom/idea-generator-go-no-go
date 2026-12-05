from alembic import context

from services.kb.database import engine

with engine().connect() as connection:
    context.configure(connection=connection, version_table="kb_alembic_version")
    with context.begin_transaction():
        context.run_migrations()
