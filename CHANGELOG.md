# Changelog

## 4.5.1 — 2026-12-22

### Fixed

- Booking emails (to the booker and to the staff) show the meeting in the time zone they name. The day and the hours were
  converted to the service's `TIME_ZONE`: with `UTC`, a 9:30 meeting read "7:30 (Europe/Warsaw)", and one close to midnight
  could show the wrong day.
- A brand override of `booking_details.html|txt` needs the same change: `{{ meeting_start|timezone:timezone|date:"H:i" }}`
  with `{% load tz %}`.

## 4.5.0 — 2026-12-18

### Added

- `Channel.reply_to_email` (migration `0021`, nullable): every email of the channel sent through `EmailService` carries it
  as the `Reply-To` header. `from_t9n[<lang>].reply_to_email` overrides it per language. Both empty: no header, as before.
  Editable in the Django admin and in the admin API (`reply_to_email` in the channel response and `PATCH`; an empty
  string clears it, an invalid address answers 400).
- With a Reply-To address the footer drops its default "Please do not respond" sentence, in HTML and text. A
  `footer_automatic_copy` set by the operator still shows; a brand override of `base/footer.html` can test the new template
  variable `reply_to_email`.
- `EmailDomain.set_reply_to()` for callers outside `EmailService`. A `Reply-To` passed in `extra_headers` wins over it, in
  any letter case (Django alone drops a lowercase `reply-to`).

### Fixed

- The newsletter signup email without a copy row in the CMS showed raw keys (`NewsletterWelcomeMessage` and others). Its
  subject, texts and button now have PL, EN and DE wording, and so does the footer's `Unsubscribe` link.
- `List-Unsubscribe` with a long URL goes out as plain `<https://...>`. On Django 6 it was written as RFC 2047 encoded words,
  which mail clients do not read as a URL.
- The compiled German catalog lacked the contact-form copy texts that its source already had.

## 4.4.1 — 2026-11-29

### Changed

- The OpenAPI examples of channel identifiers read `example-store`, a neutral name.

## 4.4.0 — 2026-11-29

- **Order confirmation and cancellation emails.** `OrderConfirmationEmail` (`ORDER_CONFIRMATION`) and
  `OrderCanceledEmail` (`ORDER_CANCELED`) render HTML and text, PL and EN, from the frozen dataclasses
  `django_email.dto.OrderConfirmationData` / `OrderCanceledData`; a split purchase lists every part under its own order
  number with one set of totals. `render(data)` returns `(subject, text, html)`. Payment instructions HTML is
  sanitised with `nh3` (new dependency `nh3>=0.3`).
- Copy models `CheckoutOrderConfirmation` and `CheckoutOrderCanceled` (migration `0019`, Django admin, admin API slugs
  `checkout-order-confirmation` / `checkout-order-canceled`); empty fields fall back to gettext.
- Template paths `ORDER_CONFIRMATION_EMAIL_TEMPLATE_PATH`, `ORDER_CANCELED_EMAIL_TEMPLATE_PATH`; `test-email` types
  `order_confirmation`, `order_canceled`.
- **Shared layout** `base/layout.html|txt` (blocks `preheader`, `content`) with partials `item_row`, `summary_row`,
  `box`, `button`: table layout with inline styles for Gmail, Outlook and phones, `color-scheme` meta, MSO container.
- Admin API: `GET templates/<slug>/preview/?language=&variant=` renders a type from sample data
  (`{subject, html, text}`).
- `EmailDomain.send_email` always sends one multipart message (text + HTML) with BCC and `extra_headers` on it; a
  call with `extra_headers` used to send an HTML-only message without the text part. A call without HTML stays plain
  text.
- **Every email type on the shared layout.** Accounts, newsletter signup, invoice, virtual products (checkout and
  allegro), the three voucher emails, the four contact-forms emails, loyalty coupon and return confirmation extend
  `base/layout.html|txt`: same header, footer, button and box as the order emails, `<html lang>` of the recipient
  (the hard-coded `lang="pl"` is gone), a one-line preheader (none on the staff emails), a text part with the same
  content. Wording, template paths, context variables and copy models are unchanged; a brand override of
  `base/header.html` / `base/footer.html` applies to every type. New gettext string `Your invoice is attached.` (PL,
  EN).
- Invoice, return confirmation and contact-form messages with files now carry a text part next to the HTML:
  `send_email` takes `attachments` (`(filename, content, mimetype)`), `send_email_with_attachments` and
  `send_email_with_bytes_attachment` take the text part as `message` and go through it.
- `EmailService.channel_context()`: channel variables plus `language` and `font_stack`, the context `base/layout`
  needs; `font_stack` and `SYSTEM_FONT_STACK` live in `django_email.service`.
- `base/partials/box.html` adds no second colon to a label that already ends in one; `summary_row.html` takes `wrap`
  for free-text values (contact and booking details).
- Virtual product copy models with an empty key name no longer render the label "None".
- BCC selection: the three voucher types (`VOUCHER_ISSUED_ON_PURCHASE`, `VOUCHER_ISSUED_BY_ADMIN`, `VOUCHER_RESEND`)
  and the two order types are in `EMAIL_TYPE_CHOICES`, so their BCC switch can be set.

- **Back-in-stock emails** for django-stock-alerts: `StockAlertSignupEmail` (`STOCK_ALERT_SIGNUP`) and
  `StockAlertAvailableEmail` (`STOCK_ALERT_AVAILABLE`) on the shared layout, PL and EN, from
  `django_email.dto.StockAlertData`: product card with a 240 px picture row, button to the product, cancel link in the
  footer and in a `List-Unsubscribe` header. Copy model `StockAlertsEmail` (migration `0020`, Django admin, admin API
  slugs `stock-alerts-signup` / `stock-alerts-available`, each exposing only its email's fields); template paths
  `STOCK_ALERT_SIGNUP_EMAIL_TEMPLATE_PATH`, `STOCK_ALERT_AVAILABLE_EMAIL_TEMPLATE_PATH`; `test-email` types
  `stock_alert_signup`, `stock_alert_available`; both types in `EMAIL_TYPE_CHOICES` (BCC switch).
- `django_email.urls_helper.absolute_media_url()` and the setting `EMAIL_MEDIA_BASE_URL` (default `None`): absolute
  picture URLs for emails.

## 4.3.0 — 2026-10-27

- Contact-form submission subject (`ContactFormsSubmission.subject`) understands `<contact_form_id>`, substituted with
  the `form_id` the caller sends, so every notification gets its own mail thread (Gmail threads by subject). The
  shipped default subject is `New contact form submission #<contact_form_id>`; an operator-set subject without the
  token stays as it is. A caller that sends no `form_id` gets the token (and a `#` in front of it) dropped, with a
  warning in the log. Migration `0018` changes only the field's `help_text`; the column is unchanged.
- The contact-form submission and client-copy templates render `form_body_rows` (a list of `label` / `value` items)
  as one table row per field, multi-line values through `linebreaksbr`. A caller that sends only `form_body` gets the
  old `<pre>` block. django-contact-forms 4.1.0 sends both, and `form_id`.
- `EmailService.send_prerendered(email, *, subject, html_message, message)` sends a body the caller has already
  rendered, wrapped in `base/prerendered_body.html` (the shared header, footer and channel variables). The HTML is
  inserted unescaped: the caller sanitises anything user-supplied in it. `message` is the text/plain part.
- Django admin: `CheckoutVoucher` is registered (it was the only checkout email model missing).
- Tests cover the `EMAIL_ADMIN_API_ENABLED` URL toggle.

## 4.2.0 — 2026-10-12

- Access: the module declares its own access areas on its AppConfig and its admin views (copied from the
  entirius-django-access defaults; behaviour unchanged).

## 4.1.0 — 2026-09-30

- **Fix:** `EmailDomain` built without `set_logger` (django-communicator, django-notifications) no longer raises
  `AttributeError` on an incomplete `EMAIL_SMTP_CONFIGURATION_CHANNELS` entry — it logs through the module logger
  and reports no channel connection.
- **SMTP health.** `django_email.services.smtp_status`: `smtp_status(channel_idx)` (settings only) and
  `smtp_probe(channel_idx)` (one SMTP login, cached 60 s, never raises → `configured | unconfigured |
  unreachable | auth_failed`). System checks `email.smtp`: an incomplete `EMAIL_SMTP_CONFIGURATION_CHANNELS`
  entry — a key missing, or an empty `EMAIL_HOST` / `EMAIL_PORT` (tag `entirius_config`), and the login probe (tag `entirius_probe`, deploy-only). Shown by
  django-munin's `health/` endpoint.

## 4.0.1 — 2026-07-22

- Extend the squash `replaces` list to cover a late upstream leaf migration,
  so existing databases cut over cleanly.

## 4.0.0 — 2026-07-10

- Initial public release: transactional email templating and delivery —
  channel-branded, multilingual templates with operator-editable copy per
  channel and language.
- Admin API v2 (JWT + IsAdminUser): read and update for channels, language
  configs, and templates.
- Email services consumed by accounts, checkout, returns, agreements
  (newsletter signup), and contact-forms (booking confirmation, admin
  notification, submission).
- `django_email.language.resolve_email_language(requested, channel)` — the
  canonical language-resolution helper for all senders.
- Template theming: per-deployment HTML/text overrides via a brand directory
  in `TEMPLATES[0]['DIRS']`.
- Explicit `Meta.app_label` on every model, so consumers can import from
  `django_email.models` even when the app is absent from test settings.
- Migrations squashed into a single initial migration for the Entirius epoch.
