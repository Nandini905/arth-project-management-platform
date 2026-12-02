from alembic import context

from app.core.config import get_settings
from app.database.base import Base
from app.database.connection import get_engine
import app.models  # noqa: F401 - Register all mappings before comparing metadata.


if context.is_offline_mode():
    context.configure(url=get_settings().database_url, target_metadata=Base.metadata, literal_binds=True, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    with get_engine().connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()
