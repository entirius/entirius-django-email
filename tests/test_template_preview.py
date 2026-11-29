# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""GET /api/email/v2/admin/<shop_idx>/templates/<slug>/preview/ — sample render of an email type."""

import pytest
from django.contrib.auth.models import User
from django.utils import translation
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from .factories import ChannelFactory, LangChannelConfigFactory, _get_or_create_language

SHOP_IDX = "sample-shop"
VARIANTS = [
    ("checkout-order-confirmation", "transfer"),
    ("checkout-order-confirmation", "cod"),
    ("checkout-order-confirmation", "paid"),
    ("checkout-order-confirmation", "split"),
    ("checkout-order-canceled", "unpaid"),
    ("checkout-order-canceled", "paid"),
]


def preview_url(slug: str, shop_idx: str = SHOP_IDX) -> str:
    return f"/api/email/v2/admin/{shop_idx}/templates/{slug}/preview/"


def client_for(user: User | None) -> APIClient:
    client = APIClient()
    if user:
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return client


@pytest.fixture
def channel(db):
    channel = ChannelFactory(idx=SHOP_IDX)
    LangChannelConfigFactory(channel=channel, shop_name="Sample Shop")
    for iso2 in ("pl", "en"):
        _get_or_create_language(iso2)
    return channel


@pytest.fixture
def staff(db):
    return User.objects.create_user(username="staff", password="x", is_staff=True)


@pytest.mark.parametrize(("slug", "variant"), VARIANTS)
def test_preview_returns_subject_html_text(channel, staff, slug, variant):
    response = client_for(staff).get(preview_url(slug), {"language": "pl", "variant": variant})

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"subject", "html", "text"}
    assert "SAMPLE-1001" in body["subject"]
    assert '<html lang="pl">' in body["html"]
    assert "Linen shirt" in body["text"]


def test_preview_keeps_the_request_language(channel, staff):
    translation.activate("en")
    client_for(staff).get(preview_url("checkout-order-canceled"), {"language": "pl", "variant": "paid"})

    assert translation.get_language() == "en"


def test_preview_without_token_is_401(channel):
    response = client_for(None).get(preview_url("checkout-order-confirmation"), {"variant": "paid"})

    assert response.status_code == 401


def test_preview_for_non_staff_is_403(channel):
    user = User.objects.create_user(username="client", password="x")

    response = client_for(user).get(preview_url("checkout-order-confirmation"), {"variant": "paid"})

    assert response.status_code == 403


def test_unknown_variant_is_400(channel, staff):
    response = client_for(staff).get(preview_url("checkout-order-canceled"), {"variant": "split"})

    assert response.status_code == 400
    assert "variant" in response.json()


def test_unavailable_language_is_400(channel, staff):
    response = client_for(staff).get(preview_url("checkout-order-canceled"), {"language": "de", "variant": "paid"})

    assert response.status_code == 400
    assert "language" in response.json()


def test_missing_variant_is_400(channel, staff):
    response = client_for(staff).get(preview_url("checkout-order-canceled"))

    assert response.status_code == 400


@pytest.mark.parametrize("slug", ["accounts-new-account", "no-such-type"])
def test_slug_without_preview_is_404(channel, staff, slug):
    response = client_for(staff).get(preview_url(slug), {"variant": "paid"})

    assert response.status_code == 404


def test_unknown_shop_is_404(channel, staff):
    response = client_for(staff).get(preview_url("checkout-order-confirmation", "other-shop"), {"variant": "paid"})

    assert response.status_code == 404


@pytest.mark.parametrize("slug", ["checkout-order-confirmation", "checkout-order-canceled"])
def test_types_are_listed(channel, staff, slug):
    response = client_for(staff).get(f"/api/email/v2/admin/{SHOP_IDX}/templates/{slug}/")

    assert response.status_code == 200
