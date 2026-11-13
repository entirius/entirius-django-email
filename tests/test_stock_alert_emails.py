# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Back-in-stock emails: render matrix, layout rules, wording overrides, headers, admin API halves, media URLs."""

import re
from dataclasses import replace

import pytest
from django.contrib.auth.models import User
from django.core import mail
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from django_email import settings as email_settings
from django_email.models import StockAlertsEmail
from django_email.service.stock_alerts.available import StockAlertAvailableEmail
from django_email.service.stock_alerts.signup import StockAlertSignupEmail
from django_email.services import samples
from django_email.urls_helper import absolute_media_url

from .factories import ChannelFactory, LangChannelConfigFactory, _get_or_create_language

LANGUAGES = ["pl", "en"]
SERVICES = {"signup": StockAlertSignupEmail, "available": StockAlertAvailableEmail}
SUBJECTS = {
    ("signup", "pl"): "Damy znać, gdy Linen shirt wróci do sprzedaży",
    ("signup", "en"): "We will let you know when Linen shirt is back",
    ("available", "pl"): "Linen shirt — znów dostępny",
    ("available", "en"): "Linen shirt is back in stock",
}
CANCEL_LABELS = {"pl": "Anuluj powiadomienie", "en": "Cancel this alert"}
SIGNUP_KEYS = {"signup_subject", "signup_heading", "signup_text", "button_label", "cancel_label"}
AVAILABLE_KEYS = {"available_subject", "available_heading", "available_text", "limited_note", "button_label",
                  "cancel_label"}  # fmt: skip


@pytest.fixture
def channel(db):
    channel = ChannelFactory(idx="sample-shop")
    LangChannelConfigFactory(channel=channel, shop_name="Sample Shop", logo_url="https://example.com/logo.png")
    for iso2 in LANGUAGES:
        _get_or_create_language(iso2)
    return channel


@pytest.fixture
def locmem_email(settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    mail.outbox = []


def render(channel, kind="available", data=None, language="en"):
    return SERVICES[kind](language=language, channel_idx=channel.idx).render(data or samples.stock_alert())


@pytest.mark.parametrize("language", LANGUAGES)
@pytest.mark.parametrize("kind", ["signup", "available"])
def test_render_matrix(channel, kind, language):
    data = samples.stock_alert()
    subject, text, html = render(channel, kind, data, language)

    assert subject == SUBJECTS[(kind, language)]
    for body in (text, html):
        assert "Linen shirt" in body
        assert "Size: M" in body
        assert "129.00 PLN" in body
        assert data.product_url.replace("&", "&amp;") in body or data.product_url in body
        assert "variant=SAMPLE-SHIRT-M" in body
        assert data.cancel_url in body
        assert CANCEL_LABELS[language] in body


def test_cancel_link_is_the_footer_unsubscribe_link(channel):
    data = samples.stock_alert()
    _subject, _text, html = render(channel, "signup", data)

    assert f'<a href="{data.cancel_url}"' in html
    assert "Unsubscribe" not in html


def test_limited_note_only_in_the_available_email(channel):
    note = "Quantities are limited"
    assert note in render(channel, "available")[2]
    assert note not in render(channel, "signup")[2]


def test_picture_row_absent_without_an_image(channel):
    _subject, _text, html = render(channel, data=replace(samples.stock_alert(), image_url=None))

    assert "sample-shirt.jpg" not in html
    assert html.count("<img") == 1  # the logo only


def test_picture_row_with_an_image(channel):
    _subject, _text, html = render(channel)

    assert re.search(r'<img src="https://example.com/media/sample-shirt.jpg" width="240" alt="Linen shirt"', html)


def test_price_and_variant_rows_absent_without_data(channel):
    data = replace(samples.stock_alert(), price=None, currency=None, variant_line=None)
    _subject, text, html = render(channel, data=data)

    for body in (text, html):
        assert "129.00" not in body
        assert "Size: M" not in body
        assert "None" not in body


@pytest.mark.parametrize("language", LANGUAGES)
@pytest.mark.parametrize("kind", ["signup", "available"])
def test_html_rules(channel, kind, language):
    _subject, _text, html = render(channel, kind, language=language)

    assert "!important" not in html
    assert "None" not in html
    images = re.findall(r"<img[^>]*>", html)
    assert images and all('width="' in img and 'alt="' in img for img in images)
    assert re.findall(r'\blang="([^"]*)"', html) == [language]
    stripped = re.sub(r"<style.*?</style>", "", html, flags=re.S)
    assert "Linen shirt" in stripped and "</html>" in stripped
    assert max(len(line) for line in html.splitlines()) <= 998


def test_product_name_is_escaped(channel):
    _subject, _text, html = render(channel, data=replace(samples.stock_alert(), product_name="<b>Bold</b>"))

    assert "&lt;b&gt;Bold&lt;/b&gt;" in html
    assert "<b>Bold</b>" not in html


@pytest.mark.usefixtures("locmem_email")
@pytest.mark.parametrize("kind", ["signup", "available"])
def test_send_is_one_multipart_message_with_list_unsubscribe(channel, kind):
    data = samples.stock_alert()
    SERVICES[kind](language="en", channel_idx=channel.idx).send(email=["client@example.com"], data=data)

    assert len(mail.outbox) == 1
    msg = mail.outbox[0]
    assert msg.subject == SUBJECTS[(kind, "en")]
    assert msg.alternatives[0][1] == "text/html"
    assert msg.extra_headers["List-Unsubscribe"] == f"<{data.cancel_url}>"
    assert "List-Unsubscribe-Post" not in msg.extra_headers
    assert "List-Unsubscribe" in msg.message().as_string()


def test_copy_overrides_replace_defaults(channel):
    StockAlertsEmail.objects.create(
        channel=channel,
        language=_get_or_create_language("en"),
        available_subject="Back: <product_name>!",
        available_heading="Hooray",
        cancel_label="Stop it",
    )

    subject, text, html = render(channel)

    assert subject == "Back: Linen shirt!"
    assert "Hooray" in html and "It is back in stock" not in html
    assert "Stop it" in text and "Stop it" in html


def test_empty_copy_row_falls_back_to_gettext(channel):
    StockAlertsEmail.objects.create(channel=channel, language=_get_or_create_language("pl"), signup_heading="")

    subject, _text, html = render(channel, "signup", language="pl")

    assert subject == SUBJECTS[("signup", "pl")]
    assert "Jesteś na liście" in html


@pytest.mark.parametrize(
    ("path", "base", "expected"),
    [
        ("https://cdn.example/a.jpg", None, "https://cdn.example/a.jpg"),
        ("/media/a.jpg", "https://shop.example/", "https://shop.example/media/a.jpg"),
        ("media/a.jpg", "https://shop.example", "https://shop.example/media/a.jpg"),
        ("/media/a.jpg", None, None),
    ],
)
def test_absolute_media_url(monkeypatch, path, base, expected):
    monkeypatch.setattr(email_settings, "EMAIL_MEDIA_BASE_URL", base)

    assert absolute_media_url(path) == expected


@pytest.fixture
def staff_api(db):
    user = User.objects.create_user(username="staff", password="x", is_staff=True)
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return client


@pytest.mark.parametrize(
    ("slug", "keys"), [("stock-alerts-signup", SIGNUP_KEYS), ("stock-alerts-available", AVAILABLE_KEYS)]
)
def test_admin_api_returns_only_the_slug_half(channel, staff_api, slug, keys):
    row = StockAlertsEmail.objects.create(channel=channel, language=_get_or_create_language("en"))
    url = f"/api/email/v2/admin/{channel.idx}/templates/{slug}/{row.pk}/"

    body = staff_api.get(url).json()
    other = (SIGNUP_KEYS | AVAILABLE_KEYS) - keys

    assert keys <= set(body)
    assert not other & set(body)


def test_admin_api_update_ignores_the_other_half(channel, staff_api):
    row = StockAlertsEmail.objects.create(channel=channel, language=_get_or_create_language("en"))
    url = f"/api/email/v2/admin/{channel.idx}/templates/stock-alerts-signup/{row.pk}/"

    response = staff_api.patch(url, {"signup_heading": "Saved", "available_heading": "Nope"}, format="json")

    row.refresh_from_db()
    assert response.status_code == 200
    assert (row.signup_heading, row.available_heading) == ("Saved", None)
