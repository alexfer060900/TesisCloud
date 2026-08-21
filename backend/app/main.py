from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_swagger_ui_html
from sqlalchemy import select

from app.config import get_settings
from app.database import engine, Base, async_session
from app.routes import auth, meetings, acts, audit, expedientes
from app.models import User, UserRole

settings = get_settings()


async def seed_default_user():
    async with async_session() as db:
        result = await db.execute(select(User).where(User.username == "testjudge"))
        if result.scalar_one_or_none() is None:
            from app.auth import hash_password
            user = User(
                username="testjudge",
                email="testjudge@judicial.gob.ec",
                hashed_password=hash_password("test1234"),
                full_name="Juez de Prueba",
                role=UserRole.JUDGE,
                is_active="active",
            )
            db.add(user)
            await db.commit()
            print("[SEED] Usuario testjudge/test1234 creado correctamente")
        else:
            print("[SEED] Usuario testjudge ya existe, omitiendo")


async def migrate_add_expediente_id():
    async with engine.begin() as conn:
        result = await conn.execute(
            __import__('sqlalchemy').text(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_name='meetings' AND column_name='expediente_id'"
            )
        )
        if result.fetchone() is None:
            await conn.execute(
                __import__('sqlalchemy').text(
                    "ALTER TABLE meetings ADD COLUMN expediente_id UUID REFERENCES expedientes(id)"
                )
            )
            print("[MIGRATE] Columna expediente_id agregada a meetings")
        else:
            print("[MIGRATE] Columna expediente_id ya existe")


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await migrate_add_expediente_id()
    await seed_default_user()
    yield
    await engine.dispose()


app = FastAPI(
    title="Plataforma Judicial - Transcripcion y Actas",
    description="API para transcripcion automatizada y generacion de actas judiciales mediante IA.\n\n"
                "## Autenticacion\n"
                "1. Haz login en `/api/auth/login` con testjudge / test1234\n"
                "2. Copia el `access_token` del response\n"
                "3. Haz clic en el boton **Authorize** de abajo y pega el token\n"
                "4. Ahora puedes probar todos los endpoints protegidos",
    version="1.0.0",
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(expedientes.router)
app.include_router(meetings.router)
app.include_router(acts.router)
app.include_router(audit.router)


@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "plataforma-judicial"}


@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui():
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title="Plataforma Judicial - Docs",
        swagger_ui_init_parameters={"defaultModelsExpandDepth": -1},
    )


def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    from fastapi.openapi.utils import get_openapi
    schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )
    schema["components"]["securitySchemes"] = {
        "Bearer": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
        }
    }
    app.openapi_schema = schema
    return app.openapi_schema


app.openapi = custom_openapi
