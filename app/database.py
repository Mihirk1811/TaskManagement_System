import logging

from sqlalchemy import URL, create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker
from .config import settings


logger = logging.getLogger(__name__)

database_url = URL.create(
    drivername="postgresql+psycopg",
    username=settings.database_username,
    password=settings.database_password,
    host=settings.database_hostname,
    port=settings.database_port,
    database=settings.database_name,
)

engine = create_engine(database_url)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def verify_database_connection() -> None:
    with engine.connect() as connection:
        database_name, schema_name, server_address, server_port = connection.execute(
            text(
                "SELECT current_database(), current_schema(), "
                "inet_server_addr()::text, inet_server_port()"
            )
        ).one()

    if database_name != settings.database_name:
        raise RuntimeError(
            f"Connected to database {database_name!r}, "
            f"but {settings.database_name!r} is configured."
        )

    logger.info(
        "Database connection verified | database=%s | schema=%s | server=%s:%s",
        database_name,
        schema_name,
        server_address,
        server_port,
    )


def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
