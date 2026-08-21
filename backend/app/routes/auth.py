from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from uuid import UUID

from app.database import get_db
from app.models import User, UserRole, AuditLog, AuditAction
from app.schemas import UserCreate, UserUpdate, UserResponse, Token, LoginRequest
from app.auth import hash_password, verify_password, create_access_token, get_current_user, require_role

router = APIRouter(prefix="/api/auth", tags=["Autenticación"])


@router.post("/register", response_model=UserResponse, status_code=201)
async def register(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN)),
):
    existing = await db.execute(
        select(User).where((User.username == user_data.username) | (User.email == user_data.email))
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Usuario o email ya existe")

    user = User(
        username=user_data.username,
        email=user_data.email,
        hashed_password=hash_password(user_data.password),
        full_name=user_data.full_name,
        role=user_data.role,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    db.add(AuditLog(
        user_id=current_user.id,
        action=AuditAction.CREATE,
        resource_type="user",
        resource_id=str(user.id),
        details={"username": user.username, "role": user.role.value},
    ))
    await db.commit()

    return user


@router.post("/login", response_model=Token)
async def login(data: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.username == data.username))
    user = result.scalar_one_or_none()

    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Credenciales inválidas")

    if user.is_active != "active":
        raise HTTPException(status_code=403, detail="Cuenta desactivada")

    db.add(AuditLog(
        user_id=user.id,
        action=AuditAction.LOGIN,
        resource_type="user",
        resource_id=str(user.id),
        ip_address=request.client.host if request.client else None,
        details={"username": user.username},
    ))
    await db.commit()

    token = create_access_token(data={"sub": str(user.id)})
    return Token(access_token=token, user=UserResponse.model_validate(user))


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.get("/judges")
async def list_judges(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.JUDGE, UserRole.SECRETARY)),
):
    result = await db.execute(
        select(User)
        .where(User.role == UserRole.JUDGE, User.is_active == "active")
        .order_by(User.full_name)
    )
    return [
        {"id": u.id, "username": u.username, "full_name": u.full_name}
        for u in result.scalars().all()
    ]


@router.get("/users", response_model=list[UserResponse])
async def list_users(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN)),
):
    result = await db.execute(select(User).order_by(User.created_at))
    return result.scalars().all()


@router.put("/users/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: UUID,
    user_data: UserUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN)),
):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    if user_data.email and user_data.email != user.email:
        existing = await db.execute(select(User).where(User.email == user_data.email))
        if existing.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Email ya existe")

    if user_data.role is not None:
        try:
            new_role = UserRole(user_data.role)
        except ValueError:
            raise HTTPException(status_code=400, detail="Rol invalido")
        if user.id == current_user.id and new_role != UserRole.ADMIN:
            raise HTTPException(status_code=400, detail="No puedes quitarte tu propio rol de admin")

    if user_data.is_active is not None:
        if user.id == current_user.id and user_data.is_active != "active":
            raise HTTPException(status_code=400, detail="No puedes desactivar tu propia cuenta")

    changes = {}
    if user_data.full_name is not None:
        user.full_name = user_data.full_name.strip()
        changes["full_name"] = True
    if user_data.email is not None:
        user.email = user_data.email
        changes["email"] = True
    if user_data.role is not None:
        changes["role"] = f"{user.role.value} -> {UserRole(user_data.role).value}"
        user.role = UserRole(user_data.role)
    if user_data.is_active is not None:
        changes["is_active"] = user_data.is_active
        user.is_active = user_data.is_active
    if user_data.password is not None:
        user.hashed_password = hash_password(user_data.password)
        changes["password_reset"] = True

    db.add(AuditLog(
        user_id=current_user.id,
        action=AuditAction.UPDATE,
        resource_type="user",
        resource_id=str(user.id),
        details={"username": user.username, "changes": changes},
    ))
    await db.commit()
    await db.refresh(user)
    return user


@router.delete("/users/{user_id}", status_code=204)
async def delete_user(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN)),
):
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="No puedes eliminar tu propia cuenta")

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    username = user.username

    await db.execute(
        update(AuditLog).where(AuditLog.user_id == user_id).values(user_id=None)
    )
    try:
        await db.delete(user)
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=409,
            detail="El usuario tiene registros asociados (expedientes o audiencias). Desactivalo en lugar de eliminarlo",
        )

    db.add(AuditLog(
        user_id=current_user.id,
        action=AuditAction.DELETE,
        resource_type="user",
        resource_id=str(user_id),
        details={"username": username},
    ))
    await db.commit()
