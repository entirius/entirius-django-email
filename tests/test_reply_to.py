# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Reply-To of a channel: `Channel.reply_to_email`, its per-language override in `from_t9n`, and every send path."""

import email.policy
from email import message_from_bytes

import django
import pytest
from django.core import mail
from process_logger import ProcessLogger

from django_email.domain import EmailDomain
from django_email.models import Channel

from .email_cases import CASES, make_channel, send_case

SHOP = "shop@example.com"


@pytest.fixture(autouse=True)
def locmem_email(settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    mail.outbox = []


def send(extra_headers=None, reply_to=SHOP):
    domain = EmailDomain()
    domain.set_logger(ProcessLogger("TEST_REPLY_TO"))
    domain.set_reply_to(reply_to)
    domain.send_email("Hi", "body", ["user@example.com"], html_message="<b>body</b>", extra_headers=extra_headers)
    return mail.outbox[-1].message()


@pytest.mark.parametrize(
    ("reply_to_email", "from_t9n", "expected"),
    [
        (None, None, None),
        ("", {}, None),
        (SHOP, None, SHOP),
        (SHOP, {"pl": {"reply_to_email": "pl@example.com"}}, "pl@example.com"),
        (None, {"pl": {"reply_to_email": "pl@example.com"}}, "pl@example.com"),
        (SHOP, {"en": {"reply_to_email": "en@example.com"}}, SHOP),
        (SHOP, {"pl": {"from_email": "noreply@example.com"}}, SHOP),
        (SHOP, {"pl": {"reply_to_email": ""}}, SHOP),
        (SHOP, {"pl": None}, SHOP),
    ],
)
def test_language_override_then_channel(reply_to_email, from_t9n, expected):
    assert Channel(reply_to_email=reply_to_email, from_t9n=from_t9n).get_reply_to("pl") == expected


def test_domain_sets_the_header():
    assert send().get_all("Reply-To") == [SHOP]


@pytest.mark.parametrize("empty", [None, ""])
def test_domain_without_reply_to_sends_no_header(empty):
    assert send(reply_to=empty)["Reply-To"] is None


@pytest.mark.parametrize("name", ["Reply-To", "reply-to"])
def test_reply_to_in_extra_headers_wins(name):
    assert send(extra_headers={name: "ticket@example.com"}).get_all("Reply-To") == ["ticket@example.com"]


def test_other_extra_headers_keep_the_channel_reply_to():
    message = send(extra_headers={"List-Unsubscribe": "<https://example.com/u>"})

    assert message["Reply-To"] == SHOP
    assert message["List-Unsubscribe"] == "<https://example.com/u>"


@pytest.mark.django_db
@pytest.mark.parametrize("case", CASES, ids=lambda case: case.name)
def test_every_email_type_carries_the_channel_reply_to(tmp_path, case):
    channel = make_channel()
    assert send_case(case, channel, "pl", tmp_path).message()["Reply-To"] is None

    channel.reply_to_email = SHOP
    channel.save()
    assert send_case(case, channel, "pl", tmp_path).message()["Reply-To"] == SHOP


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("reply_to_email", "footer_copy", "asks_not_to_reply"),
    [(None, "", True), (SHOP, "", False), (SHOP, "Own", False)],
)
def test_footer_does_not_refuse_replies_the_channel_takes(tmp_path, reply_to_email, footer_copy, asks_not_to_reply):
    channel = make_channel()
    channel.reply_to_email = reply_to_email
    channel.save()
    channel.lang_configs.update(footer_automatic_copy=footer_copy)

    message = send_case(CASES[0], channel, "en", tmp_path)

    for part in (message.alternatives[0][0], message.body):
        assert ("Please do not respond" in part) is asks_not_to_reply
        assert ("Own" in part) is bool(footer_copy)


def test_long_unsubscribe_url_is_not_encoded():
    """The SMTP backend passes `policy.SMTP` since Django 6.0; before that there is no such argument."""
    url = "https://example.com/newsletter/unsubscribe?token=" + "eyJ1:abc-" * 30
    send(extra_headers={"List-Unsubscribe": f"<{url}>"})
    kwargs = {"policy": email.policy.SMTP} if django.VERSION >= (6, 0) else {}
    wire = mail.outbox[-1].message(**kwargs).as_bytes()

    assert f"<{url}>".encode() in wire
    assert b"=?utf-8?" not in wire
    assert message_from_bytes(wire)["Reply-To"] == SHOP
