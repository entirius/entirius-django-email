# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

from datetime import UTC, datetime
from decimal import Decimal

from django.core.management.base import BaseCommand

from django_email.service.accounts.new_account import NewAccountEmail
from django_email.service.accounts.reset_password import ResetPasswordEmail
from django_email.service.agreements.newsletter_signup import NewsletterSignupEmail
from django_email.service.allegro.virtual_product import VirtualProductEmail as AllegroVirtualProductEmail
from django_email.service.checkout.invoice import InvoiceEmail
from django_email.service.checkout.order_canceled import OrderCanceledEmail
from django_email.service.checkout.order_confirmation import OrderConfirmationEmail
from django_email.service.checkout.virtual_product import VirtualProductEmail
from django_email.service.checkout.voucher_issued_by_admin import VoucherIssuedByAdminEmailService
from django_email.service.checkout.voucher_issued_on_purchase import VoucherIssuedOnPurchaseEmailService
from django_email.service.checkout.voucher_resend import VoucherResendEmailService
from django_email.service.contact_forms.booking_admin_notification import BookingAdminNotificationEmail
from django_email.service.contact_forms.booking_confirmation import BookingConfirmationEmail
from django_email.service.contact_forms.contact_form_client_copy import ContactFormClientCopyEmail
from django_email.service.contact_forms.contact_form_submission import ContactFormSubmissionEmail
from django_email.service.loyalty.coupon_confirmation import CouponConfirmationEmail
from django_email.service.returns.return_confirmation import ReturnConfirmationEmail
from django_email.service.stock_alerts.available import StockAlertAvailableEmail
from django_email.service.stock_alerts.signup import StockAlertSignupEmail
from django_email.services import samples

VOUCHER = {
    "code": "TEST-VOUCHER-1",
    "pin": "1234",
    "expires_at": datetime(2030, 12, 31, 23, 59, tzinfo=UTC),
    "balance": Decimal("100.00"),
    "currency": "PLN",
    "voucher_id": 1,
}
BOOKING = {
    "booker_name": "Test Testowy",
    "booker_email": "test@example.com",
    "booker_phone": "+48 600 000 000",
    "booker_company": "Test",
    "booker_message": "TEST",
    "meet_link": "https://example.com/meet",
    "meeting_start": datetime(2030, 1, 15, 10, 0, tzinfo=UTC),
    "meeting_end": datetime(2030, 1, 15, 10, 30, tzinfo=UTC),
    "timezone": "UTC",
}
SUBMISSION = {
    "form_id": "1",
    "form_email": "test@example.com",
    "form_type": "contact",
    "form_slug": "contact",
    "form_body_rows": [{"label": "Message", "value": "TEST"}],
}
# Types sent with fixed sample arguments: (service, send keyword arguments).
SAMPLE_SENDS = {
    "invoice": (
        InvoiceEmail,
        {"username": "test", "order_id": "100000000000", "invoice_pdf": b"%PDF-1.4", "invoice_filename": "test.pdf"},
    ),
    "voucher_issued_by_admin": (VoucherIssuedByAdminEmailService, {**VOUCHER, "issue_reason": "TEST"}),
    "voucher_issued_on_purchase": (VoucherIssuedOnPurchaseEmailService, VOUCHER),
    "voucher_resend": (VoucherResendEmailService, VOUCHER),
    "booking_confirmation": (BookingConfirmationEmail, {"booking_context": BOOKING}),
    "booking_admin_notification": (BookingAdminNotificationEmail, {"booking_context": BOOKING}),
    "contact_form_client_copy": (ContactFormClientCopyEmail, {"submission_context": SUBMISSION}),
    "contact_form_submission": (ContactFormSubmissionEmail, {"submission_context": SUBMISSION}),
}


class Command(BaseCommand):
    def add_arguments(self, parser):
        parser.add_argument("channel_idx", type=str, help="channel")
        parser.add_argument("to", type=str, help="email address to send the test email")
        parser.add_argument(
            "type",
            type=str,
            help="new_account, reset_password, coupon_confirmation, return_confirmation, virtual_product, allegro_virtual_product, newsletter_signup, order_confirmation, order_canceled, stock_alert_signup, stock_alert_available, "
            + ", ".join(SAMPLE_SENDS),
        )
        parser.add_argument("--lang", type=str, help="email language in iso2", default="pl")

    def handle(self, *args, **options):
        channel_idx = options["channel_idx"]
        to = options["to"]
        email_type = options["type"]
        lang = options["lang"]

        if email_type in SAMPLE_SENDS:
            service, kwargs = SAMPLE_SENDS[email_type]
            service(language=lang, channel_idx=channel_idx).send([to], **kwargs)
            self.stdout.write(self.style.SUCCESS("DONE"))
            return

        match email_type:
            case "new_account":
                test = NewAccountEmail(language=lang, channel_idx=channel_idx)
                test.send(email=[to], username="test", confirmation_link="https://example.com")
            case "reset_password":
                test = ResetPasswordEmail(language=lang, channel_idx=channel_idx)
                test.send(email=[to], confirmation_link="https://example.com")
            case "coupon_confirmation":
                test = CouponConfirmationEmail(language=lang, channel_idx=channel_idx)
                test.send(
                    email=[to], username="test", confirmation_link="https://example.com", loyalty_coupon="TEST123"
                )
            case "return_confirmation":
                test = ReturnConfirmationEmail(language=lang, channel_idx=channel_idx)
                test.send(
                    email=[to],
                    first_name="Test",
                    last_name="Testowy",
                    customer_name="test",
                    customer_username="test",
                    customer_email="test@example.com",
                    return_id="123456789",
                    order_id="ABC123",
                    order_pretty_id="100000000000",
                    shop_shipping_address="Testowa 123 12-123 Testowo",
                    comment="TEST",
                )
            case "virtual_product":
                test = VirtualProductEmail(language=lang, channel_idx=channel_idx)
                products = [
                    VirtualProductEmail.Product(name="Call of Duty", key="1234-5678-9012"),
                    VirtualProductEmail.Product(name="Battlefield", key="9876-5432-1098", additional_key="12345/6789"),
                ]
                instructions = [
                    VirtualProductEmail.Instruction(
                        name="Blizzard Battle.net Digital Code 20 EUR",
                        content="INSTRUKCJA UŻYCIA<br />1. Wejdź na blizzard.com/code.<br />2. Zaloguj się lub stwórz BEZPŁATNE konto Blizzard.<br />3. Wprowadź kod.<br />4. Saldo twojego konta Blizzard jest teraz doładowane środkami, które możesz przeznaczyć na wybrane tytuły Blizzarda.",
                    ),
                    VirtualProductEmail.Instruction(
                        name="Klucz steam",
                        content="Instrukcja rejestracji klucza i aktywacji produktu w serwisie Steam:<br /><br />Zarejestruj i zainstaluj aplikację Steam, którą można pobrać pod adresem http://store.steampowered.com/ (górny prawy róg strony).<br /><br />Wykonaj poniższe czynności, by aktywować nowo zakupiony produkt w Steam:<br /><br />1. Uruchom Steam i zaloguj się na swoje konto Steam.<br /><br />2. Kliknij na menu Gry w górnym pasku (Games).<br /><br />3. Wybierz opcję aktywacji produktu w Steam (Activate a Product on Steam).<br /><br />4. Postępuj zgodnie z instrukcjami na ekranie, by zakończyć proces aktywacji.<br /><br /><br />W artykule dotyczącym kluczy CD znajduje się lista gier, które można aktywować w Steam.",
                    ),
                ]
                test.send(
                    email=[to], username="test", order_id="100000000000", products=products, instructions=instructions
                )
            case "allegro_virtual_product":
                test = AllegroVirtualProductEmail(language=lang, channel_idx=channel_idx)
                products = [
                    VirtualProductEmail.Product(name="Call of Duty", key="1234-5678-9012"),
                    VirtualProductEmail.Product(name="Battlefield", key="9876-5432-1098", additional_key="12345/6789"),
                ]
                instructions = [
                    VirtualProductEmail.Instruction(
                        name="Blizzard Battle.net Digital Code 20 EUR",
                        content="INSTRUKCJA UŻYCIA<br />1. Wejdź na blizzard.com/code.<br />2. Zaloguj się lub stwórz BEZPŁATNE konto Blizzard.<br />3. Wprowadź kod.<br />4. Saldo twojego konta Blizzard jest teraz doładowane środkami, które możesz przeznaczyć na wybrane tytuły Blizzarda.",
                    ),
                    VirtualProductEmail.Instruction(
                        name="Klucz steam",
                        content="Instrukcja rejestracji klucza i aktywacji produktu w serwisie Steam:<br /><br />Zarejestruj i zainstaluj aplikację Steam, którą można pobrać pod adresem http://store.steampowered.com/ (górny prawy róg strony).<br /><br />Wykonaj poniższe czynności, by aktywować nowo zakupiony produkt w Steam:<br /><br />1. Uruchom Steam i zaloguj się na swoje konto Steam.<br /><br />2. Kliknij na menu Gry w górnym pasku (Games).<br /><br />3. Wybierz opcję aktywacji produktu w Steam (Activate a Product on Steam).<br /><br />4. Postępuj zgodnie z instrukcjami na ekranie, by zakończyć proces aktywacji.<br /><br /><br />W artykule dotyczącym kluczy CD znajduje się lista gier, które można aktywować w Steam.",
                    ),
                ]
                test.send(
                    email=[to], username="test", order_id="100000000000", products=products, instructions=instructions
                )
            case "newsletter_signup":
                test = NewsletterSignupEmail(language=lang, channel_idx=channel_idx)
                test.send(email=[to], confirmation_link="https://example.com", username="test")
            case "order_confirmation":
                OrderConfirmationEmail(language=lang, channel_idx=channel_idx).send(
                    email=[to], data=samples.order_confirmation("transfer")
                )
            case "order_canceled":
                OrderCanceledEmail(language=lang, channel_idx=channel_idx).send(
                    email=[to], data=samples.order_canceled("paid")
                )
            case "stock_alert_signup":
                StockAlertSignupEmail(language=lang, channel_idx=channel_idx).send(
                    email=[to], data=samples.stock_alert()
                )
            case "stock_alert_available":
                StockAlertAvailableEmail(language=lang, channel_idx=channel_idx).send(
                    email=[to], data=samples.stock_alert()
                )
            case _:
                self.stdout.write(self.style.ERROR("Invalid email type"))
                return

        self.stdout.write(self.style.SUCCESS("DONE"))
