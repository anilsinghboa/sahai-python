
import pytest
from unittest.mock import patch
from modules.digitalmarketing.facebook.services import FacebookBoostService
from modules.digitalmarketing.facebook.repositories import FacebookBoostRepository, FacebookPostRepository

@pytest.mark.asyncio
async def test_boost_eligible_post(db_session, mock_org):
    post_repo = FacebookPostRepository()
    boost_repo = FacebookBoostRepository()
    service = FacebookBoostService(post_repo, boost_repo)
    post = await post_repo.create(db_session, organization_id=mock_org.id, page_id="123",
                                  content="Published", status="published", meta_post_id="456")
    await db_session.commit()
    with patch.object(service, '_get_page_token', return_value="fake_token"):
        with patch('modules.digitalmarketing.facebook.client.FacebookGraphClient.create_boost_ad',
                   return_value={"campaign_id": "c1", "adset_id": "a1", "ad_id": "ad1"}):
            with patch('modules.digitalmarketing.facebook.client.FacebookGraphClient.get_post_eligibility',
                       return_value={"eligible": True}):
                boost = await service.create_boost(
                    db_session,
                    mock_org.id,
                    str(post.id),
                    daily_budget=500,
                    duration_days=7,
                    targeting={"age_min": 18}
                )
                assert boost.meta_campaign_id == "c1"
                boosts = await boost_repo.get_by_org(db_session, mock_org.id)
                assert len(boosts) == 1
