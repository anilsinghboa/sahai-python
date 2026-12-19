from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from modules.conversations.services.conversation import ConversationService


@pytest.mark.asyncio
async def test_compute_sla_status_handles_naive_customer_message_timestamp():
    service = ConversationService(session=None)
    conv = SimpleNamespace(last_customer_message_at=datetime(2024, 1, 1, 12, 0, 0))
    org = SimpleNamespace(sla_minutes=60)

    status, minutes_left = await service._compute_sla_status(conv, org)

    assert status in {"on_time", "breached"}
    assert isinstance(minutes_left, int)
