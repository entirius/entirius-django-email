# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Literal


@dataclass
class DTO:
    def asdict(self) -> dict:
        return asdict(self)


# Order emails: plain values only, money preformatted ("129.00"); the template appends the currency.


@dataclass(frozen=True)
class OrderItemRow:
    name: str
    variant_line: str | None
    sku: str
    quantity: str
    unit_price: str
    total_price: str
    is_gift: bool = False
    sub_items: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class OrderPart:
    order_number: str
    items: list[OrderItemRow]


@dataclass(frozen=True)
class LabelAmount:
    label: str
    amount: str


@dataclass(frozen=True)
class PickupPoint:
    name: str
    address_lines: list[str]


@dataclass(frozen=True)
class DeliveryBlock:
    method_name: str
    price: str
    pickup_point: PickupPoint | None = None
    address_lines: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class PaymentBlock:
    method_name: str
    kind: Literal["transfer", "cod", "online", "other"]
    is_paid: bool
    instructions_html: str | None = None
    amount_due: str | None = None
    fee: str | None = None


@dataclass(frozen=True)
class TotalsBlock:
    items: str
    delivery: str
    total: str
    payment_fee: str | None = None
    discount: str | None = None
    voucher: str | None = None
    tax: str | None = None


@dataclass(frozen=True)
class OrderConfirmationData:
    """One confirmation per purchase: one part for a plain order, one per order of a split purchase."""

    placed_at: datetime
    currency: str
    customer_name: str
    parts: list[OrderPart]
    delivery: DeliveryBlock
    payment: PaymentBlock
    totals: TotalsBlock
    discounts: list[LabelAmount] = field(default_factory=list)
    billing_lines: list[str] = field(default_factory=list)
    comment: str | None = None

    @property
    def order_numbers(self) -> str:
        return ", ".join(part.order_number for part in self.parts)

    @property
    def is_split(self) -> bool:
        return len(self.parts) > 1


@dataclass(frozen=True)
class OrderCanceledData:
    order_number: str
    placed_at: datetime
    currency: str
    customer_name: str
    items: list[OrderItemRow]
    total: str
    was_paid: bool


@dataclass(frozen=True)
class StockAlertData:
    """One back-in-stock email; `price` preformatted ("129.00"), `None` fields leave their row out."""

    product_name: str
    variant_line: str | None
    image_url: str | None
    price: str | None
    currency: str | None
    product_url: str
    cancel_url: str
