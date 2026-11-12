# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Shared render/send of both back-in-stock emails: subject token, layout variables, cancel link in the footer and
in `List-Unsubscribe`."""

from django_email.dto import StockAlertData
from django_email.models import StockAlertsEmail
from django_email.service import EmailService
from django_email.service.checkout.order_email import font_stack
from django_email.template import EmailTemplate

PRODUCT_NAME_PLACEHOLDER = "<product_name>"


class StockAlertEmailService(EmailService):
    model: StockAlertsEmail
    model_class = StockAlertsEmail
    template: str
    kind: str

    def prepare_context(self, *, data: StockAlertData) -> dict:
        ctx = self.channel.variables_as_dict(self.language)
        ctx.update(self.model.variables_as_dict(self.kind))
        ctx["subject"] = ctx["subject"].replace(PRODUCT_NAME_PLACEHOLDER, data.product_name)
        ctx.update(data=data, language=self.language, font_stack=font_stack(ctx.get("font_family")))
        # The shared footer renders the cancel link as its unsubscribe link.
        ctx.update(unsubscribe_url=data.cancel_url, footer_unsubscribe_label=ctx["cancel_label"])
        return ctx

    def render(self, data: StockAlertData) -> tuple[str, str, str]:
        """Return (subject, text, html)."""
        ctx = self.prepare_context(data=data)
        text, html = EmailTemplate(template=self.template, context=ctx).render()
        return ctx["subject"], text, html

    def send(self, email: list[str], data: StockAlertData) -> None:
        """No `List-Unsubscribe-Post`: the cancel link opens a page, it is not a one-click POST endpoint."""
        subject, text, html = self.render(data)
        self.domain.send_email(
            subject=subject,
            message=text,
            recipient_list=email,
            html_message=html,
            extra_headers={"List-Unsubscribe": f"<{data.cancel_url}>"},
        )
