
import pytest
from unittest.mock import patch
from modules.digitalmarketing.facebook.services import FacebookPostService
from modules.digitalmarketing.facebook.repositories import FacebookPostRepository

@pytest.mark.asyncio
async def test_create_text_post(db_session, mock_org):
    repo = FacebookPostRepository()
    service = FacebookPostService(repo)
    with patch.object(service, '_get_page_token', return_value="fake_token"):
        with patch('modules.digitalmarketing.facebook.client.FacebookGraphClient.post_text', return_value={"id": "123"}):
            result = await service.publish_post(
                db_session,
                mock_org.id,
                "123456789",
                title="Test",
                content="Hello",
                hashtags="#test",
                media_url=None,
                media_type=None
            )
            assert result["post_id"] == "123"
            posts = await repo.get_by_org(db_session, mock_org.id)
            assert len(posts) == 1
            assert posts[0].status == "published"

@pytest.mark.asyncio
async def test_create_draft(db_session, mock_org):
    repo = FacebookPostRepository()
    service = FacebookPostService(repo)
    result = await service.save_draft_post(
        db_session,
        mock_org.id,
        "123456789",
        title="Draft",
        content="Draft content",
        hashtags="#draft",
        media_url=None,
        media_type=None
    )
    assert "db_id" in result
    posts = await repo.get_by_org(db_session, mock_org.id)
    assert len(posts) == 1
    assert posts[0].status == "draft"

@pytest.mark.asyncio
async def test_delete_draft(db_session, mock_org):
    repo = FacebookPostRepository()
    post = await repo.create(db_session, organization_id=mock_org.id, page_id="123",
                             content="Draft", status="draft")
    await db_session.commit()
    await db_session.delete(post)
    await db_session.commit()
    posts = await repo.get_by_org(db_session, mock_org.id)
    assert len(posts) == 0
