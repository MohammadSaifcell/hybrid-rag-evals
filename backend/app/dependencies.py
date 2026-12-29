import jwt

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import get_db
from app.models import User, Membership
from app.security import decode_access_token


oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.api_prefix}/auth/login"
)


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = decode_access_token(token)
        user_id = int(payload.get("sub", ""))
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise credentials_error

    user = await db.scalar(
        select(User).where(User.id == user_id)
    )

    if user is None or not user.is_active:
        raise credentials_error

    return user


async def get_current_membership(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    organization_id: int | None = Header(
        default=None,
        alias="X-Organization-ID",
    ),
) -> Membership:
    query = select(Membership).where(
        Membership.user_id == current_user.id
    )

    if organization_id is not None:
        query = query.where(
            Membership.organization_id == organization_id
        )

    memberships = (await db.scalars(query)).all()

    if not memberships:
        raise HTTPException(
            status_code=403,
            detail="You do not have access to this organization",
        )

    if organization_id is None and len(memberships) > 1:
        raise HTTPException(
            status_code=400,
            detail="X-Organization-ID header is required",
        )

    return memberships[0]


def require_roles(*allowed_roles: str):
    async def role_checker(
        membership: Membership = Depends(get_current_membership),
    ) -> Membership:
        if membership.role not in allowed_roles:
            raise HTTPException(
                status_code=403,
                detail="You do not have permission to perform this action",
            )
        return membership

    return role_checker