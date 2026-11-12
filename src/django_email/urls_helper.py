# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Absolute URLs for email content: a mail client has no base URL to resolve a relative path against."""

from urllib.parse import urlsplit

from django_email import settings


def absolute_media_url(path_or_url: str) -> str | None:
    """The input when already absolute; else joined with `EMAIL_MEDIA_BASE_URL`; `None` when that is unset."""
    if urlsplit(path_or_url).scheme in ("http", "https"):
        return path_or_url
    if not settings.EMAIL_MEDIA_BASE_URL:
        return None
    return f"{settings.EMAIL_MEDIA_BASE_URL.rstrip('/')}/{path_or_url.lstrip('/')}"
