"""Alembic configuration for Telegram Fitness AI."""

from logging.config import fileConfig
from sqlalchemy import engine_from_config
from sqlalchemy import pool
from alembic import context
import os

# this is the Alembic Config object, which provides
# the values of the alembic_ini file in use.
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# add your model's MetaData object here
# for 'autogenerate' support
# from myapp import mymodel
# target_metadata = mymodel.Base.metadata
target_metadata = None

# other values from the config, defined by the [alembic] section
# and passed through the `config.get_section(namespace.config)`
# of the main configuration file (setup.cfg or similar) are picked
# up here as they are set - they just need to
# (1) be declared as config vars in alembic.ini, ideally
# or (2) explicitly populated on the Config object here (see below)
# for things such as rendering the Alembic script location,
# the sqlalchemy.url, etc.
# such as:
# config.set_main_option("sqlalchemy.url", os.environ["DATABASE_URL"])

def get_sqlalchemy_url():
    """Get database URL from environment or config."""
    db_url = os.environ.get('DATABASE_URL')
    if not db_url:
        # Fallback to alembic.ini if set
        db_url = config.get_main_option("sqlalchemy.url")
    
    # Replace async drivers with synchronous ones for migrations
    if db_url:
        if 'postgresql+asyncpg://' in db_url:
            db_url = db_url.replace('postgresql+asyncpg://', 'postgresql+psycopg2://')
        elif 'sqlite+aiosqlite://' in db_url:
            db_url = db_url.replace('sqlite+aiosqlite://', 'sqlite://')
    
    return db_url

def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    url = get_sqlalchemy_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.

    """
    configuration = config.get_section(config.config_ini_section) or {}
    
    # Override with environment variable if present
    db_url = get_sqlalchemy_url()
    if db_url:
        configuration["sqlalchemy.url"] = db_url
    else:
        raise ValueError("No DATABASE_URL found in environment or alembic.ini")
    
    # Remove SQLite-specific parameters that PostgreSQL doesn't understand
    configuration.pop("sqlalchemy.track_modifications", None)
    
    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection, target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
