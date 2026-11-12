# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Order confirmation: one email per purchase, every part of a split purchase listed with its own number."""

import html
import re

import nh3
from django.utils.html import strip_tags
from django.utils.translation import gettext as _

from django_email.dto import OrderConfirmationData
from django_email.models import CheckoutOrderConfirmation
from django_email.service.checkout.order_email import OrderEmailService
from django_email.template import EmailTemplate

INSTRUCTIONS_TAGS = {"p", "br", "strong", "b", "em", "ul", "ol", "li", "a"}
INSTRUCTIONS_ATTRIBUTES = {"a": {"href"}}
INSTRUCTIONS_URL_SCHEMES = {"http", "https", "mailto"}


def sanitize_instructions(raw_html: str | None) -> str:
    """Payment instructions come from the payment method config; only a small formatting allowlist survives."""
    if not raw_html:
        return ""
    return nh3.clean(
        raw_html, tags=INSTRUCTIONS_TAGS, attributes=INSTRUCTIONS_ATTRIBUTES, url_schemes=INSTRUCTIONS_URL_SCHEMES
    )


def instructions_text(sanitized_html: str) -> str:
    """Plain-text form of the sanitised instructions: block ends become line breaks, entities are decoded."""
    with_breaks = re.sub(r"<br\s*/?>|</p>|</li>", "\n", sanitized_html)
    lines = (line.strip() for line in html.unescape(strip_tags(with_breaks)).splitlines())
    return "\n".join(line for line in lines if line)


class OrderConfirmationEmail(OrderEmailService):
    EMAIL_NAME = "ORDER_CONFIRMATION"
    model: CheckoutOrderConfirmation
    model_class = CheckoutOrderConfirmation
    template = EmailTemplate.TemplateList.ORDER_CONFIRMATION

    def order_numbers(self, data: OrderConfirmationData) -> str:
        return data.order_numbers

    def data_context(self, data: OrderConfirmationData) -> dict:
        payment = data.payment
        instructions_html = sanitize_instructions(payment.instructions_html)
        transfer_rows = [(_("Transfer title"), data.order_numbers)]
        if payment.amount_due:
            transfer_rows.insert(0, (_("Amount due"), f"{payment.amount_due} {data.currency}"))
        return {
            "instructions_html": instructions_html,
            "instructions_text": instructions_text(instructions_html),
            "transfer_rows": transfer_rows,
        }
