---
title: "Template Theming"
description: "Per-client email template override system — logos, colors, and footer text without forking module templates."
---

`django-email` ships default HTML and text templates inside each owning module (`django_accounts`, `django_checkout`, etc.). The theming system lets you override header and footer visuals per client without modifying module code.

## How It Works

Django's template engine resolves templates by searching `TEMPLATES[0]['DIRS']` before `APP_DIRS`. Place a client-specific directory in `DIRS` and Django uses it when the path matches — otherwise the module default is used.

```
Django template resolution order:
1. TEMPLATES[0]['DIRS'] — client override directory (checked first)
2. APP_DIRS — module bundled templates (fallback)
```

## Directory Layout

The override directory is named `__email_brand.{client}/` and lives inside the service repo:

```
{client}-volkanos/
└── __email_brand.{client}/
    └── base/
        ├── header.html
        └── footer.html
```

Every email template extends `base/layout.html`, which includes the shared header and footer. Overriding these two
files changes the visual wrapper for every email type. The text part has its own short frame in `base/layout.txt`
(shop name on top, the automatic-message line at the bottom).

## Client Setup

**Step 1:** Create the override directory in the service repo:

```bash
mkdir -p __email_brand.myclient/base/
```

**Step 2:** Copy the default header and footer from `django-email`:

```bash
# From inside the service repo
cp .venv/lib/python3.*/site-packages/django_email/templates/base/header.html __email_brand.myclient/base/
cp .venv/lib/python3.*/site-packages/django_email/templates/base/footer.html __email_brand.myclient/base/
```

**Step 3:** Add the directory to `TEMPLATES[0]['DIRS']` in `settings.py`:

```python
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [
            BASE_DIR / "__email_brand.myclient",
        ],
        "APP_DIRS": True,
        # ...
    }
]
```

**Step 4:** Edit the copied templates. Customization points:

| File | What to change |
|------|----------------|
| `header.html` | Logo image URL, banner background color, header link |
| `footer.html` | Footer text, social links, brand name, unsubscribe link |

## Shared Layout

Every email type extends `base/layout.html` and `base/layout.txt` instead of carrying a full document. The layout
includes `base/header.html` and `base/footer.html`, so a brand override of those two files applies to every type.

| Block | Holds |
|---|---|
| `preheader` | inbox preview text (hidden, followed by padding characters) |
| `content` | the email body inside the 600 px container |

Context the layout expects: `language` (the `<html lang>`), `subject` (the `<title>`), `font_stack` (channel
`font_family` first, then a system stack — no web font is downloaded) and the channel variables;
`EmailService.channel_context()` returns all of them but the subject.

The layout is built for Gmail, Outlook and phones: nested tables with `role="presentation"`, `width` attributes and
inline styles only (the `<style>` block holds progressive extras, the email is complete without it), an MSO
conditional table for the container width, a fluid single column (no media queries), `color-scheme` meta for dark
mode. No `!important`, no `div` layout, no flex or grid, no SVG.

Partials in `base/partials/`:

| Partial | Parameters |
|---|---|
| `item_row.html` / `item_row.txt` | `item` (`OrderItemRow`), `currency` — name, variant line, SKU on the left; quantity × price and total on the right; no picture |
| `summary_row.html` | `label`, `amount`, `currency`, `strong`, `wrap` — one `<tr>` of a totals or key-value table; the value does not wrap unless `wrap` (free text such as an email address or a company name) |
| `box.html` | `heading`, `rows` (label / value pairs; a label ending in `:` gets no second one), `body_html` (sanitised by the service), `note` — bordered note for codes and highlighted values |
| `button.html` | `url`, `label` — a padded table cell with a link ("bulletproof", no VML) |

Partials of one app folder, shared by the templates that need them: `django_checkout/email/partials/voucher.html|txt`
(the three voucher emails), `virtual_product_keys.html|txt` (checkout and allegro virtual products),
`django_contact_forms/email/partials/booking_details.html|txt` and `submission_details.html|txt`.

Staff emails (`booking_admin_notification`, `contact_form_submission`) leave the `preheader` block empty; the footer
shows the unsubscribe line only when the service passes `unsubscribe_url` (the newsletter signup).

### Overriding one block

To change one part of one email type, override its template and extend the module's layout, replacing only the
block you need — the header, footer, button and box styles stay shared:

```django
{# __email_brand.myclient/django_accounts/email/default_pass_reset.html #}
{% extends 'base/layout.html' %}
{% block preheader %}{{ welcome }}{% endblock %}
{% block content %}
<p style="margin: 0;">{{ welcome }}</p>
{% include 'base/partials/button.html' with url=confirmation_link label=reset_button %}
{% endblock %}
```

Context variables and template paths of every type are unchanged, so an existing override of a whole template keeps
working; it just does not get the layout until it extends it.

## Customization Points

Inside `header.html`, the logo and primary color are the main targets:

```html
<!-- Logo -->
<img src="{{ logo_url }}" alt="{{ shop_name }}" width="160" />

<!-- Primary color — background of header banner -->
<table style="background-color: {{ main_background_color }};">
```

`logo_url` and `shop_name` come from `LangChannelConfig` for the current channel and language. `main_background_color` and `body_background_color` come from `Channel`.

Set these values in Django admin under Email > Channels and Email > Language Channel Configs, or via the [Admin API](./admin-api/).

## Fallback Behavior

If no override directory is in `DIRS`, or if the override directory does not contain the template file, Django falls through to the module-bundled default. You can override selectively — for example, override only the footer and leave the header as the module default.

## Contact-Forms Integration

`django-contact-forms` uses the shared email header/footer automatically when `EmailDomain` is passed to the contact form service. No additional template setup is needed — the same `__email_brand.{client}/` directory covers contact form emails too.

## Verifying the Override

Use the test-email command to confirm the override is active before deploying:

```bash
python manage.py test-email my-channel test@example.com new_account --lang en
```

Check that the output email uses the client logo and footer, not the module defaults.
