# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Shared render/send of the emails built on `base/layout`: subject placeholder, layout variables, one multipart send."""

from django_email.service import EmailService
from django_email.template import EmailTemplate

ORDER_NUMBER_PLACEHOLDER = "<order_number>"


class OrderEmailService(EmailService):
    template: str

    def order_numbers(self, data: object) -> str:
        raise NotImplementedError

    def data_context(self, data: object) -> dict:
        return {}

    def prepare_context(self, *, data: object) -> dict:
        ctx = self.channel_context()
        ctx.update(self.model.variables_as_dict())
        ctx["subject"] = ctx["subject"].replace(ORDER_NUMBER_PLACEHOLDER, self.order_numbers(data))
        ctx.update(data=data, currency=data.currency)
        ctx.update(self.data_context(data))
        return ctx

    def render(self, data: object) -> tuple[str, str, str]:
        """Return (subject, text, html); used by `send` and by the admin preview."""
        ctx = self.prepare_context(data=data)
        text, html = EmailTemplate(template=self.template, context=ctx).render()
        return ctx["subject"], text, html

    def send(self, email: list[str], data: object) -> None:
        subject, text, html = self.render(data)
        self.domain.send_email(subject=subject, message=text, recipient_list=email, html_message=html)
