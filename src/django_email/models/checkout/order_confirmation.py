# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

from django.db import models
from django.utils.translation import gettext as _


class CheckoutOrderConfirmation(models.Model):
    """Per channel and language wording of the order confirmation; empty fields fall back to gettext."""

    channel = models.ForeignKey("Channel", on_delete=models.CASCADE)
    language = models.ForeignKey(
        "django_regional.Language",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        help_text="Only languages enabled in EMAIL_AVAILABLE_LANGUAGES are honored.",
    )
    subject = models.CharField(
        max_length=256, null=True, blank=True, help_text="<order_number> is replaced with the order number(s)."
    )
    preheader = models.CharField(max_length=256, null=True, blank=True)
    heading = models.CharField(max_length=256, null=True, blank=True)
    intro = models.TextField(null=True, blank=True)
    split_note = models.TextField(null=True, blank=True, help_text="Shown when the purchase has more than one part.")
    transfer_heading = models.CharField(max_length=256, null=True, blank=True)
    transfer_note = models.TextField(null=True, blank=True)
    cod_note = models.TextField(null=True, blank=True)
    paid_note = models.TextField(null=True, blank=True)
    help = models.TextField(null=True, blank=True)

    def variables_as_dict(self) -> dict:
        return {
            "subject": self.subject or _("Order <order_number> — confirmation"),
            "preheader": self.preheader or _("We have received your order."),
            "heading": self.heading or _("Thank you for your order"),
            "intro": self.intro or _("We have received your order and will let you know when it is on its way."),
            "split_note": self.split_note
            or _("Your purchase has been split into several orders. Each of them is shipped separately."),
            "transfer_heading": self.transfer_heading or _("Bank transfer details"),
            "transfer_note": self.transfer_note or _("We will ship your order once the payment is credited."),
            "cod_note": self.cod_note or _("You will pay on delivery:"),
            "paid_note": self.paid_note or _("Your payment has been received."),
            "help": self.help or _("If you have any questions about your order, please contact us."),
        }

    def __str__(self) -> str:
        lang = self.language.iso2 if self.language else "—"
        return f"{self.channel.idx} - {lang}"

    class Meta:
        app_label = "django_email"
        ordering = ["channel", "language"]
        verbose_name = "[Checkout] Order Confirmation Email"
        verbose_name_plural = "[Checkout] Order Confirmation Emails"
