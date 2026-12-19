from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, func
from pydantic import BaseModel
from uuid import UUID
from typing import Optional

from modules.common.database import get_db
from modules.common.models import (
    Organization,
    User,
    Customer,
    Conversation,
    Lead,
    AIConfig,
    OrganizationChannel,
)
from modules.auth.jwt import get_current_super_admin, get_password_hash

router = APIRouter(prefix="/api/admin", tags=["Admin"])

# ---------- Channel type allow-list ----------
SUPPORTED_CHANNEL_TYPES = {
    "whatsapp",
    "facebook",
    "instagram",
    "telegram",
    "email",
    "openai",
}


def normalize_channel_type(channel_type: str) -> str:
    normalized = channel_type.strip().lower()
    if normalized not in SUPPORTED_CHANNEL_TYPES:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Unsupported channel type: {channel_type}. "
                f"Supported: {sorted(SUPPORTED_CHANNEL_TYPES)}"
            ),
        )
    return normalized


# ---------- Pydantic models ----------
class OrganizationApprove(BaseModel):
    status: str  # active, suspended


class OrganizationCreate(BaseModel):
    name: str
    business_type: Optional[str] = None
    gst: Optional[str] = None
    description: Optional[str] = None
    admin_email: str
    admin_password: str
    whatsapp_phone_number: Optional[str] = None


class OrganizationUpdate(BaseModel):
    name: Optional[str] = None
    business_type: Optional[str] = None
    gst: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    plan: Optional[str] = None
    whatsapp_phone_number: Optional[str] = None


class UserEmailUpdate(BaseModel):
    email_verified: bool


class ChannelConfigUpdate(BaseModel):
    enabled: bool = True
    config: dict = {}


class AIConfigUpdate(BaseModel):
    system_prompt: Optional[str] = None
    temperature: Optional[float] = None
    max_tokens: Optional[int] = None
    enable_lead_capture: Optional[bool] = None


# ---------- Helpers ----------
async def get_org_admin_email(org_id: UUID, db: AsyncSession) -> Optional[str]:
    result = await db.execute(
        select(User.email).where(
            User.organization_id == org_id, User.role == "org_admin"
        )
    )
    return result.scalar_one_or_none()


def serialize_channel(ch: OrganizationChannel) -> dict:
    return {
        "id": str(ch.id),
        "organization_id": str(ch.organization_id),
        "channel_type": ch.channel_type,
        "enabled": ch.enabled,
        "config": ch.config or {},
        "created_at": ch.created_at.isoformat() if ch.created_at else None,
        "updated_at": ch.updated_at.isoformat() if ch.updated_at else None,
    }


# ---------- Organizations ----------
@router.get("/organizations")
async def list_organizations(
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_super_admin),
):
    query = select(Organization)
    if status:
        query = query.where(Organization.status == status)
    result = await db.execute(query.order_by(Organization.created_at.desc()))
    orgs = result.scalars().all()

    enriched = []
    for org in orgs:
        admin_email = await get_org_admin_email(org.id, db)
        enriched.append(
            {
                "id": org.id,
                "name": org.name,
                "business_type": org.business_type,
                "whatsapp_phone_number": org.whatsapp_phone_number,
                "status": org.status,
                "plan": org.plan,
                "created_at": org.created_at.isoformat() if org.created_at else None,
                "admin_email": admin_email,
            }
        )
    return enriched


@router.post("/organizations")
async def create_organization(
    org_data: OrganizationCreate,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_super_admin),
):
    result = await db.execute(select(User).where(User.email == org_data.admin_email))
    if result.scalar_one_or_none():
        raise HTTPException(400, "Admin email already registered")

    new_org = Organization(
        name=org_data.name,
        business_type=org_data.business_type,
        status="active",
        settings={"gst": org_data.gst, "description": org_data.description},
        whatsapp_phone_number=org_data.whatsapp_phone_number,
    )
    db.add(new_org)
    await db.flush()

    hashed = get_password_hash(org_data.admin_password)
    new_user = User(
        email=org_data.admin_email,
        password_hash=hashed,
        full_name=org_data.name,
        role="org_admin",
        organization_id=new_org.id,
        is_active=True,
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_org)
    return new_org


@router.patch("/organizations/{org_id}/status")
async def update_org_status(
    org_id: UUID,
    data: OrganizationApprove,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_super_admin),
):
    stmt = (
        update(Organization)
        .where(Organization.id == org_id)
        .values(status=data.status)
    )
    await db.execute(stmt)
    await db.commit()
    return {"status": "updated"}


@router.put("/organizations/{org_id}")
async def update_organization(
    org_id: UUID,
    data: OrganizationUpdate,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_super_admin),
):
    result = await db.execute(select(Organization).where(Organization.id == org_id))
    org = result.scalar_one_or_none()
    if not org:
        raise HTTPException(404, "Organization not found")

    update_data = data.dict(exclude_unset=True)
    if "gst" in update_data or "description" in update_data:
        current_settings = org.settings or {}
        if "gst" in update_data:
            current_settings["gst"] = update_data.pop("gst")
        if "description" in update_data:
            current_settings["description"] = update_data.pop("description")
        org.settings = current_settings

    for key, value in update_data.items():
        setattr(org, key, value)

    await db.commit()
    return {"status": "updated"}


@router.delete("/organizations/{org_id}")
async def delete_organization(
    org_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_super_admin),
):
    await db.execute(delete(User).where(User.organization_id == org_id))
    await db.execute(delete(Organization).where(Organization.id == org_id))
    await db.commit()
    return {"status": "deleted"}


@router.get("/organizations/{org_id}")
async def get_organization_details(
    org_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_super_admin),
):
    org = await db.execute(select(Organization).where(Organization.id == org_id))
    org_obj = org.scalar_one_or_none()
    if not org_obj:
        raise HTTPException(404, "Organization not found")

    customers = await db.execute(
        select(func.count(Customer.id)).where(
            Customer.organization_id == org_id, Customer.deleted_at.is_(None)
        )
    )
    conversations = await db.execute(
        select(func.count(Conversation.id)).where(
            Conversation.organization_id == org_id
        )
    )
    leads = await db.execute(
        select(func.count(Lead.id)).where(Lead.organization_id == org_id)
    )

    admin_email = await get_org_admin_email(org_id, db)

    return {
        "organization": {
            "id": org_obj.id,
            "name": org_obj.name,
            "business_type": org_obj.business_type,
            "whatsapp_phone_number": org_obj.whatsapp_phone_number,
            "status": org_obj.status,
            "plan": org_obj.plan,
            "settings": org_obj.settings,
            "created_at": org_obj.created_at.isoformat() if org_obj.created_at else None,
            "admin_email": admin_email,
        },
        "stats": {
            "customers": customers.scalar() or 0,
            "conversations": conversations.scalar() or 0,
            "leads": leads.scalar() or 0,
        },
    }


@router.get("/stats")
async def get_admin_stats(
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_super_admin),
):
    total_orgs = (await db.execute(select(func.count(Organization.id)))).scalar()
    total_customers = (
        await db.execute(
            select(func.count(Customer.id)).where(Customer.deleted_at.is_(None))
        )
    ).scalar()
    total_conversations = (
        await db.execute(select(func.count(Conversation.id)))
    ).scalar()
    total_leads = (await db.execute(select(func.count(Lead.id)))).scalar()
    return {
        "totalOrganizations": total_orgs or 0,
        "totalCustomers": total_customers or 0,
        "totalConversations": total_conversations or 0,
        "totalLeads": total_leads or 0,
    }


# ---------- Users ----------
@router.get("/organizations/{org_id}/users")
async def get_org_users(
    org_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_super_admin),
):
    result = await db.execute(select(User).where(User.organization_id == org_id))
    users = result.scalars().all()
    return [
        {
            "id": u.id,
            "email": u.email,
            "full_name": u.full_name,
            "role": u.role,
            "email_verified": u.email_verified,
        }
        for u in users
    ]


@router.patch("/users/{user_id}/verify-email")
async def verify_user_email(
    user_id: UUID,
    data: UserEmailUpdate,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_super_admin),
):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(404, "User not found")
    user.email_verified = data.email_verified
    await db.commit()
    return {"status": "updated"}


# ---------- Channels ----------
@router.get("/organizations/{org_id}/channels")
async def list_org_channels(
    org_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_super_admin),
):
    result = await db.execute(
        select(OrganizationChannel).where(
            OrganizationChannel.organization_id == org_id
        )
    )
    channels = result.scalars().all()
    return [serialize_channel(ch) for ch in channels]


@router.post("/organizations/{org_id}/channels/{channel_type}")
async def create_or_update_channel(
    org_id: UUID,
    channel_type: str,
    data: ChannelConfigUpdate,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_super_admin),
):
    channel_type = normalize_channel_type(channel_type)

    stmt = select(OrganizationChannel).where(
        OrganizationChannel.organization_id == org_id,
        OrganizationChannel.channel_type == channel_type,
    )
    result = await db.execute(stmt)
    channel = result.scalar_one_or_none()

    if not channel:
        channel = OrganizationChannel(
            organization_id=org_id,
            channel_type=channel_type,
            enabled=data.enabled,
            config=data.config,
        )
        db.add(channel)
    else:
        channel.enabled = data.enabled
        channel.config = data.config

    await db.commit()
    await db.refresh(channel)
    return serialize_channel(channel)


@router.put("/organizations/{org_id}/channels/{channel_type}")
async def update_org_channel(
    org_id: UUID,
    channel_type: str,
    data: ChannelConfigUpdate,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_super_admin),
):
    channel_type = normalize_channel_type(channel_type)

    stmt = select(OrganizationChannel).where(
        OrganizationChannel.organization_id == org_id,
        OrganizationChannel.channel_type == channel_type,
    )
    result = await db.execute(stmt)
    channel = result.scalar_one_or_none()

    if not channel:
        channel = OrganizationChannel(
            organization_id=org_id,
            channel_type=channel_type,
            enabled=data.enabled,
            config=data.config,
        )
        db.add(channel)
    else:
        channel.enabled = data.enabled
        channel.config = data.config

    await db.commit()
    await db.refresh(channel)
    return serialize_channel(channel)


@router.delete("/organizations/{org_id}/channels/{channel_type}")
async def delete_channel(
    org_id: UUID,
    channel_type: str,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_super_admin),
):
    channel_type = normalize_channel_type(channel_type)

    await db.execute(
        delete(OrganizationChannel).where(
            OrganizationChannel.organization_id == org_id,
            OrganizationChannel.channel_type == channel_type,
        )
    )
    await db.commit()
    return {"status": "deleted"}


# ---------- AI Config ----------
@router.get("/organizations/{org_id}/ai-config")
async def get_org_ai_config(
    org_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_super_admin),
):
    result = await db.execute(
        select(AIConfig).where(AIConfig.organization_id == org_id)
    )
    config = result.scalar_one_or_none()
    if not config:
        return {
            "system_prompt": "You are a helpful AI assistant.",
            "temperature": 0.7,
            "max_tokens": 500,
            "enable_lead_capture": True,
        }
    return {
        "system_prompt": config.system_prompt,
        "temperature": config.temperature,
        "max_tokens": config.max_tokens,
        "enable_lead_capture": config.enable_lead_capture,
    }


@router.put("/organizations/{org_id}/ai-config")
async def update_org_ai_config(
    org_id: UUID,
    data: AIConfigUpdate,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_super_admin),
):
    result = await db.execute(
        select(AIConfig).where(AIConfig.organization_id == org_id)
    )
    config = result.scalar_one_or_none()
    if not config:
        config = AIConfig(organization_id=org_id)
        db.add(config)
    update_data = data.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(config, key, value)
    await db.commit()
    return {
        "system_prompt": config.system_prompt,
        "temperature": config.temperature,
        "max_tokens": config.max_tokens,
        "enable_lead_capture": config.enable_lead_capture,
    }