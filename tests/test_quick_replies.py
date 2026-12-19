from modules.conversations.quick_replies import render_quick_reply_content


def test_render_quick_reply_content_substitutes_placeholders():
    context = {
        "customer_name": "Asha",
        "customer_phone_number": "+919999999999",
    }

    rendered = render_quick_reply_content("Hi {{customer_name}} — thanks for reaching out!", context)

    assert rendered == "Hi Asha — thanks for reaching out!"
