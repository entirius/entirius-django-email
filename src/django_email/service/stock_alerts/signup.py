# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Sent once a person saves a back-in-stock request: what they wait for and how to cancel."""

from django_email.models.stock_alerts.stock_alerts import SIGNUP
from django_email.service.stock_alerts.stock_alert_email import StockAlertEmailService
from django_email.template import EmailTemplate


class StockAlertSignupEmail(StockAlertEmailService):
    EMAIL_NAME = "STOCK_ALERT_SIGNUP"
    template = EmailTemplate.TemplateList.STOCK_ALERT_SIGNUP
    kind = SIGNUP
