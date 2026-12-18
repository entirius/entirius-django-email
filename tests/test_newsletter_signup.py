# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Tests for newsletter signup model and template logic.

Focuses on model behavior:
- AgreementsNewsletterSignup variables_as_dict and subject_as_dict
- Fallback to i18n strings when fields are null
- Placeholder substitution for |user_name|
"""

import pytest
from django.core import mail

from django_email.models.agreements.newsletter_signup import AgreementsNewsletterSignup
from django_email.service.agreements.newsletter_signup import NewsletterSignupEmail

from .factories import AgreementsNewsletterSignupFactory, ChannelFactory, _get_or_create_language

# ---------------------------------------------------------------------------
# AgreementsNewsletterSignup model behavior
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestAgreementsNewsletterSignupModel:
    def test_subject_as_dict_returns_subject_when_set(self):
        # Arrange
        template = AgreementsNewsletterSignupFactory(subject="Subscribe Now")

        # Act
        result = template.subject_as_dict()

        # Assert
        assert result == {"subject": "Subscribe Now"}

    def test_subject_as_dict_returns_empty_when_null(self):
        # Arrange
        template = AgreementsNewsletterSignupFactory(subject=None)

        # Act
        result = template.subject_as_dict()

        # Assert
        assert result == {}

    def test_variables_as_dict_returns_custom_fields_when_set(self):
        # Arrange
        template = AgreementsNewsletterSignupFactory(
            welcome="Welcome custom", confirm_copy="Please confirm", confirm_button="Click here", help="Call us"
        )

        # Act
        result = template.variables_as_dict()

        # Assert
        assert result["welcome"] == "Welcome custom"
        assert result["confirm_copy"] == "Please confirm"
        assert result["confirm_button"] == "Click here"
        assert result["help"] == "Call us"

    def test_variables_as_dict_substitutes_user_name_placeholder(self):
        # Arrange
        template = AgreementsNewsletterSignupFactory(welcome="Hello |user_name|!")

        # Act
        result = template.variables_as_dict(username="Alice")

        # Assert
        assert result["welcome"] == "Hello Alice!"

    def test_variables_as_dict_returns_welcome_without_placeholder_when_no_username(self):
        # Arrange
        template = AgreementsNewsletterSignupFactory(welcome="Hello |user_name|, thanks!")

        # Act
        result = template.variables_as_dict(username=None)

        # Assert
        # When username is None, welcome with placeholder is returned as-is
        assert result["welcome"] == "Hello |user_name|, thanks!"

    def test_variables_as_dict_falls_back_to_i18n_when_fields_null(self):
        # Arrange
        template = AgreementsNewsletterSignupFactory(welcome=None, confirm_copy=None, confirm_button=None, help=None)

        # Act
        result = template.variables_as_dict()

        # Assert
        # Should return non-empty strings from i18n (not None)
        assert result["welcome"] is not None
        assert result["confirm_copy"] is not None
        assert result["confirm_button"] is not None
        assert result["help"] is not None

    def test_str_returns_channel_and_language(self):
        # Arrange
        channel = ChannelFactory(idx="test-ch")
        template = AgreementsNewsletterSignupFactory(channel=channel, language=None)

        # Act
        result = str(template)

        # Assert
        assert "test-ch" in result
        assert "default" in result


@pytest.mark.django_db
class TestAgreementsNewsletterSignupCreation:
    def test_create_with_channel_and_null_language(self):
        # Arrange
        channel = ChannelFactory()

        # Act
        template = AgreementsNewsletterSignup.objects.create(channel=channel, language=None, subject="Test Subject")

        # Assert
        assert template.pk is not None
        assert template.channel == channel
        assert template.language is None
        assert template.subject == "Test Subject"

    def test_all_text_fields_nullable(self):
        # Arrange
        channel = ChannelFactory()

        # Act
        template = AgreementsNewsletterSignup.objects.create(
            channel=channel,
            language=None,
            subject=None,
            welcome=None,
            confirm_copy=None,
            confirm_button=None,
            help=None,
        )

        # Assert
        assert template.subject is None
        assert template.welcome is None
        assert template.confirm_copy is None
        assert template.confirm_button is None
        assert template.help is None


@pytest.fixture
def send_newsletter(db, monkeypatch, settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    monkeypatch.setattr("django_email.service.EMAIL_AVAILABLE_LANGUAGES", ["pl", "en", "de"])
    channel = ChannelFactory(idx="newsletter")

    def send(language: str, **row):
        db_language = _get_or_create_language(language)
        if row:
            AgreementsNewsletterSignup.objects.create(channel=channel, language=db_language, **row)
        NewsletterSignupEmail(language=language, channel_idx=channel.idx).send(
            email=["user@example.com"],
            confirmation_link="https://example.com/confirm",
            unsubscribe_url="https://example.com/unsubscribe",
        )
        return mail.outbox[-1]

    return send


class TestNewsletterWithoutCmsRow:
    @pytest.mark.parametrize(
        ("language", "subject", "button", "unsubscribe"),
        [
            ("pl", "Potwierdź zapis do newslettera", "Potwierdzam zapis", "Wypisz się"),
            ("en", "Confirm your newsletter subscription", "Confirm subscription", "Unsubscribe"),
            ("de", "Bestätigen Sie Ihre Newsletter-Anmeldung", "Anmeldung bestätigen", "Abmelden"),
        ],
    )
    def test_plain_wording_instead_of_keys(self, send_newsletter, language, subject, button, unsubscribe):
        message = send_newsletter(language)
        html = message.alternatives[0][0]

        assert message.subject == subject
        assert button in html and button in message.body
        assert unsubscribe in html
        for key in ("NewsletterWelcome", "NewsletterConfirm", "NewsletterHelp", "Footer", "HeaderQuestion"):
            assert key not in html + message.body

    def test_cms_row_still_wins(self, send_newsletter):
        message = send_newsletter("pl", subject="Temat z CMS", confirm_button="Przycisk z CMS")

        assert message.subject == "Temat z CMS"
        assert "Przycisk z CMS" in message.body
        assert "Potwierdzam zapis" not in message.body
