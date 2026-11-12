# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Synthetic order and back-in-stock data for the admin preview and the `test-email` command."""

from datetime import UTC, datetime

from django_email.dto import (
    DeliveryBlock,
    LabelAmount,
    OrderCanceledData,
    OrderConfirmationData,
    OrderItemRow,
    OrderPart,
    PaymentBlock,
    PickupPoint,
    StockAlertData,
    TotalsBlock,
)

CONFIRMATION_VARIANTS = ("transfer", "cod", "paid", "split")
CANCELED_VARIANTS = ("unpaid", "paid")

_PLACED_AT = datetime(2026, 1, 15, 10, 30, tzinfo=UTC)
_ITEMS = [
    OrderItemRow(
        name="Linen shirt",
        variant_line="Size: M, Colour: blue",
        sku="SAMPLE-SHIRT-M",
        quantity="1",
        unit_price="129.00",
        total_price="129.00",
    ),
    OrderItemRow(
        name="Cotton socks",
        variant_line=None,
        sku="SAMPLE-SOCKS",
        quantity="2",
        unit_price="19.50",
        total_price="39.00",
    ),
]
_PAYMENTS = {
    "transfer": PaymentBlock(
        method_name="Bank transfer",
        kind="transfer",
        is_paid=False,
        instructions_html="<p>Sample Shop, account <strong>00 0000 0000 0000 0000 0000 0000</strong></p>",
        amount_due="163.00",
    ),
    "cod": PaymentBlock(method_name="Cash on delivery", kind="cod", is_paid=False, amount_due="163.00"),
    "paid": PaymentBlock(method_name="Online payment", kind="online", is_paid=True),
}


class UnknownSampleVariant(ValueError):
    pass


def _parts(variant: str) -> list[OrderPart]:
    if variant == "split":
        return [OrderPart("SAMPLE-1001", _ITEMS[:1]), OrderPart("SAMPLE-1002", _ITEMS[1:])]
    return [OrderPart("SAMPLE-1001", _ITEMS)]


def order_confirmation(variant: str) -> OrderConfirmationData:
    if variant not in CONFIRMATION_VARIANTS:
        raise UnknownSampleVariant(variant)
    return OrderConfirmationData(
        placed_at=_PLACED_AT,
        currency="PLN",
        customer_name="Alex Sample",
        parts=_parts(variant),
        discounts=[LabelAmount(label="Welcome discount", amount="-10.00")],
        delivery=DeliveryBlock(
            method_name="Parcel locker",
            price="5.00",
            pickup_point=PickupPoint(
                name="SAMPLE01 Parcel locker", address_lines=["1 Sample Street", "00-001 Sample City"]
            ),
        ),
        payment=_PAYMENTS.get(variant, _PAYMENTS["paid"]),
        totals=TotalsBlock(items="168.00", delivery="5.00", discount="-10.00", total="163.00", tax="30.48"),
        billing_lines=["Alex Sample", "1 Sample Street", "00-001 Sample City"],
        comment="Please ring the bell.",
    )


def order_canceled(variant: str) -> OrderCanceledData:
    if variant not in CANCELED_VARIANTS:
        raise UnknownSampleVariant(variant)
    return OrderCanceledData(
        order_number="SAMPLE-1001",
        placed_at=_PLACED_AT,
        currency="PLN",
        customer_name="Alex Sample",
        items=_ITEMS,
        total="173.00",
        was_paid=variant == "paid",
    )


def stock_alert() -> StockAlertData:
    return StockAlertData(
        product_name="Linen shirt",
        variant_line="Size: M",
        image_url="https://example.com/media/sample-shirt.jpg",
        price="129.00",
        currency="PLN",
        product_url="https://example.com/pl/product/linen-shirt?variant=SAMPLE-SHIRT-M",
        cancel_url="https://example.com/pl/stock-alert/cancel?token=sample",
    )
