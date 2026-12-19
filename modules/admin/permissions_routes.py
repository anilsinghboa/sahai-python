from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from pydantic import BaseModel
from typing import List, Optional
from uuid import UUID

from modules.common.database import get_db
from modules.common.models import (
    Role,
    Permission,
    RolePermission,
    User,
    UserPermission,
    Organization,
)
from modules.auth.jwt import get_current_user, get_current_super_admin

router = APIRouter(prefix="/api/admin/permissions", tags=["Admin Permissions"])


def parse_uuid(value: str, field: str = "id") -> UUID:
    try:
        return UUID(str(value))
    except (ValueError, AttributeError, TypeError):
        raise HTTPException(400, f"Invalid {field}: {value}")


class RolePermissionUpdate(BaseModel):
    permission_names: List[str] = []


class UserPermissionUpdate(BaseModel):
    permission_names: List[str] = []


# ========== Role Permissions (default permissions for entire application) ==========
@router.get("/roles")
async def list_roles(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.get("role") != "super_admin":
        raise HTTPException(403, "Super admin only")
    result = await db.execute(select(Role))
    roles = result.scalars().all()
    return [
        {"id": str(r.id), "name": r.name, "description": r.description}
        for r in roles
    ]


@router.get("/permissions")
async def list_permissions(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.get("role") != "super_admin":
        raise HTTPException(403, "Super admin only")
    result = await db.execute(select(Permission))
    perms = result.scalars().all()
    return [
        {"id": str(p.id), "name": p.name, "description": p.description}
        for p in perms
    ]


@router.get("/roles/{role_id}/permissions")
async def get_role_permissions(
    role_id: str,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.get("role") != "super_admin":
        raise HTTPException(403, "Super admin only")

    rid = parse_uuid(role_id, "role_id")
    result = await db.execute(
        select(RolePermission).where(RolePermission.role_id == rid)
    )
    perm_ids = [rp.permission_id for rp in result.scalars()]
    if not perm_ids:
        return []
    perms = await db.execute(
        select(Permission.name).where(Permission.id.in_(perm_ids))
    )
    return list(perms.scalars().all())


@router.put("/roles/{role_id}/permissions")
async def update_role_permissions(
    role_id: str,
    data: RolePermissionUpdate,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.get("role") != "super_admin":
        raise HTTPException(403, "Super admin only")

    rid = parse_uuid(role_id, "role_id")

    perm_result = await db.execute(
        select(Permission).where(Permission.name.in_(data.permission_names))
    )
    perm_ids = [p.id for p in perm_result.scalars()]

    await db.execute(
        RolePermission.__table__.delete().where(RolePermission.role_id == rid)
    )

    for pid in perm_ids:
        db.add(RolePermission(role_id=rid, permission_id=pid))

    await db.commit()
    return {
        "status": "updated",
        "role_id": str(rid),
        "permissions": data.permission_names,
    }


# ========== User Permission Management (Super Admin only) ==========
@router.get("/users")
async def list_users(
    search: Optional[str] = None,
    role: Optional[str] = None,
    org_id: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    current_user=Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    base_query = select(User)

    if search:
        base_query = base_query.where(
            or_(
                User.email.contains(search),
                User.full_name.contains(search),
            )
        )
    if role:
        base_query = base_query.where(User.role == role)
    if org_id:
        oid = parse_uuid(org_id, "org_id")
        base_query = base_query.where(User.organization_id == oid)

    total = await db.scalar(
        select(func.count()).select_from(base_query.subquery())
    )

    result = await db.execute(
        base_query.order_by(User.created_at.desc()).offset(offset).limit(limit)
    )
    users = result.scalars().all()

    # Bulk load role ids by role name
    roles_res = await db.execute(select(Role.id, Role.name))
    role_map = {name: str(rid) for rid, name in roles_res.all()}

    # Bulk load organization names
    org_ids = list({u.organization_id for u in users if u.organization_id})
    org_map = {}
    if org_ids:
        org_res = await db.execute(
            select(Organization.id, Organization.name).where(
                Organization.id.in_(org_ids)
            )
        )
        org_map = {oid: name for oid, name in org_res.all()}

    user_list = []
    for u in users:
        user_list.append(
            {
                "id": str(u.id),
                "email": u.email,
                "full_name": u.full_name,
                "role": u.role,
                "role_id": role_map.get(u.role),
                "organization_id": str(u.organization_id)
                if u.organization_id
                else None,
                "organization_name": org_map.get(u.organization_id),
                "is_active": u.is_active,
                "created_at": u.created_at.isoformat() if u.created_at else None,
            }
        )

    return {
        "data": user_list,
        "total": total or 0,
        "offset": offset,
        "limit": limit,
    }


@router.get("/users/{user_id}/permissions")
async def get_user_permissions(
    user_id: str,
    current_user=Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """
    Return both:
      - role_permissions: inherited defaults from Permission Matrix for the user's role
      - user_permissions: extra overrides stored in UserPermission
      - effective_permissions: union of role + user overrides
    """
    uid = parse_uuid(user_id, "user_id")
    user = await db.get(User, uid)
    if not user:
        raise HTTPException(404, "User not found")

    role_id = None
    role_perms = []

    if user.role:
        role_res = await db.execute(select(Role).where(Role.name == user.role))
        role = role_res.scalar_one_or_none()
        if role:
            role_id = str(role.id)
            rp_res = await db.execute(
                select(Permission.name)
                .join(
                    RolePermission,
                    RolePermission.permission_id == Permission.id,
                )
                .where(RolePermission.role_id == role.id)
            )
            role_perms = list(dict.fromkeys(rp_res.scalars().all()))

    up_res = await db.execute(
        select(Permission.name)
        .join(
            UserPermission,
            UserPermission.permission_id == Permission.id,
        )
        .where(UserPermission.user_id == user.id)
    )
    user_perms = list(dict.fromkeys(up_res.scalars().all()))

    effective = list(dict.fromkeys(role_perms + user_perms))

    return {
        "user_id": str(user.id),
        "role": user.role,
        "role_id": role_id,
        "role_permissions": role_perms,
        "user_permissions": user_perms,
        "permissions": user_perms,  # backward compatibility
        "effective_permissions": effective,
    }


@router.put("/users/{user_id}/permissions")
async def update_user_permissions(
    user_id: str,
    data: UserPermissionUpdate,
    current_user=Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Replace the user's extra override permissions with the provided list."""
    uid = parse_uuid(user_id, "user_id")
    user = await db.get(User, uid)
    if not user:
        raise HTTPException(404, "User not found")

    perm_result = await db.execute(
        select(Permission).where(Permission.name.in_(data.permission_names))
    )
    perm_ids = [p.id for p in perm_result.scalars()]

    await db.execute(
        UserPermission.__table__.delete().where(
            UserPermission.user_id == user.id
        )
    )

    for pid in perm_ids:
        db.add(UserPermission(user_id=user.id, permission_id=pid))

    await db.commit()
    return {
        "status": "updated",
        "user_id": str(user.id),
        "permissions": data.permission_names,
    }