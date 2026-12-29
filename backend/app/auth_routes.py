
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.models import User, Organization, Membership
from app.security import (
    hash_password,
    verify_password,
    create_access_token,
)
from app.dependencies import get_current_user, get_current_membership


router = APIRouter(prefix="/auth", tags=["Authentication"])


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    organization_name: str = Field(min_length=2, max_length=200)


class UserInfo(BaseModel):
    id: int
    full_name: str
    email: str
    is_super_admin: bool


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserInfo
    organization_id: int
    organization_name: str
    role: str


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    payload: RegisterRequest,
    db: AsyncSession = Depends(get_db),
):
    email = str(payload.email).strip().lower()

    existing = await db.scalar(
        select(User).where(User.email == email)
    )
    if existing:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists",
        )

    slug_base = "-".join(
        payload.organization_name.lower().split()
    )
    slug = f"{slug_base[:75]}-{uuid.uuid4().hex[:8]}"

    user = User(
        email=email,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        is_active=True,
        is_super_admin=False,
    )

    organization = Organization(
        name=payload.organization_name.strip(),
        slug=slug,
        is_active=True,
    )

    try:
        db.add_all([user, organization])
        await db.flush()

        membership = Membership(
            user_id=user.id,
            organization_id=organization.id,
            role="admin",
        )
        db.add(membership)

        await db.commit()
        await db.refresh(user)
        await db.refresh(organization)

    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Account registration conflicted with an existing record",
        ) from exc

    token = create_access_token(
        user_id=user.id,
        organization_id=organization.id,
    )

    return AuthResponse(
        access_token=token,
        user=UserInfo(
            id=user.id,
            full_name=user.full_name,
            email=user.email,
            is_super_admin=user.is_super_admin,
        ),
        organization_id=organization.id,
        organization_name=organization.name,
        role="admin",
    )


@router.post("/login", response_model=AuthResponse)
async def login(
    form: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
):
    email = form.username.strip().lower()

    user = await db.scalar(
        select(User).where(User.email == email)
    )

    if (
        user is None
        or not user.is_active
        or not verify_password(form.password, user.hashed_password)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    membership = await db.scalar(
        select(Membership)
        .join(
            Organization,
            Membership.organization_id == Organization.id,
        )
        .where(
            Membership.user_id == user.id,
            Organization.is_active.is_(True),
        )
        .order_by(Membership.id)
    )

    if membership is None:
        raise HTTPException(
            status_code=403,
            detail="Your account has no active organization membership",
        )

    organization = await db.get(
        Organization,
        membership.organization_id,
    )

    token = create_access_token(
        user_id=user.id,
        organization_id=membership.organization_id,
    )

    return AuthResponse(
        access_token=token,
        user=UserInfo(
            id=user.id,
            full_name=user.full_name,
            email=user.email,
            is_super_admin=user.is_super_admin,
        ),
        organization_id=membership.organization_id,
        organization_name=organization.name,
        role=membership.role,
    )


@router.get("/me")
async def get_profile(
    user: User = Depends(get_current_user),
    membership: Membership = Depends(get_current_membership),
):
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "is_active": user.is_active,
        "is_super_admin": user.is_super_admin,
        "organization_id": membership.organization_id,
        "role": membership.role,
    }
