import pytest
from modules.conversations.quick_replies import render_quick_reply_content


def test_render_quick_reply_substitutes_multiple_placeholders():
    context = {
        "customer_name": "Asha",
        "customer_phone_number": "+919999999999",
    }

    rendered = render_quick_reply_content(
        "Hi {{customer_name}} ({{customer_phone_number}}) — thanks!",
        context
    )

    assert rendered == "Hi Asha (+919999999999) — thanks!"


def test_render_quick_reply_handles_missing_placeholders():
    context = {"customer_name": "Asha"}

    rendered = render_quick_reply_content(
        "Hi {{customer_name}}, your phone is {{customer_phone_number}}",
        context
    )

    # Missing placeholders are replaced with empty strings
    assert rendered == "Hi Asha, your phone is "


def test_render_quick_reply_handles_nested_keys():
    context = {
        "customer": {
            "name": "Asha",
            "phone": "+919999999999"
        }
    }

    rendered = render_quick_reply_content(
        "Hi {{customer.name}} — {{customer.phone}}",
        context
    )

    assert rendered == "Hi Asha — +919999999999"


def test_render_quick_reply_handles_none_context():
    rendered = render_quick_reply_content("Hi {{name}}", None)
    assert rendered == "Hi "


def test_render_quick_reply_handles_empty_string():
    rendered = render_quick_reply_content("", {})
    assert rendered == ""
