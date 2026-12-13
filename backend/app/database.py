from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from app.config import get_settings
from urllib.parse import urlparse, urlunparse, parse_qs, urlencode


settings = get_settings()
database_url = settings.DATABASE_URL

# asyncpg no soporta el parámetro 'sslmode' en la URL de conexión.
# Render lo inyecta automáticamente, así que lo removemos para evitar errores.
if "sslmode" in database_url:
    parsed = urlparse(database_url)
    query_params = parse_qs(parsed.query)
    query_params.pop("sslmode", None)
    new_query = urlencode(query_params, doseq=True)
    database_url = urlunparse((
        parsed.scheme,
        parsed.netloc,
        parsed.path,
        parsed.params,
        new_query,
        parsed.fragment
    ))

engine = create_async_engine(database_url, echo=False)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_db():
    async with async_session() as session:
        try:
            yield session
        finally:
            await session.close()
