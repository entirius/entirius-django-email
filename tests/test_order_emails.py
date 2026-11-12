# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Order confirmation and cancellation: render matrix, layout rules, wording overrides, multipart send."""

import re
from dataclasses import replace

import pytest
from django.core import mail

from django_email.dto import DeliveryBlock, OrderItemRow, PaymentBlock
from django_email.models import CheckoutOrderCanceled, CheckoutOrderConfirmation
from django_email.service.checkout.order_canceled import OrderCanceledEmail
from django_email.service.checkout.order_confirmation import (
    OrderConfirmationEmail,
    instructions_text,
    sanitize_instructions,
)
from django_email.service.checkout.order_email import SYSTEM_FONT_STACK, font_stack
from django_email.services import samples

from .factories import ChannelFactory, LangChannelConfigFactory, _get_or_create_language

LANGUAGES = ["pl", "en"]
SUBJECTS = {"pl": "Zamówienie SAMPLE-1001 — potwierdzenie", "en": "Order SAMPLE-1001 — confirmation"}
INSTRUCTIONS_MARK = "00 0000 0000 0000 0000 0000 0000"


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


def render_confirmation(channel, data, language="en"):
    return OrderConfirmationEmail(language=language, channel_idx=channel.idx).render(data)


def render_canceled(channel, data, language="en"):
    return OrderCanceledEmail(language=language, channel_idx=channel.idx).render(data)


def item_rows(html: str) -> list[str]:
    return [row for row in html.split("<table") if "SKU" in row]


PAYMENT_MARKS = {
    "pl": {"due": "Kwota do zapłaty", "cod": "Zapłacisz przy odbiorze:", "paid": "Płatność została przyjęta."},
    "en": {"due": "Amount due", "cod": "You will pay on delivery:", "paid": "Your payment has been received."},
}


@pytest.mark.parametrize("language", LANGUAGES)
@pytest.mark.parametrize("variant", ["transfer", "cod", "paid"])
def test_confirmation_render_matrix(channel, variant, language):
    data = samples.order_confirmation(variant)
    subject, text, html = render_confirmation(channel, data, language)

    marks = PAYMENT_MARKS[language]
    assert subject == SUBJECTS[language]
    for body in (text, html):
        assert all(item.name in body for item in data.parts[0].items)
        assert "163.00 PLN" in body
        assert "Parcel locker" in body
        assert (INSTRUCTIONS_MARK in body) is (variant == "transfer")
        assert (marks["due"] in body) is (variant == "transfer")
        assert (marks["cod"] in body) is (variant == "cod")
        assert (marks["paid"] in body) is (variant == "paid")


def test_transfer_box_carries_amount_and_title(channel):
    _subject, text, html = render_confirmation(channel, samples.order_confirmation("transfer"))

    assert "Amount due: <strong>163.00 PLN</strong>" in html
    assert "Transfer title: <strong>SAMPLE-1001</strong>" in html
    assert "Transfer title: SAMPLE-1001\n" in text


def test_cod_shows_amount_due_on_delivery(channel):
    _subject, text, html = render_confirmation(channel, samples.order_confirmation("cod"))

    assert "You will pay on delivery: <strong>163.00 PLN</strong>" in html
    assert "You will pay on delivery: 163.00 PLN" in text


def sub_headings(body: str) -> list[str]:
    """Part sub-headings: `<h3>` in HTML, a line of its own in text."""
    return re.findall(r"<h3[^>]*>([^<]*)</h3>", body) or re.findall(r"^(Order SAMPLE-\d+)$", body, flags=re.M)


def test_split_purchase_lists_each_part(channel):
    data = samples.order_confirmation("split")
    subject, text, html = render_confirmation(channel, data)

    assert subject == "Order SAMPLE-1001, SAMPLE-1002 — confirmation"
    for body in (text, html):
        assert sub_headings(body) == ["Order SAMPLE-1001", "Order SAMPLE-1002"]
        assert "Your purchase has been split into several orders" in body
        _head, first, second = re.split(r"<h3[^>]*>|^Order SAMPLE-100\d$", body, flags=re.M)
        assert "Linen shirt" in first and "Cotton socks" not in first
        assert "Cotton socks" in second
        assert body.count("163.00 PLN") == 1


def test_single_part_has_no_sub_heading_or_split_note(channel):
    _subject, text, html = render_confirmation(channel, samples.order_confirmation("paid"))

    for body in (text, html):
        assert "split into several orders" not in body
        assert sub_headings(body) == []


def test_pickup_point_or_delivery_address(channel):
    data = samples.order_confirmation("paid")
    _subject, text, html = render_confirmation(channel, data)
    for body in (text, html):
        assert "SAMPLE01 Parcel locker" in body
        assert "Delivery address" not in body

    courier = DeliveryBlock(method_name="Courier", price="15.00", address_lines=["7 Example Road", "00-002 Town"])
    _subject, text, html = render_confirmation(channel, replace(data, delivery=courier))
    for body in (text, html):
        assert "Delivery address" in body and "7 Example Road" in body
        assert "Pickup point" not in body


def test_item_rows_variant_line_and_no_picture(channel):
    _subject, text, html = render_confirmation(channel, samples.order_confirmation("paid"))

    shirt, socks = item_rows(html)
    assert "Size: M, Colour: blue" in shirt
    assert '<br><span style="font-size: 13px' not in socks
    assert all("<img" not in row for row in (shirt, socks))
    assert "  Size: M, Colour: blue\n" in text


@pytest.mark.parametrize("language", LANGUAGES)
@pytest.mark.parametrize("was_paid", [True, False])
def test_cancellation(channel, language, was_paid):
    data = samples.order_canceled("paid" if was_paid else "unpaid")
    subject, text, html = render_canceled(channel, data, language)

    assert "SAMPLE-1001" in subject
    refund = {"pl": "Wpłata zostanie zwrócona", "en": "The payment will be refunded"}[language]
    for body in (text, html):
        assert all(item.name in body for item in data.items)
        assert "173.00 PLN" in body
        assert (refund in body) is was_paid


@pytest.mark.parametrize("language", LANGUAGES)
@pytest.mark.parametrize("variant", ["transfer", "cod", "paid", "split", "canceled"])
def test_html_rules(channel, variant, language):
    if variant == "canceled":
        _subject, _text, html = render_canceled(channel, samples.order_canceled("paid"), language)
    else:
        _subject, _text, html = render_confirmation(channel, samples.order_confirmation(variant), language)

    assert "!important" not in html
    assert "None" not in html
    images = re.findall(r"<img[^>]*>", html)
    assert images and all('width="' in img and 'alt="' in img for img in images)
    assert re.findall(r'\blang="([^"]*)"', html) == [language]
    stripped = re.sub(r"<style.*?</style>", "", html, flags=re.S)
    assert "Linen shirt" in stripped and "</html>" in stripped
    assert max(len(line) for line in html.splitlines()) <= 998


def test_layout_without_channel_texts_leaks_no_none(channel):
    LangChannelConfigFactory(channel=ChannelFactory(idx="bare"), shop_name="", logo_url=None, header_mail="")
    _subject, text, html = render_confirmation(
        channel.__class__.objects.get(idx="bare"), samples.order_confirmation("cod")
    )

    assert "None" not in html
    assert "None" not in text


def test_instructions_are_sanitised(channel):
    unsafe = '<p onclick="steal()">Pay <a href="javascript:x()">here</a></p><script>alert(1)</script>'
    payment = PaymentBlock(method_name="Bank transfer", kind="transfer", is_paid=False, instructions_html=unsafe)
    data = replace(samples.order_confirmation("transfer"), payment=payment)

    _subject, _text, html = render_confirmation(channel, data)

    assert "<script" not in html and "alert(1)" not in html
    assert "onclick" not in html and "javascript:" not in html
    assert "<p>Pay " in html


def test_sanitiser_keeps_the_allowlist():
    cleaned = sanitize_instructions('<p><strong>a</strong> <a href="https://example.com">b</a><img src="x"></p>')

    assert "<strong>a</strong>" in cleaned
    assert 'href="https://example.com"' in cleaned
    assert "<img" not in cleaned


def test_instructions_in_the_text_part_keep_lines_and_decode_entities():
    text = instructions_text(sanitize_instructions("<p>Example Ltd</p><p>IBAN 00 1234<br>Tom &amp; Co</p>"))

    assert text == "Example Ltd\nIBAN 00 1234\nTom & Co"


@pytest.mark.parametrize(
    ("font_family", "expected"),
    [
        ("'Inter', sans-serif", f"'Inter', {SYSTEM_FONT_STACK}"),
        ("Georgia", f"Georgia, {SYSTEM_FONT_STACK}"),
        (None, SYSTEM_FONT_STACK),
    ],
)
def test_font_stack_puts_the_channel_font_before_the_system_stack(font_family, expected):
    assert font_stack(font_family) == expected


def test_customer_data_is_escaped(channel):
    item = OrderItemRow(name="<b>Bold</b>", variant_line=None, sku="X", quantity="1", unit_price="1", total_price="1")
    data = samples.order_confirmation("paid")
    data = replace(data, parts=[replace(data.parts[0], items=[item])], comment="<i>hi</i>")

    _subject, _text, html = render_confirmation(channel, data)

    assert "&lt;b&gt;Bold&lt;/b&gt;" in html
    assert "<i>hi</i>" not in html


def test_copy_overrides_replace_defaults(channel):
    CheckoutOrderConfirmation.objects.create(
        channel=channel, language=_get_or_create_language("en"), subject="Got <order_number>!", heading="Yay"
    )
    CheckoutOrderCanceled.objects.create(
        channel=channel, language=_get_or_create_language("en"), refund_note="Money back"
    )

    subject, _text, html = render_confirmation(channel, samples.order_confirmation("paid"))
    _subject, text, _html = render_canceled(channel, samples.order_canceled("paid"))

    assert subject == "Got SAMPLE-1001!"
    assert "Yay" in html
    assert "Thank you for your order" not in html
    assert "Money back" in text


def test_empty_copy_row_falls_back_to_gettext(channel):
    CheckoutOrderConfirmation.objects.create(channel=channel, language=_get_or_create_language("pl"), heading="")

    subject, _text, html = render_confirmation(channel, samples.order_confirmation("paid"), "pl")

    assert subject == SUBJECTS["pl"]
    assert "Dziękujemy za zamówienie" in html


@pytest.mark.usefixtures("locmem_email")
@pytest.mark.parametrize("bcc_types", [["ORDER_CONFIRMATION"], []])
def test_send_is_one_multipart_message_with_bcc(channel, bcc_types):
    channel.bcc_email = "admin@example.com"
    channel.bcc_email_types = bcc_types
    channel.save()

    OrderConfirmationEmail(language="en", channel_idx=channel.idx).send(
        email=["client@example.com"], data=samples.order_confirmation("transfer")
    )

    assert len(mail.outbox) == 1
    msg = mail.outbox[0]
    assert msg.subject == SUBJECTS["en"]
    assert "Linen shirt" in msg.body
    assert len(msg.alternatives) == 1 and msg.alternatives[0][1] == "text/html"
    assert msg.bcc == (["admin@example.com"] if bcc_types else [])


@pytest.mark.usefixtures("locmem_email")
def test_send_canceled(channel):
    OrderCanceledEmail(language="pl", channel_idx=channel.idx).send(
        email=["client@example.com"], data=samples.order_canceled("unpaid")
    )

    msg = mail.outbox[0]
    assert msg.subject == "Zamówienie SAMPLE-1001 — anulowane"
    assert msg.alternatives[0][1] == "text/html"


def test_unknown_sample_variant():
    with pytest.raises(samples.UnknownSampleVariant):
        samples.order_confirmation("nope")
    with pytest.raises(samples.UnknownSampleVariant):
        samples.order_canceled("split")
