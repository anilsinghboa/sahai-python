
import sys
import os
sys.path.insert(0, os.getcwd())

import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from modules.common.database import Base
from modules.common.models import Organization, User, OrganizationChannel
import uuid

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "postgresql+asyncpg://localhost/test_wabot_db")

@pytest_asyncio.fixture(scope="session")
async def engine():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()

@pytest_asyncio.fixture
async def db_session(engine):
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with async_session() as session:
        async with session.begin():
            yield session
        await session.rollback()

@pytest_asyncio.fixture
def mock_org():
    return Organization(id=uuid.uuid4(), name="Test Org")

@pytest_asyncio.fixture
def mock_user(mock_org):
    return User(id=uuid.uuid4(), organization_id=mock_org.id, role="org_admin")

@pytest_asyncio.fixture
def mock_channel(mock_org):
    return OrganizationChannel(
        id=uuid.uuid4(),
        organization_id=mock_org.id,
        channel_type="facebook",
        enabled=True,
        config={"page_id": "123456789", "page_access_token": "fake_token"}
    )
