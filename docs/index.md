---
title: "Email"
description: "Transactional email templating and delivery for accounts, checkout, and returns."
sidebar:
  label: "Overview"
  collapsed: true
---

`django-email` handles transactional email for the Volkanos platform. Other modules call its services to send templated, channel-branded, multilingual emails. Operators manage template content via the CMS Email panel or the v2 admin API.

## Key Concepts

- **Channel** — branding configuration (colors, fonts, logo, sender identity). Each channel can have its own SMTP server and per-language sender name/address.
- **LangChannelConfig** — per-language overrides for a channel (shop name, logo URL, footer text).
- **Email Templates** — model-based email content. Each email type has a dedicated model with subject and body fields, linked to a channel and language.
- **EmailService** — abstract base class. Concrete services handle language activation, sender resolution (channel → per-language override → `DEFAULT_FROM_EMAIL`), context preparation, and delivery via `EmailDomain`.
- **EmailDomain** — handles SMTP dispatch. Selects the channel-specific SMTP connection if configured, falls back to the global backend.

## Email Types

| Email Type | Model | Service | Called By |
|---|---|---|---|
| New Account | `AccountsNewAccount` | `NewAccountEmail` | django-accounts |
| Password Reset | `AccountsResetPassword` | `ResetPasswordEmail` | django-accounts |
| Virtual Product | `CheckoutVirtualProduct` | `VirtualProductEmail` | django-checkout |
| Coupon Confirmation | `LoyaltyCouponConfirmation` | `CouponConfirmationEmail` | django-loyalty |
| Return Confirmation | `ReturnsReturnConfirmation` | `ReturnConfirmationEmail` | django-returns |
| Allegro Virtual Product | `AllegroVirtualProduct` | `AllegroVirtualProductEmail` | django-allegro |
| Newsletter Signup | `AgreementsNewsletterSignup` | `NewsletterSignupEmail` | django-agreements |
| Booking Confirmation | `ContactFormsBookingConfirmation` | `BookingConfirmationEmail` | django-contact-forms |
| Booking Admin Notification | `ContactFormsBookingAdminNotification` | `BookingAdminNotificationEmail` | django-contact-forms |
| Contact Form Submission | `ContactFormsSubmission` | `ContactFormSubmissionEmail` | django-contact-forms |
| Order Confirmation | `CheckoutOrderConfirmation` | `OrderConfirmationEmail` | django-checkout |
| Order Canceled | `CheckoutOrderCanceled` | `OrderCanceledEmail` | django-checkout |
| Back-in-stock Request | `StockAlertsEmail` | `StockAlertSignupEmail` | django-stock-alerts |
| Back-in-stock Alert | `StockAlertsEmail` | `StockAlertAvailableEmail` | django-stock-alerts |

## Order Emails

`OrderConfirmationEmail` (`EMAIL_NAME = "ORDER_CONFIRMATION"`) and `OrderCanceledEmail` (`"ORDER_CANCELED"`) take plain
data objects from `django_email.dto` — frozen dataclasses, no ORM, so the email module never imports checkout:

| Object | Fields |
|---|---|
| `OrderConfirmationData` | `placed_at`, `currency`, `customer_name`, `parts` (`OrderPart`: `order_number`, `items`), `discounts` (`LabelAmount`), `delivery` (`DeliveryBlock`: method, price, `pickup_point` or `address_lines`), `payment` (`PaymentBlock`: `kind` `transfer` / `cod` / `online` / `other`, `is_paid`, `instructions_html`, `amount_due`, `fee`), `totals` (`TotalsBlock`), `billing_lines`, `comment` |
| `OrderCanceledData` | `order_number`, `placed_at`, `currency`, `customer_name`, `items`, `total`, `was_paid` |
| `OrderItemRow` | `name`, `variant_line`, `sku`, `quantity`, `unit_price`, `total_price`, `is_gift`, `sub_items` |

Money arrives preformatted (`"129.00"`); the templates append the currency. A plain order has one part; a split
purchase has one part per order and gets one confirmation listing each part under its own number, with one set of
totals (`OrderConfirmationData.order_numbers` joins the numbers for the subject and the transfer title).
`instructions_html` is sanitised with `nh3` (`p`, `br`, `strong`, `b`, `em`, `ul`, `ol`, `li`, `a[href]` with
`http` / `https` / `mailto`); every other value is escaped.

```python
from django_email.service.checkout.order_confirmation import OrderConfirmationEmail

service = OrderConfirmationEmail(language="pl", channel_idx="default-europe")
subject, text, html = service.render(data)  # what send() delivers, also used by the admin preview
service.send(email=["client@example.com"], data=data)
```

The wording (`subject` with `<order_number>`, `preheader`, `heading`, `intro`, `split_note`, `transfer_heading`,
`transfer_note`, `cod_note`, `paid_note`, `help`; for the cancellation `refund_note` instead of the payment notes) is
editable per channel and language; an empty field falls back to the translated default. Both types are built on the
shared layout (`base/layout.html`, see [Template Theming](./template-theming/)) and are sent as one multipart message
(text + HTML); BCC follows `Channel.bcc_email_types`.

Every other email type is built on the same layout and sent the same way: one multipart message with a text part and
the HTML, attachments (invoice PDF, return documents, contact-form files) on the same message.

## Back-in-stock Emails

`StockAlertSignupEmail` (`EMAIL_NAME = "STOCK_ALERT_SIGNUP"`) confirms a saved request; `StockAlertAvailableEmail`
(`"STOCK_ALERT_AVAILABLE"`) tells the person the variant can be bought again. Both take
`django_email.dto.StockAlertData` (`product_name`, `variant_line`, `image_url`, `price`, `currency`, `product_url`,
`cancel_url`; `None` leaves the picture, variant or price row out) and expose `render(data)` and `send(email, data)`.

The product card puts the picture (240 px) on its own row above the name, so it stays large on a phone; the button
links `product_url`. The cancel link is rendered by the shared footer as its unsubscribe link (label `cancel_label`)
and sent as `List-Unsubscribe: <cancel_url>`; there is no `List-Unsubscribe-Post`, because the cancel link opens a
page, not a one-click POST endpoint. Pictures must be absolute: `urls_helper.absolute_media_url(path)` joins a
relative media path with `EMAIL_MEDIA_BASE_URL` and returns `None` when that is unset.

The wording of both lives in one row, `StockAlertsEmail` (`signup_subject` / `available_subject` with
`<product_name>`, `*_heading`, `*_text`, `limited_note`, `button_label`, `cancel_label`); an empty field falls back to
the translated default.

## Language Resolution

All `EmailService` subclasses share the same language-resolution contract — documented once in `django_email.language.resolve_email_language(requested_iso2, channel)`:

1. Explicit `requested_iso2` wins when truthy (schema-validated caller input)
2. Falls back to `channel.default_language.iso2`
3. Falls back to `EMAIL_DEFAULT_LANGUAGE` inside `EmailService._activate_language` (silent — never a 4xx)

Callers in django-contact-forms and django-agreements import this helper rather than reimplementing the chain. The contact-forms multilang pattern (booker language vs admin channel-default) is covered in the contact-forms module docs.

## Sender Resolution

`EmailService` resolves the `from_email` in this order:

1. Per-language `from_email` from `Channel.from_t9n[lang]`
2. Channel-level `Channel.from_email` / `Channel.from_name`
3. `DEFAULT_FROM_EMAIL` setting

## Reply-To

Replies go to the sender unless the channel names another address, e.g. mail from `noreply@` with replies to `shop@`.
`EmailService` sets the `Reply-To` header of every email of the channel in this order:

1. `Channel.from_t9n[lang]["reply_to_email"]`
2. `Channel.reply_to_email`
3. Neither set: no `Reply-To` header

The two parts are independent: a language that overrides only `from_email` keeps the channel's `reply_to_email`. A
`Reply-To` in the `extra_headers` of `EmailDomain.send_email` wins over both. Code that uses `EmailDomain` directly
calls `set_reply_to()` itself.

The footer's default sentence asking the recipient not to reply (`FooterAutomaticCopy`) is left out when the channel has
a Reply-To address; a `footer_automatic_copy` set in the language config always shows. A brand override of
`base/footer.html` decides for itself: the template variable is `reply_to_email`.

## Contact Form Submission

- **Subject token.** `<contact_form_id>` in the `ContactFormsSubmission.subject` is replaced with the submission id
  (`form_id` in the context django-contact-forms sends). The shipped default subject is
  `New contact form submission #<contact_form_id>`, so every notification starts its own mail thread. A subject
  without the token is sent as is. Without a `form_id` the token is dropped together with a `#` in front of it.
  Only the admin notification reads the token; the client copy sends its subject unchanged.
- **Body rows.** When the context carries `form_body_rows` (objects with `label` and `value`), the submission and
  client-copy templates render one labelled paragraph per field (`linebreaksbr`); otherwise they fall back to the single
  `form_body` block.

## Admin API (v2)

The v2 admin API exposes read and update operations for email channels, language configs, and templates. Create and delete are Django admin only.

- **Base URL:** `/api/email/v2/admin/<shop_idx>/`
- **Auth:** JWT + IsAdminUser
- **Full reference:** [Admin API](./admin-api/)

## Template Theming

Per-client template overrides live in `__email_brand.{client}/` inside the service repo. Django's template resolution picks up overrides automatically — no settings change needed if the directory is in `TEMPLATES[0]['DIRS']`.

See [Template Theming](./template-theming/) for client setup instructions.

## Pre-rendered Bodies

`EmailService.send_prerendered(email, *, subject, html_message, message)` sends a body the caller has already rendered,
wrapped in `base/prerendered_body.html` (the shared header, footer and channel variables). The HTML is inserted with
`|safe`: the caller must sanitise anything user-supplied in it. `message` is the text/plain part.

## CMS Panel

The CMS Email panel lets operators edit template text content, sender branding, and language configs without developer access. See [CMS Panel](./cms-panel/) for panel navigation and usage.

## Related Modules

- **[Accounts](/volkanos/modules/accounts/)** — calls `NewAccountEmail` and `ResetPasswordEmail`
- **[Agreements](/volkanos/modules/agreements/)** — calls `NewsletterSignupEmail`
- **[Contact Forms](/volkanos/modules/contact-forms/)** — uses shared email header/footer with optional `EmailDomain`
- **[Database Diagrams](./erd/)** — auto-generated ER diagrams for all Email models
