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


SEED_USERS = [
    {
        "username": "admin",
        "email": "admin@judicial.gob.ec",
        "password": "admin1234",
        "full_name": "Administrador del Sistema",
        "role": UserRole.ADMIN,
    },
    {
        "username": "testjudge",
        "email": "testjudge@judicial.gob.ec",
        "password": "test1234",
        "full_name": "Juez de Prueba",
        "role": UserRole.JUDGE,
    },
    {
        "username": "secretary",
        "email": "secretary@judicial.gob.ec",
        "password": "secret1234",
        "full_name": "Secretario Judicial de Prueba",
        "role": UserRole.SECRETARY,
    },
]


async def seed_default_users():
    from app.auth import hash_password
    async with async_session() as db:
        for seed in SEED_USERS:
            result = await db.execute(select(User).where(User.username == seed["username"]))
            if result.scalar_one_or_none() is None:
                user = User(
                    username=seed["username"],
                    email=seed["email"],
                    hashed_password=hash_password(seed["password"]),
                    full_name=seed["full_name"],
                    role=seed["role"],
                    is_active="active",
                )
                db.add(user)
                await db.commit()
                print(f"[SEED] Usuario {seed['username']}/{seed['password']} ({seed['role'].value}) creado correctamente")
            else:
                print(f"[SEED] Usuario {seed['username']} ya existe, omitiendo")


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


async def migrate_add_judge_id():
    async with engine.begin() as conn:
        result = await conn.execute(
            __import__('sqlalchemy').text(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_name='expedientes' AND column_name='judge_id'"
            )
        )
        if result.fetchone() is None:
            await conn.execute(
                __import__('sqlalchemy').text(
                    "ALTER TABLE expedientes ADD COLUMN judge_id UUID REFERENCES users(id)"
                )
            )
            print("[MIGRATE] Columna judge_id agregada a expedientes")
        else:
            print("[MIGRATE] Columna judge_id ya existe")


async def migrate_add_materia_procedimiento():
    async with engine.begin() as conn:
        result = await conn.execute(
            __import__('sqlalchemy').text(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_name='expedientes' AND column_name='materia'"
            )
        )
        if result.fetchone() is None:
            await conn.execute(
                __import__('sqlalchemy').text(
                    "ALTER TABLE expedientes ADD COLUMN materia VARCHAR(255)"
                )
            )
            await conn.execute(
                __import__('sqlalchemy').text(
                    "ALTER TABLE expedientes ADD COLUMN procedimiento VARCHAR(255)"
                )
            )
            print("[MIGRATE] Columnas materia y procedimiento agregadas a expedientes")
        else:
            print("[MIGRATE] Columnas materia y procedimiento ya existen")


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await migrate_add_expediente_id()
    await migrate_add_judge_id()
    await migrate_add_materia_procedimiento()
    await seed_default_users()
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
