# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Shared render/send of the emails built on `base/layout`: subject placeholder, layout variables, one multipart send."""

from django_email.service import EmailService
from django_email.template import EmailTemplate

ORDER_NUMBER_PLACEHOLDER = "<order_number>"
SYSTEM_FONT_STACK = "-apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
GENERIC_FAMILIES = {"serif", "sans-serif", "monospace", "cursive", "fantasy", "system-ui"}


def font_stack(font_family: str | None) -> str:
    """The channel font first, then a system stack; no web font is downloaded.

    A generic family in the channel value would end the stack early, so it is dropped (the system stack ends in one).
    """
    families = [name.strip() for name in (font_family or "").split(",")]
    named = [name for name in families if name and name.lower() not in GENERIC_FAMILIES]
    return ", ".join([*named, SYSTEM_FONT_STACK])


class OrderEmailService(EmailService):
    template: str

    def order_numbers(self, data: object) -> str:
        raise NotImplementedError

    def data_context(self, data: object) -> dict:
        return {}

    def prepare_context(self, *, data: object) -> dict:
        ctx = self.channel.variables_as_dict(self.language)
        ctx.update(self.model.variables_as_dict())
        ctx["subject"] = ctx["subject"].replace(ORDER_NUMBER_PLACEHOLDER, self.order_numbers(data))
        ctx.update(
            data=data, currency=data.currency, language=self.language, font_stack=font_stack(ctx.get("font_family"))
        )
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
