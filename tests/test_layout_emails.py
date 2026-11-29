# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Every email type on `base/layout`: HTML rules, multipart send, unchanged wording, brand header/footer overrides."""

import json
import re
from importlib import import_module
from io import StringIO
from pathlib import Path

import pytest
from django.core import mail
from django.core.management import call_command
from django.template.loader import render_to_string

from django_email.models import CheckoutVirtualProduct
from django_email.service.checkout.invoice import InvoiceEmail

from .email_cases import CASES, LANGUAGES, html_part, make_channel, send_case, visible_chunks

SAMPLE_SENDS = import_module("django_email.management.commands.test-email").SAMPLE_SENDS
TEMPLATES_DIR = Path(__file__).parents[1] / "src" / "django_email" / "templates"
WORDING = json.loads((Path(__file__).parent / "fixtures" / "wording_snapshot.json").read_text())
PREHEADER = re.compile(r'<span style="display: none;[^>]*>(.*?)&#847;', re.S)


@pytest.fixture
def channel(db, settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    return make_channel()


@pytest.fixture
def brand_dir(settings, tmp_path):
    base = tmp_path / "brand" / "base"
    base.mkdir(parents=True)
    (base / "header.html").write_text("<p>BRAND HEADER</p>")
    (base / "footer.html").write_text("<p>BRAND FOOTER</p>")
    settings.TEMPLATES = [{**settings.TEMPLATES[0], "DIRS": [str(tmp_path / "brand")]}]


def words(text: str) -> str:
    """The words of a text; ":" and "|" between a label and its value do not count, so a line may become a box."""
    return " ".join(re.sub(r"[:|]", " ", text).split())


def by_name(case):
    return case.name


@pytest.mark.parametrize("language", LANGUAGES)
@pytest.mark.parametrize("case", CASES, ids=by_name)
def test_html_rules(channel, tmp_path, case, language):
    html = html_part(send_case(case, channel, language, tmp_path))

    assert "!important" not in html
    assert "None" not in html
    images = re.findall(r"<img[^>]*>", html)
    assert images and all('width="' in img and 'alt="' in img for img in images)
    assert re.findall(r'\blang="([^"]*)"', html) == [language]
    stripped = re.sub(r"<style.*?</style>", "", html, flags=re.S)
    assert "</html>" in stripped and stripped.count("<html") == 1
    assert max(len(line) for line in html.splitlines()) <= 998


@pytest.mark.parametrize("case", CASES, ids=by_name)
def test_send_is_one_multipart_message(channel, tmp_path, case):
    message = send_case(case, channel, "en", tmp_path)

    assert message.alternatives == [(html_part(message), "text/html")]
    assert message.body.strip() and "<html" not in message.body
    assert len(message.attachments) == case.attachments
    if case.attachments:
        assert message.message().get_content_type() == "multipart/mixed"


@pytest.mark.parametrize("language", LANGUAGES)
@pytest.mark.parametrize("case", CASES, ids=by_name)
def test_wording_is_unchanged(channel, tmp_path, case, language):
    visible = words(" ".join(visible_chunks(html_part(send_case(case, channel, language, tmp_path)))))

    assert [chunk for chunk in WORDING[case.name][language] if words(chunk) not in visible] == []


def frame_chunks(channel, language: str) -> set[str]:
    """Header and footer text: the HTML carries them, the text part has its own short frame."""
    ctx = {**InvoiceEmail(language=language, channel_idx=channel.idx).channel_context(), "unsubscribe_url": "#"}
    return set(visible_chunks(render_to_string("base/header.html", ctx) + render_to_string("base/footer.html", ctx)))


@pytest.mark.parametrize("language", LANGUAGES)
@pytest.mark.parametrize("case", CASES, ids=by_name)
def test_text_part_carries_the_html_content(channel, tmp_path, case, language):
    text = words(" ".join(visible_chunks(send_case(case, channel, language, tmp_path).body)))
    frame = frame_chunks(channel, language)

    assert [chunk for chunk in WORDING[case.name][language] if chunk not in frame and words(chunk) not in text] == []


@pytest.mark.parametrize("case", CASES, ids=by_name)
def test_brand_header_and_footer_overrides_show(channel, brand_dir, tmp_path, case):
    html = html_part(send_case(case, channel, "en", tmp_path))

    assert "BRAND HEADER" in html and "BRAND FOOTER" in html


@pytest.mark.parametrize("case", CASES, ids=by_name)
def test_preheader_only_on_customer_emails(channel, tmp_path, case):
    html = html_part(send_case(case, channel, "en", tmp_path))

    preheader = PREHEADER.search(html).group(1).strip()
    assert bool(preheader) is not case.staff
    if case.staff:
        assert "Unsubscribe" not in html


def test_preheader_string_is_translated(channel, tmp_path):
    html = html_part(send_case(case_named("invoice"), channel, "pl", tmp_path))

    assert PREHEADER.search(html).group(1).strip() == "Faktura jest w załączniku."


def case_named(name: str):
    return next(case for case in CASES if case.name == name)


def test_virtual_product_without_key_names_leaks_no_none(channel, tmp_path):
    CheckoutVirtualProduct.objects.update(key_name=None, additional_key_name=None)

    message = send_case(case_named("virtual_product"), channel, "en", tmp_path)

    assert "None" not in html_part(message) and "None" not in message.body


@pytest.mark.parametrize("name", ["booking_confirmation", "contact_form_submission"])
def test_free_text_values_may_wrap(channel, tmp_path, name):
    html = html_part(send_case(case_named(name), channel, "en", tmp_path))

    assert "white-space: nowrap" not in html


def test_no_email_template_carries_its_own_document():
    templates = sorted(TEMPLATES_DIR.glob("django_*/email/*.html"))

    assert templates
    assert [path.name for path in templates if "<html" in path.read_text()] == []
    assert [path.name for path in templates if "extends 'base/layout.html'" not in path.read_text()] == []
    texts = sorted(TEMPLATES_DIR.glob("django_*/email/*.txt"))
    assert [path.name for path in texts if "extends 'base/layout.txt'" not in path.read_text()] == []


@pytest.mark.parametrize("email_type", sorted(SAMPLE_SENDS))
def test_test_email_command_sends_the_type(channel, email_type):
    call_command("test-email", channel.idx, "client@example.com", email_type, "--lang", "pl", stdout=StringIO())

    assert len(mail.outbox) == 1
    assert mail.outbox[0].alternatives[0][1] == "text/html"
