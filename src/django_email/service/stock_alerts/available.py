# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Sent once when the variant a person waits for can be bought again."""

from django_email.models.stock_alerts.stock_alerts import AVAILABLE
from django_email.service.stock_alerts.stock_alert_email import StockAlertEmailService
from django_email.template import EmailTemplate


class StockAlertAvailableEmail(StockAlertEmailService):
    EMAIL_NAME = "STOCK_ALERT_AVAILABLE"
    template = EmailTemplate.TemplateList.STOCK_ALERT_AVAILABLE
    kind = AVAILABLE
