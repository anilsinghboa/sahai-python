from datetime import datetime, timezone

from modules.conversations.services.conversation import ConversationService


def test_get_preview_text_returns_media_label_and_truncates_text():
    service = ConversationService.__new__(ConversationService)

    media_preview = service._get_preview_text({"last_message": {"message_type": "image", "text": "hi"}})
    assert media_preview == "📷 Media"

    long_text_preview = service._get_preview_text({
        "last_message": {"message_type": "text", "text": "This is a very long preview that should be truncated"}
    })
    assert long_text_preview == "This is a very long preview..."


def test_matches_filter_supports_unread_starred_pending_and_awaiting_reply():
    service = ConversationService.__new__(ConversationService)

    base_conv = {
        "unread_count": 2,
        "is_starred": True,
        "last_customer_message_at": datetime(2024, 1, 2, tzinfo=timezone.utc),
        "last_message_at": datetime(2024, 1, 1, tzinfo=timezone.utc),
    }

    assert service._matches_filter(base_conv, "unread") is True
    assert service._matches_filter(base_conv, "starred") is True
    assert service._matches_filter(base_conv, "pending") is True
    assert service._matches_filter(base_conv, "awaiting_reply") is False

    assert service._matches_filter({**base_conv, "is_starred": False}, "starred") is False
    assert service._matches_filter({**base_conv, "unread_count": 0}, "unread") is False
