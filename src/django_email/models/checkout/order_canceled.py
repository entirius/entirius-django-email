# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

from django.db import models
from django.utils.translation import gettext as _


class CheckoutOrderCanceled(models.Model):
    """Per channel and language wording of the order cancellation; empty fields fall back to gettext."""

    channel = models.ForeignKey("Channel", on_delete=models.CASCADE)
    language = models.ForeignKey(
        "django_regional.Language",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        help_text="Only languages enabled in EMAIL_AVAILABLE_LANGUAGES are honored.",
    )
    subject = models.CharField(
        max_length=256, null=True, blank=True, help_text="<order_number> is replaced with the order number."
    )
    preheader = models.CharField(max_length=256, null=True, blank=True)
    heading = models.CharField(max_length=256, null=True, blank=True)
    intro = models.TextField(null=True, blank=True)
    refund_note = models.TextField(null=True, blank=True, help_text="Shown only when the order was paid.")
    help = models.TextField(null=True, blank=True)

    def variables_as_dict(self) -> dict:
        return {
            "subject": self.subject or _("Order <order_number> — canceled"),
            "preheader": self.preheader or _("Your order has been canceled."),
            "heading": self.heading or _("Your order has been canceled"),
            "intro": self.intro or _("The order below has been canceled."),
            "refund_note": self.refund_note or _("The payment will be refunded to the account it was paid from."),
            "help": self.help or _("If you have any questions about your order, please contact us."),
        }

    def __str__(self) -> str:
        lang = self.language.iso2 if self.language else "—"
        return f"{self.channel.idx} - {lang}"

    class Meta:
        app_label = "django_email"
        ordering = ["channel", "language"]
        verbose_name = "[Checkout] Order Canceled Email"
        verbose_name_plural = "[Checkout] Order Canceled Emails"
