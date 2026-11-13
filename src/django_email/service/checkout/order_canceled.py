# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Order cancellation: one email per canceled order; the refund note only for a paid order."""

from django_email.dto import OrderCanceledData
from django_email.models import CheckoutOrderCanceled
from django_email.service.checkout.order_email import OrderEmailService
from django_email.template import EmailTemplate


class OrderCanceledEmail(OrderEmailService):
    EMAIL_NAME = "ORDER_CANCELED"
    model: CheckoutOrderCanceled
    model_class = CheckoutOrderCanceled
    template = EmailTemplate.TemplateList.ORDER_CANCELED

    def order_numbers(self, data: OrderCanceledData) -> str:
        return data.order_number
