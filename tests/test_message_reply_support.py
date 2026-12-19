from modules.conversations.schemas import MessageCreate


def test_message_create_accepts_reply_to_id():
    payload = MessageCreate(text="Hello", reply_to_id="123e4567-e89b-12d3-a456-426614174000")

    assert payload.text == "Hello"
    assert payload.reply_to_id == "123e4567-e89b-12d3-a456-426614174000"
