from alembic import context

from models.user_model import Base, engine


def migrate(connection=None):
    context.configure(
        connection=connection,
        url=engine.url,
        target_metadata=Base.metadata,
        literal_binds=connection is None,
    )
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    migrate()
elif "connection" in context.config.attributes:
    migrate(context.config.attributes["connection"])
else:
    with engine.connect() as connection:
        migrate(connection)
