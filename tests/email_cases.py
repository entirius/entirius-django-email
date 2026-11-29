# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""One fixed `send` per email type moved onto the shared layout: the wording snapshot and the layout tests share it."""

import html
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from django.core import mail

from django_email.domain import EmailDomain
from django_email.models import AllegroVirtualProduct, CheckoutInvoice, CheckoutVirtualProduct
from django_email.service import EmailService
from django_email.service.accounts.new_account import NewAccountEmail
from django_email.service.accounts.reset_password import ResetPasswordEmail
from django_email.service.agreements.newsletter_signup import NewsletterSignupEmail
from django_email.service.allegro.virtual_product import VirtualProductEmail as AllegroVirtualProductEmail
from django_email.service.checkout.invoice import InvoiceEmail
from django_email.service.checkout.virtual_product import VirtualProductEmail
from django_email.service.checkout.voucher_issued_by_admin import VoucherIssuedByAdminEmailService
from django_email.service.checkout.voucher_issued_on_purchase import VoucherIssuedOnPurchaseEmailService
from django_email.service.checkout.voucher_resend import VoucherResendEmailService
from django_email.service.contact_forms.booking_admin_notification import BookingAdminNotificationEmail
from django_email.service.contact_forms.booking_confirmation import BookingConfirmationEmail
from django_email.service.contact_forms.contact_form_client_copy import ContactFormClientCopyEmail
from django_email.service.contact_forms.contact_form_submission import ContactFormSubmissionEmail
from django_email.service.loyalty.coupon_confirmation import CouponConfirmationEmail
from django_email.service.returns.return_confirmation import ReturnConfirmationEmail

from .factories import ChannelFactory, LangChannelConfigFactory, _get_or_create_language

LANGUAGES = ["pl", "en"]
RECIPIENT = "client@example.com"
LINK = "https://shop.example.com/confirm/abc"

VOUCHER = {
    "code": "VCH-12345",
    "pin": "9876",
    "expires_at": datetime(2027, 1, 31, 12, 0, tzinfo=UTC),
    "balance": Decimal("100.00"),
    "currency": "PLN",
    "voucher_id": 1,
}
BOOKING = {
    "booker_name": "Anna Nowak",
    "booker_email": "anna@example.com",
    "booker_phone": "+48 600 000 000",
    "booker_company": "Acme",
    "booker_message": "First line\nSecond line",
    "meet_link": "https://meet.example.com/abc",
    "meeting_start": datetime(2027, 3, 3, 10, 0, tzinfo=UTC),
    "meeting_end": datetime(2027, 3, 3, 10, 30, tzinfo=UTC),
    "timezone": "UTC",
}
SUBMISSION = {
    "form_id": "42",
    "form_email": "anna@example.com",
    "form_type": "contact",
    "form_slug": "contact-us",
    "form_code": "CF-1",
    "form_body": "Question body",
    "form_body_rows": [{"label": "Question", "value": "Do you ship abroad?\nThanks"}],
}
PRODUCTS = [
    VirtualProductEmail.Product(name="Game", key="KEY-1", additional_key="EXTRA-1"),
    VirtualProductEmail.Product(name="Song", key="KEY-2"),
]
INSTRUCTIONS = [VirtualProductEmail.Instruction(name="Activation", content="Open the <b>launcher</b>.")]


@dataclass(frozen=True)
class Case:
    name: str
    service: type[EmailService]
    kwargs: dict = field(default_factory=dict)
    staff: bool = False
    attachments: int = 0


CASES = [
    Case("new_account", NewAccountEmail, {"username": "Jan", "confirmation_link": LINK}),
    Case("pass_reset", ResetPasswordEmail, {"confirmation_link": LINK}),
    Case(
        "newsletter_signup",
        NewsletterSignupEmail,
        {"confirmation_link": LINK, "username": "Jan", "unsubscribe_url": "https://shop.example.com/unsubscribe"},
    ),
    Case(
        "allegro_virtual_product",
        AllegroVirtualProductEmail,
        {"username": "Jan", "order_id": "A-1", "products": PRODUCTS, "instructions": INSTRUCTIONS},
    ),
    Case(
        "invoice",
        InvoiceEmail,
        {"username": "Jan", "order_id": "O-1", "invoice_pdf": b"%PDF-1.4", "invoice_filename": "invoice.pdf"},
        attachments=1,
    ),
    Case(
        "virtual_product",
        VirtualProductEmail,
        {"username": "Jan", "order_id": "O-1", "products": PRODUCTS, "instructions": INSTRUCTIONS},
    ),
    Case("voucher_issued_by_admin", VoucherIssuedByAdminEmailService, {**VOUCHER, "issue_reason": "Goodwill"}),
    Case("voucher_issued_on_purchase", VoucherIssuedOnPurchaseEmailService, VOUCHER),
    Case("voucher_resend", VoucherResendEmailService, VOUCHER),
    Case("booking_admin_notification", BookingAdminNotificationEmail, {"booking_context": BOOKING}, staff=True),
    Case("booking_confirmation", BookingConfirmationEmail, {"booking_context": BOOKING}),
    Case("contact_form_client_copy", ContactFormClientCopyEmail, {"submission_context": SUBMISSION}),
    Case("contact_form_submission", ContactFormSubmissionEmail, {"submission_context": SUBMISSION}, staff=True),
    Case(
        "get_coupon",
        CouponConfirmationEmail,
        {"username": "Jan", "confirmation_link": LINK, "loyalty_coupon": "LOYAL-10"},
    ),
    Case(
        "return",
        ReturnConfirmationEmail,
        {
            "first_name": "Jan",
            "last_name": "Kowalski",
            "customer_name": "",
            "customer_username": "",
            "customer_email": RECIPIENT,
            "return_id": "R-7",
            "order_id": "O-1",
            "order_pretty_id": "O-0001",
            "shop_shipping_address": "Returns, 1 Main St, Warsaw",
            "comment": "Too small",
        },
        attachments=1,
    ),
]


def make_channel():
    """A channel with fixed texts, so the rendered wording does not depend on factory sequences."""
    channel = ChannelFactory(idx="layout-shop")
    LangChannelConfigFactory(channel=channel, shop_name="Sample Shop", logo_url="https://example.com/logo.png")
    for iso2 in LANGUAGES:
        language = _get_or_create_language(iso2)
        copy = {"channel": channel, "language": language}
        AllegroVirtualProduct.objects.create(**copy, key_name="Key", additional_key_name="Extra key")
        CheckoutVirtualProduct.objects.create(**copy, key_name="Key", additional_key_name="Extra key")
        CheckoutInvoice.objects.create(
            **copy, intro="Invoice for order |order_id|", body="<p>Thank you, |user_name|.</p>", footer="Questions?"
        )
    return channel


def send_case(case: Case, channel, language: str, tmp_path: Path) -> mail.EmailMessage:
    """Send one email of the case into the locmem outbox and return it."""
    kwargs = dict(case.kwargs)
    if case.name == "return":
        attachment = tmp_path / "label.pdf"
        attachment.write_bytes(b"%PDF-1.4")
        kwargs["attachments"] = [EmailDomain.Attachment(path=str(attachment), name="label", ext="pdf")]
    mail.outbox = []
    case.service(language=language, channel_idx=channel.idx).send([RECIPIENT], **kwargs)
    assert len(mail.outbox) == 1
    return mail.outbox[0]


def html_part(message: mail.EmailMessage) -> str:
    alternatives = [content for content, mimetype in getattr(message, "alternatives", []) if mimetype == "text/html"]
    return alternatives[0] if alternatives else message.body


def visible_chunks(html_text: str) -> list[str]:
    """Text a reader sees, one chunk per run between tags; `<style>`, `<title>` and comments dropped."""
    body = re.sub(r"<(style|title)\b.*?</\1>|<!--.*?-->", " ", html_text, flags=re.S | re.I)
    chunks = (" ".join(html.unescape(part).split()) for part in re.split(r"<[^>]+>", body))
    return [chunk for chunk in chunks if chunk]
