# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

from pydantic import BaseModel, Field, field_validator

from django_email.schemas.validators import WysiwygStr
from django_email.settings import EMAIL_AVAILABLE_LANGUAGES, EMAIL_DEFAULT_LANGUAGE


class AccountsNewAccountUpdateRequest(BaseModel):
    subject: str | None = Field(None, description="Email subject line")
    welcome: str | None = Field(None, description="Welcome message")
    announce: str | None = Field(None, description="Announcement text")
    confirm_button: str | None = Field(None, description="Confirmation button label")
    thank_you: str | None = Field(None, description="Thank you message")
    help: str | None = Field(None, description="Help/support text")


class AccountsResetPasswordUpdateRequest(BaseModel):
    subject: str | None = Field(None, description="Email subject line")
    welcome: str | None = Field(None, description="Welcome message")
    reset_button: str | None = Field(None, description="Reset button label")
    help: str | None = Field(None, description="Help/support text")


class CheckoutVirtualProductUpdateRequest(BaseModel):
    subject: str | None = Field(None, description="Email subject")
    welcome: str | None = Field(None, description="Welcome message")
    order: str | None = Field(None, description="Order info text")
    products: str | None = Field(None, description="Products section header")
    key_name: str | None = Field(None, description="Product key label")
    additional_key_name: str | None = Field(None, description="Additional key label")
    instructions: str | None = Field(None, description="Instructions section header")
    help: str | None = Field(None, description="Help/support text")


class LoyaltyCouponConfirmationUpdateRequest(BaseModel):
    subject: str | None = Field(None, description="Email subject line")
    welcome: str | None = Field(None, description="Welcome message")
    thank_you: str | None = Field(None, description="Thank you message")
    coupon_copy: str | None = Field(None, description="Coupon description text")
    coupon_button: str | None = Field(None, description="Coupon button label")
    help: str | None = Field(None, description="Help/support text")


class ReturnsReturnConfirmationUpdateRequest(BaseModel):
    subject: str | None = Field(None, description="Email subject line")
    welcome: str | None = Field(None, description="Welcome message")
    return_copy: str | None = Field(None, description="Return info text")
    comment_copy: str | None = Field(None, description="Comment section text")
    print_copy: str | None = Field(None, description="Print instructions text")
    help: str | None = Field(None, description="Help/support text")


class AllegroVirtualProductUpdateRequest(BaseModel):
    subject: str | None = Field(None, description="Email subject")
    welcome: str | None = Field(None, description="Welcome message")
    order: str | None = Field(None, description="Order info text")
    products: str | None = Field(None, description="Products section header")
    key_name: str | None = Field(None, description="Product key label")
    additional_key_name: str | None = Field(None, description="Additional key label")
    instructions: str | None = Field(None, description="Instructions section header")
    help: str | None = Field(None, description="Help/support text")


class AgreementsNewsletterSignupUpdateRequest(BaseModel):
    subject: str | None = Field(None, description="Email subject line")
    welcome: str | None = Field(None, description="Welcome message")
    confirm_copy: str | None = Field(None, description="Confirmation description text")
    confirm_button: str | None = Field(None, description="Confirmation button label")
    help: str | None = Field(None, description="Help/support text")


# Field length caps:
# - subject + table labels: 256 chars (matches CharField max_length on subject column)
# - intro/closing/header_title/greeting_template: 4096 chars (~600 words; long enough for paragraph copy)
_LABEL_MAX = 256
_COPY_MAX = 4096


class ContactFormsBookingConfirmationUpdateRequest(BaseModel):
    subject: str | None = Field(None, description="Email subject line", max_length=_LABEL_MAX)
    header_title: str | None = Field(None, description="H2 heading at the top of the email", max_length=_COPY_MAX)
    greeting_template: str | None = Field(
        None, description="Greeting line. Use |booker_name| placeholder for booker's name", max_length=_COPY_MAX
    )
    intro_copy: WysiwygStr = Field(None, description="Paragraph rendered above the booking facts", max_length=_COPY_MAX)
    label_datetime: str | None = Field(None, description="Table label for the date & time row", max_length=_LABEL_MAX)
    label_email: str | None = Field(None, description="Table label for the email row", max_length=_LABEL_MAX)
    label_phone: str | None = Field(None, description="Table label for the phone row", max_length=_LABEL_MAX)
    label_company: str | None = Field(None, description="Table label for the company row", max_length=_LABEL_MAX)
    label_message: str | None = Field(None, description="Table label for the message row", max_length=_LABEL_MAX)
    label_video: str | None = Field(
        None, description="Inline label before the video meeting link", max_length=_LABEL_MAX
    )
    closing_copy: WysiwygStr = Field(None, description="Paragraph rendered after the meet link", max_length=_COPY_MAX)


class ContactFormsBookingAdminNotificationUpdateRequest(BaseModel):
    subject: str | None = Field(None, description="Email subject line", max_length=_LABEL_MAX)
    header_title: str | None = Field(None, description="H2 heading", max_length=_COPY_MAX)
    intro_copy: WysiwygStr = Field(None, description="Paragraph rendered above the booking facts", max_length=_COPY_MAX)
    label_datetime: str | None = Field(None, description="Table label for the date & time row", max_length=_LABEL_MAX)
    label_name: str | None = Field(None, description="Table label for the name row", max_length=_LABEL_MAX)
    label_email: str | None = Field(None, description="Table label for the email row", max_length=_LABEL_MAX)
    label_phone: str | None = Field(None, description="Table label for the phone row", max_length=_LABEL_MAX)
    label_company: str | None = Field(None, description="Table label for the company row", max_length=_LABEL_MAX)
    label_message: str | None = Field(None, description="Table label for the message row", max_length=_LABEL_MAX)
    label_video: str | None = Field(
        None, description="Inline label before the video meeting link", max_length=_LABEL_MAX
    )
    closing_copy: WysiwygStr = Field(None, description="Paragraph rendered after the meet link", max_length=_COPY_MAX)


class ContactFormsSubmissionUpdateRequest(BaseModel):
    subject: str | None = Field(None, description="Email subject line", max_length=_LABEL_MAX)
    header_title: str | None = Field(None, description="H2 heading", max_length=_COPY_MAX)
    intro_copy: WysiwygStr = Field(
        None, description="Paragraph rendered above the submission facts", max_length=_COPY_MAX
    )
    label_email: str | None = Field(None, description="Table label for the email row", max_length=_LABEL_MAX)
    label_type: str | None = Field(None, description="Table label for the type row", max_length=_LABEL_MAX)
    label_form: str | None = Field(None, description="Table label for the form row", max_length=_LABEL_MAX)
    label_code: str | None = Field(None, description="Table label for the code row", max_length=_LABEL_MAX)
    label_body: str | None = Field(None, description="Table label for the body row", max_length=_LABEL_MAX)
    closing_copy: WysiwygStr = Field(None, description="Paragraph rendered after the body", max_length=_COPY_MAX)


class CheckoutOrderConfirmationUpdateRequest(BaseModel):
    subject: str | None = Field(None, description="Email subject; <order_number> is replaced", max_length=256)
    preheader: str | None = Field(None, description="Inbox preview text", max_length=256)
    heading: str | None = Field(None, description="H1 heading", max_length=256)
    intro: str | None = Field(None, description="Paragraph under the heading")
    split_note: str | None = Field(None, description="Shown when the purchase has more than one part")
    transfer_heading: str | None = Field(None, description="Heading of the bank transfer box", max_length=256)
    transfer_note: str | None = Field(None, description="Note under the bank transfer details")
    cod_note: str | None = Field(None, description="Cash on delivery note, followed by the amount due")
    paid_note: str | None = Field(None, description="Shown when the order is paid")
    help: str | None = Field(None, description="Help/support text")


class StockAlertsSignupUpdateRequest(BaseModel):
    signup_subject: str | None = Field(None, description="Email subject; <product_name> is replaced", max_length=256)
    signup_heading: str | None = Field(None, description="H1 heading", max_length=256)
    signup_text: str | None = Field(None, description="Paragraph under the heading", max_length=_COPY_MAX)
    button_label: str | None = Field(None, description="Label of the product button (both emails)", max_length=256)
    cancel_label: str | None = Field(None, description="Label of the cancel link (both emails)", max_length=256)


class StockAlertsAvailableUpdateRequest(BaseModel):
    available_subject: str | None = Field(None, description="Email subject; <product_name> is replaced", max_length=256)
    available_heading: str | None = Field(None, description="H1 heading", max_length=256)
    available_text: str | None = Field(None, description="Paragraph under the heading", max_length=_COPY_MAX)
    limited_note: str | None = Field(None, description="Note under the product button", max_length=_COPY_MAX)
    button_label: str | None = Field(None, description="Label of the product button (both emails)", max_length=256)
    cancel_label: str | None = Field(None, description="Label of the cancel link (both emails)", max_length=256)


class CheckoutOrderCanceledUpdateRequest(BaseModel):
    subject: str | None = Field(None, description="Email subject; <order_number> is replaced", max_length=256)
    preheader: str | None = Field(None, description="Inbox preview text", max_length=256)
    heading: str | None = Field(None, description="H1 heading", max_length=256)
    intro: str | None = Field(None, description="Paragraph under the heading")
    refund_note: str | None = Field(None, description="Shown only when the order was paid")
    help: str | None = Field(None, description="Help/support text")


class TemplatePreviewQuery(BaseModel):
    language: str = Field(EMAIL_DEFAULT_LANGUAGE, description="Language iso2, one of EMAIL_AVAILABLE_LANGUAGES")
    variant: str = Field(description="Sample variant of the email type", min_length=1, max_length=32)

    @field_validator("language")
    @classmethod
    def _available_language(cls, value: str) -> str:
        if value not in EMAIL_AVAILABLE_LANGUAGES:
            raise ValueError(f"Language must be one of: {', '.join(EMAIL_AVAILABLE_LANGUAGES)}")
        return value
