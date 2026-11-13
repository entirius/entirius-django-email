# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

from django.db import models
from django.utils.translation import gettext as _

SIGNUP = "signup"
AVAILABLE = "available"
# The fields of each email (admin API slug half); the button and cancel labels are shared.
SHARED_FIELDS = ("button_label", "cancel_label")
SIGNUP_FIELDS = ("signup_subject", "signup_heading", "signup_text", *SHARED_FIELDS)
AVAILABLE_FIELDS = ("available_subject", "available_heading", "available_text", "limited_note", *SHARED_FIELDS)


class StockAlertsEmail(models.Model):
    """Per channel and language wording of both back-in-stock emails; empty fields fall back to gettext."""

    channel = models.ForeignKey("Channel", on_delete=models.CASCADE)
    language = models.ForeignKey(
        "django_regional.Language",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        help_text="Only languages enabled in EMAIL_AVAILABLE_LANGUAGES are honored.",
    )
    signup_subject = models.CharField(
        max_length=256, null=True, blank=True, help_text="<product_name> is replaced with the product name."
    )
    signup_heading = models.CharField(max_length=256, null=True, blank=True)
    signup_text = models.TextField(null=True, blank=True)
    available_subject = models.CharField(
        max_length=256, null=True, blank=True, help_text="<product_name> is replaced with the product name."
    )
    available_heading = models.CharField(max_length=256, null=True, blank=True)
    available_text = models.TextField(null=True, blank=True)
    limited_note = models.TextField(null=True, blank=True, help_text="Under the button of the back-in-stock email.")
    button_label = models.CharField(max_length=256, null=True, blank=True)
    cancel_label = models.CharField(max_length=256, null=True, blank=True)

    def variables_as_dict(self, kind: str) -> dict:
        """The wording of one email (`SIGNUP` or `AVAILABLE`) under the keys its template reads."""
        shared = {
            "button_label": self.button_label or _("View the product"),
            "cancel_label": self.cancel_label or _("Cancel this alert"),
        }
        if kind == SIGNUP:
            return {
                "subject": self.signup_subject or _("We will let you know when <product_name> is back"),
                "heading": self.signup_heading or _("You are on the list"),
                "text": self.signup_text or _("We will send you one email when the product below can be bought again."),
                **shared,
            }
        return {
            "subject": self.available_subject or _("<product_name> is back in stock"),
            "heading": self.available_heading or _("It is back in stock"),
            "text": self.available_text or _("The product you have been waiting for can be bought again."),
            "limited_note": self.limited_note
            or _("Quantities are limited and other people waiting for it have been told too."),
            **shared,
        }

    def __str__(self) -> str:
        lang = self.language.iso2 if self.language else "—"
        return f"{self.channel.idx} - {lang}"

    class Meta:
        app_label = "django_email"
        ordering = ["channel", "language"]
        verbose_name = "[Stock alerts] Back-in-stock Emails"
        verbose_name_plural = "[Stock alerts] Back-in-stock Emails"
